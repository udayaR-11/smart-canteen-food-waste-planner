"""Cost-aware Newsvendor decision analytics and 3-policy comparison service (FR-03, FR-04, AT-03)."""
from __future__ import annotations
import math
from typing import Sequence
import numpy as np
import pandas as pd


def compute_cost_parameters(
    unit_cost: float,
    selling_price: float,
    shortage_penalty: float = 15.0,
    disposal_cost: float = 4.0,
    salvage_value: float = 0.0,
) -> dict:
    """Compute Overage Cost, Underage Cost, and Critical Ratio with validation."""
    if unit_cost < 0 or selling_price < 0 or shortage_penalty < 0 or disposal_cost < 0 or salvage_value < 0:
        raise ValueError("Cost inputs must be non-negative.")

    # Salvage value only offsets unit cost when explicitly > 0, never exceeding unit cost
    effective_salvage = min(salvage_value, unit_cost) if salvage_value > 0 else 0.0
    overage_cost = max(0.01, float(unit_cost - effective_salvage + disposal_cost))
    underage_cost = max(0.01, float((selling_price - unit_cost) + shortage_penalty))
    critical_ratio = underage_cost / (underage_cost + overage_cost)
    critical_ratio = float(min(0.98, max(0.05, critical_ratio)))

    return {
        "overage_cost": round(overage_cost, 2),
        "underage_cost": round(underage_cost, 2),
        "critical_ratio": round(critical_ratio, 4),
    }


def _normal_quantile(p: float) -> float:
    """Approximate standard normal inverse CDF (Acklam's rational approximation)."""
    p = min(0.995, max(0.005, float(p)))
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00]
    plow = 0.02425
    phigh = 1 - plow
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p <= phigh:
        q = p - 0.5
        r = q * q
        return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)
    q = math.sqrt(-2 * math.log(1 - p))
    return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)


def compute_preparation_recommendation(
    predicted_demand: float,
    residual_samples: Sequence[float] | None,
    uncertainty_std: float,
    unit_cost: float,
    selling_price: float,
    shortage_penalty: float = 15.0,
    disposal_cost: float = 4.0,
    salvage_value: float = 0.0,
    max_batch_size: int = 300,
    shelf_life_hours: int = 4,
    is_perishable: bool = True,
) -> dict:
    """Calculate Newsvendor quantile preparation quantity and expected cost metrics."""
    if max_batch_size <= 0:
        raise ValueError("max_batch_size must be positive.")
    if shelf_life_hours <= 0:
        raise ValueError("shelf_life_hours must be positive.")

    costs = compute_cost_parameters(
        unit_cost=unit_cost,
        selling_price=selling_price,
        shortage_penalty=shortage_penalty,
        disposal_cost=disposal_cost,
        salvage_value=salvage_value,
    )
    cr = costs["critical_ratio"]
    co = costs["overage_cost"]
    cu = costs["underage_cost"]

    pred = max(0.0, float(predicted_demand))
    sigma = max(1.0, float(uncertainty_std or max(2.0, pred * 0.12)))

    residuals = np.asarray(list(residual_samples) if residual_samples is not None else [], dtype=float)
    residuals = residuals[np.isfinite(residuals)]

    if len(residuals) >= 12:
        demand_scenarios = np.maximum(0.0, pred + residuals)
        p10 = float(np.quantile(demand_scenarios, 0.10))
        p90 = float(np.quantile(demand_scenarios, 0.90))
        raw_qty = float(np.quantile(demand_scenarios, cr))
    else:
        z_cr = _normal_quantile(cr)
        raw_qty = max(0.0, pred + z_cr * sigma)
        p10 = max(0.0, pred - 1.2816 * sigma)
        p90 = max(p10, pred + 1.2816 * sigma)
        rng = np.random.default_rng(42)
        demand_scenarios = np.maximum(0.0, pred + rng.normal(0.0, sigma, size=400))

    # Enforce single-service batch & perishability ceiling (never carry expired food across services)
    recommended_qty = int(min(max_batch_size, max(0, round(raw_qty))))

    expected_leftover = float(np.mean(np.maximum(0.0, recommended_qty - demand_scenarios)))
    expected_shortage = float(np.mean(np.maximum(0.0, demand_scenarios - recommended_qty)))
    expected_waste_cost = expected_leftover * co
    expected_lost_sales_cost = expected_shortage * cu
    expected_total_cost = expected_waste_cost + expected_lost_sales_cost

    batch_capped = raw_qty > max_batch_size
    shelf_note = (
        f"Single-service perishable cap ({shelf_life_hours}h shelf life; zero carryover allowed)."
        if is_perishable
        else f"Standard shelf life ({shelf_life_hours}h)."
    )
    cap_note = f" Capped at max batch size ({max_batch_size})." if batch_capped else ""
    explanation = (
        f"Critical Ratio CR = Cu/(Cu+Co) = {cu:.2f}/({cu:.2f}+{co:.2f}) = {cr:.1%}. "
        f"Targeting the {cr:.0%} demand quantile shifts prep from {pred:.1f} to {recommended_qty} units.{cap_note} {shelf_note}"
    )

    return {
        "predicted_demand": round(pred, 1),
        "lower_p10": round(p10, 1),
        "upper_p90": round(p90, 1),
        "uncertainty_std": round(sigma, 2),
        "recommended_qty": recommended_qty,
        "raw_quantile_qty": round(raw_qty, 2),
        "critical_ratio": cr,
        "overage_cost": co,
        "underage_cost": cu,
        "expected_leftover": round(expected_leftover, 2),
        "expected_shortage": round(expected_shortage, 2),
        "expected_waste_cost": round(expected_waste_cost, 2),
        "expected_lost_sales_cost": round(expected_lost_sales_cost, 2),
        "expected_total_cost": round(expected_total_cost, 2),
        "batch_capped": batch_capped,
        "explanation": explanation,
    }


def evaluate_three_policies(
    test_df: pd.DataFrame,
    menu_lookup: dict[str, dict],
    residual_map: dict[str, list[float]] | None = None,
    global_residuals: Sequence[float] | None = None,
    shortage_penalty_override: float | None = None,
    disposal_cost_override: float | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare Policy A (Rolling Baseline), Policy B (ML Point), and Policy C (Cost-Aware Quantile)
    over the exact same chronological test set using realized demand (estimated_demand if censored).
    """
    if test_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    rows = []
    for _, r in test_df.iterrows():
        item_id = str(r["item_id"])
        meta = menu_lookup.get(item_id, {})
        unit_cost = float(r.get("unit_cost") or meta.get("unit_cost", 20.0))
        selling_price = float(r.get("selling_price") or meta.get("selling_price", 50.0))
        shortage_pen = float(
            shortage_penalty_override
            if shortage_penalty_override is not None
            else meta.get("shortage_penalty", 15.0)
        )
        disp_cost = float(
            disposal_cost_override
            if disposal_cost_override is not None
            else meta.get("disposal_cost", 4.0)
        )
        salvage = float(r.get("salvage_value") or meta.get("salvage_value", 0.0))
        max_batch = int(meta.get("max_batch_size", 300))
        shelf_life = int(r.get("shelf_life") or meta.get("shelf_life_hours", 4))

        actual_demand = float(r.get("estimated_demand", r.get("units_sold", 0.0)))
        baseline_pred = float(r.get("baseline_pred", actual_demand))
        ml_pred = float(r.get("ml_pred", baseline_pred))

        res_list = (residual_map or {}).get(item_id) or list(global_residuals or [])
        rec_c = compute_preparation_recommendation(
            predicted_demand=ml_pred,
            residual_samples=res_list,
            uncertainty_std=float(np.std(res_list)) if len(res_list) > 2 else max(3.0, ml_pred * 0.12),
            unit_cost=unit_cost,
            selling_price=selling_price,
            shortage_penalty=shortage_pen,
            disposal_cost=disp_cost,
            salvage_value=salvage,
            max_batch_size=max_batch,
            shelf_life_hours=shelf_life,
        )

        qty_a = int(min(max_batch, max(0, round(baseline_pred))))
        qty_b = int(min(max_batch, max(0, round(ml_pred))))
        qty_c = int(rec_c["recommended_qty"])

        co = rec_c["overage_cost"]
        cu = rec_c["underage_cost"]

        for policy_name, prep_q in (
            ("Policy A: Rolling Baseline", qty_a),
            ("Policy B: ML Point Forecast", qty_b),
            ("Policy C: Cost-Aware Quantile", qty_c),
        ):
            waste_q = max(0.0, prep_q - actual_demand)
            lost_q = max(0.0, actual_demand - prep_q)
            served_q = min(prep_q, actual_demand)
            waste_cost = waste_q * co
            lost_cost = lost_q * cu
            rows.append(
                {
                    "service_date": r["service_date"],
                    "meal_slot": r["meal_slot"],
                    "item_id": item_id,
                    "policy": policy_name,
                    "prepared_qty": prep_q,
                    "actual_demand": actual_demand,
                    "served_qty": served_q,
                    "waste_qty": waste_q,
                    "lost_sales_qty": lost_q,
                    "waste_cost": waste_cost,
                    "lost_sales_cost": lost_cost,
                    "total_cost": waste_cost + lost_cost,
                    "stockout_event": 1 if lost_q > 0 else 0,
                }
            )

    detail_df = pd.DataFrame(rows)
    summary_df = (
        detail_df.groupby("policy", as_index=False)
        .agg(
            services=("item_id", "count"),
            total_prepared=("prepared_qty", "sum"),
            total_demand=("actual_demand", "sum"),
            total_served=("served_qty", "sum"),
            waste_qty=("waste_qty", "sum"),
            lost_sales_qty=("lost_sales_qty", "sum"),
            waste_cost=("waste_cost", "sum"),
            lost_sales_cost=("lost_sales_cost", "sum"),
            total_estimated_cost=("total_cost", "sum"),
            stockout_rate=("stockout_event", "mean"),
        )
    )
    summary_df["fill_rate"] = np.where(
        summary_df["total_demand"] > 0,
        summary_df["total_served"] / summary_df["total_demand"],
        1.0,
    )
    summary_df["stockout_rate_pct"] = (summary_df["stockout_rate"] * 100.0).round(2)
    summary_df["fill_rate_pct"] = (summary_df["fill_rate"] * 100.0).round(2)
    for col in ("waste_qty", "lost_sales_qty", "waste_cost", "lost_sales_cost", "total_estimated_cost"):
        summary_df[col] = summary_df[col].round(2)

    return summary_df, detail_df
