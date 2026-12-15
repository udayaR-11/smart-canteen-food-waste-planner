"""Custom CSS theme, SVG illustrations, KPI cards, and Plotly styling matching the ML-05 reference palette."""
from __future__ import annotations
import streamlit as st
from config import PALETTE


def inject_custom_css() -> None:
    """Inject cohesive Cream / Butter Yellow / Forest Green / Chocolate Brown styling."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
            color: {PALETTE["chocolate_brown"]};
        }}

        .stApp {{
            background-color: {PALETTE["cream"]};
        }}

        /* Sidebar Forest Green theme inspired by Daily Food Waste Log reference */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {PALETTE["forest_green"]} 0%, #0A2C24 100%);
            border-right: 2px solid rgba(244, 201, 93, 0.25);
        }}
        section[data-testid="stSidebar"] * {{
            color: {PALETTE["cream"]} !important;
        }}
        section[data-testid="stSidebar"] .stSelectbox label,
        section[data-testid="stSidebar"] .stRadio label {{
            color: {PALETTE["butter_yellow"]} !important;
            font-weight: 600 !important;
        }}
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
            background-color: rgba(255, 255, 255, 0.12) !important;
            border: 1px solid rgba(244, 201, 93, 0.45) !important;
            border-radius: 10px !important;
        }}
        section[data-testid="stSidebar"] div[data-baseweb="select"] span {{
            color: {PALETTE["white"]} !important;
        }}

        /* Headings */
        h1, h2, h3, .canteen-display {{
            font-family: 'Fraunces', Georgia, serif !important;
            color: {PALETTE["chocolate_brown"]} !important;
            letter-spacing: -0.01em;
        }}

        /* Main container padding */
        .block-container {{
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1320px !important;
        }}

        /* Reusable cards */
        .canteen-card {{
            background: {PALETTE["white"]};
            border-radius: 16px;
            padding: 1.2rem 1.35rem;
            border: 1px solid rgba(67, 47, 46, 0.10);
            box-shadow: 0 8px 24px rgba(67, 47, 46, 0.06);
            margin-bottom: 1rem;
        }}
        .canteen-hero {{
            background: linear-gradient(135deg, {PALETTE["butter_yellow"]} 0%, {PALETTE["cream"]} 60%, {PALETTE["powder_blue"]} 100%);
            border-radius: 20px;
            padding: 1.8rem 2rem;
            border: 2px solid rgba(67, 47, 46, 0.12);
            box-shadow: 0 12px 30px rgba(67, 47, 46, 0.08);
            margin-bottom: 1.4rem;
        }}
        .canteen-header-banner {{
            background: linear-gradient(90deg, {PALETTE["butter_yellow"]} 0%, #FFF7DB 65%, {PALETTE["powder_blue"]} 100%);
            border-radius: 16px;
            padding: 1.15rem 1.5rem;
            border-left: 6px solid {PALETTE["forest_green"]};
            box-shadow: 0 6px 18px rgba(67, 47, 46, 0.06);
            margin-bottom: 1.25rem;
        }}
        .canteen-badge {{
            display: inline-block;
            background: {PALETTE["chocolate_brown"]};
            color: {PALETTE["butter_yellow"]};
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            padding: 0.28rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.45rem;
        }}
        .canteen-badge-red {{
            display: inline-block;
            background: {PALETTE["tomato_red"]};
            color: {PALETTE["white"]};
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
        }}
        .canteen-badge-green {{
            display: inline-block;
            background: {PALETTE["leaf_green"]};
            color: {PALETTE["white"]};
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
        }}
        .kpi-card {{
            background: {PALETTE["white"]};
            border-radius: 15px;
            padding: 1rem 1.15rem;
            border: 1px solid rgba(67, 47, 46, 0.10);
            border-top: 4px solid {PALETTE["forest_green"]};
            box-shadow: 0 6px 16px rgba(67, 47, 46, 0.05);
            height: 100%;
        }}
        .kpi-label {{
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #6B5553;
            margin-bottom: 0.25rem;
        }}
        .kpi-value {{
            font-family: 'Fraunces', Georgia, serif;
            font-size: 1.65rem;
            font-weight: 700;
            color: {PALETTE["chocolate_brown"]};
            line-height: 1.15;
        }}
        .kpi-sub {{
            font-size: 0.80rem;
            color: {PALETTE["leaf_green"]};
            font-weight: 600;
            margin-top: 0.25rem;
        }}

        /* Buttons */
        .stButton > button {{
            background-color: {PALETTE["forest_green"]} !important;
            color: {PALETTE["white"]} !important;
            border-radius: 10px !important;
            border: none !important;
            font-weight: 600 !important;
            padding: 0.5rem 1.1rem !important;
            box-shadow: 0 4px 10px rgba(15, 61, 50, 0.18) !important;
        }}
        .stButton > button:hover {{
            background-color: {PALETTE["leaf_green"]} !important;
            transform: translateY(-1px);
        }}
        .stDownloadButton > button {{
            background-color: {PALETTE["warm_yellow"]} !important;
            color: {PALETTE["chocolate_brown"]} !important;
            border-radius: 10px !important;
            font-weight: 700 !important;
            border: 1px solid {PALETTE["subtle_gold"]} !important;
        }}

        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
        }}
        .stTabs [data-baseweb="tab"] {{
            background-color: {PALETTE["white"]};
            border-radius: 10px 10px 0 0;
            padding: 0.5rem 1rem;
            border: 1px solid rgba(67, 47, 46, 0.12);
            color: {PALETTE["chocolate_brown"]};
            font-weight: 600;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {PALETTE["butter_yellow"]} !important;
            border-bottom: 3px solid {PALETTE["forest_green"]} !important;
        }}

        /* Dataframe styling */
        div[data-testid="stDataFrame"] {{
            background: {PALETTE["white"]};
            border-radius: 12px;
            padding: 0.35rem;
            border: 1px solid rgba(67, 47, 46, 0.10);
        }}

        /* CozyOak printable log container */
        .waste-log-sheet {{
            background: {PALETTE["white"]};
            border-radius: 16px;
            padding: 1.5rem 1.75rem;
            border: 2px solid {PALETTE["forest_green"]};
            box-shadow: 0 12px 28px rgba(15, 61, 50, 0.12);
        }}
        .waste-log-pill {{
            background: {PALETTE["warm_yellow"]};
            color: {PALETTE["chocolate_brown"]};
            font-weight: 800;
            text-align: center;
            padding: 0.55rem 1rem;
            border-radius: 999px;
            letter-spacing: 0.08em;
            font-size: 0.85rem;
            margin-top: 0.75rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, badge: str = "ML-05 • Smart Canteen") -> None:
    """Render an editorial page banner with Chocolate Brown & Butter Yellow accents."""
    st.markdown(
        f"""
        <div class="canteen-header-banner">
            <span class="canteen-badge">{badge}</span>
            <h1 style="margin:0.15rem 0 0.2rem 0; font-size:1.85rem;">{title}</h1>
            <p style="margin:0; font-size:0.96rem; color:#5A4341;">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "", top_color: str = PALETTE["forest_green"]) -> None:
    """Render a crisp white rounded KPI card with colored top accent."""
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top-color:{top_color};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_callout(title: str, body: str, bg: str = PALETTE["butter_yellow"], border: str = PALETTE["subtle_gold"]) -> None:
    """Render a soft rounded callout box."""
    st.markdown(
        f"""
        <div style="background:{bg}; border-left:5px solid {border}; border-radius:12px; padding:0.95rem 1.15rem; margin:0.65rem 0;">
            <div style="font-weight:700; color:{PALETTE['chocolate_brown']}; margin-bottom:0.2rem;">{title}</div>
            <div style="font-size:0.92rem; color:{PALETTE['chocolate_brown']};">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_canteen_illustration_svg() -> str:
    """Custom SVG illustration combining the reference canteen counter, food tray, and 'No Food Waste' badge."""
    return f"""
    <svg viewBox="0 0 540 240" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Smart Canteen Counter and Meal Tray Illustration">
      <defs>
        <linearGradient id="counterGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{PALETTE['white']}"/>
          <stop offset="100%" stop-color="{PALETTE['powder_blue']}"/>
        </linearGradient>
      </defs>
      <!-- Soft backdrop -->
      <rect x="8" y="10" width="524" height="220" rx="22" fill="{PALETTE['cream']}" stroke="{PALETTE['subtle_gold']}" stroke-width="2"/>
      <!-- Serving counter -->
      <rect x="42" y="128" width="290" height="68" rx="12" fill="url(#counterGrad)" stroke="{PALETTE['chocolate_brown']}" stroke-width="2.5"/>
      <rect x="42" y="114" width="290" height="20" rx="6" fill="{PALETTE['warm_yellow']}" stroke="{PALETTE['chocolate_brown']}" stroke-width="2"/>
      <!-- Food trays on counter -->
      <rect x="65" y="92" width="58" height="22" rx="6" fill="{PALETTE['forest_green']}" stroke="{PALETTE['chocolate_brown']}" stroke-width="1.8"/>
      <circle cx="82" cy="103" r="6" fill="{PALETTE['butter_yellow']}"/>
      <circle cx="103" cy="103" r="6" fill="{PALETTE['tomato_red']}"/>
      <rect x="145" y="92" width="58" height="22" rx="6" fill="{PALETTE['leaf_green']}" stroke="{PALETTE['chocolate_brown']}" stroke-width="1.8"/>
      <circle cx="163" cy="103" r="6" fill="{PALETTE['white']}"/>
      <circle cx="183" cy="103" r="6" fill="{PALETTE['warm_yellow']}"/>
      <rect x="225" y="92" width="58" height="22" rx="6" fill="{PALETTE['powder_blue']}" stroke="{PALETTE['chocolate_brown']}" stroke-width="1.8"/>
      <circle cx="243" cy="103" r="6" fill="{PALETTE['leaf_green']}"/>
      <circle cx="264" cy="103" r="6" fill="{PALETTE['subtle_gold']}"/>
      <!-- Tagline ribbon -->
      <rect x="42" y="32" width="290" height="40" rx="12" fill="{PALETTE['chocolate_brown']}"/>
      <text x="187" y="57" text-anchor="middle" fill="{PALETTE['butter_yellow']}" font-size="15" font-weight="700" font-family="Georgia, serif">
        Eat What You Take • Zero Overprep
      </text>
      <!-- No Food Waste circular seal (from reference image 1) -->
      <circle cx="436" cy="118" r="66" fill="{PALETTE['tomato_red']}" stroke="{PALETTE['chocolate_brown']}" stroke-width="3"/>
      <circle cx="436" cy="118" r="56" fill="none" stroke="{PALETTE['butter_yellow']}" stroke-width="2" stroke-dasharray="4 3"/>
      <circle cx="436" cy="118" r="28" fill="{PALETTE['white']}"/>
      <path d="M422 118 Q436 102 450 118 Q436 132 422 118 Z" fill="{PALETTE['leaf_green']}"/>
      <text x="436" y="80" text-anchor="middle" fill="{PALETTE['white']}" font-size="12.5" font-weight="800" font-family="sans-serif">NO FOOD</text>
      <text x="436" y="164" text-anchor="middle" fill="{PALETTE['white']}" font-size="12.5" font-weight="800" font-family="sans-serif">WASTE</text>
    </svg>
    """


def apply_plotly_theme(fig, title: str = "") -> object:
    """Apply consistent warm Cream/White/Chocolate Brown styling to Plotly charts."""
    fig.update_layout(
        title=dict(text=title, font=dict(family="Fraunces, Georgia, serif", size=17, color=PALETTE["chocolate_brown"])),
        paper_bgcolor=PALETTE["white"],
        plot_bgcolor=PALETTE["cream"],
        font=dict(family="Plus Jakarta Sans, sans-serif", color=PALETTE["chocolate_brown"], size=12),
        colorway=[
            PALETTE["forest_green"],
            PALETTE["warm_yellow"],
            PALETTE["tomato_red"],
            PALETTE["powder_blue"],
            PALETTE["leaf_green"],
            PALETTE["subtle_gold"],
            PALETTE["chocolate_brown"],
        ],
        margin=dict(l=40, r=24, t=52, b=40),
        legend=dict(bgcolor="rgba(255,255,255,0.85)", bordercolor="rgba(67,47,46,0.12)", borderwidth=1),
    )
    fig.update_xaxes(gridcolor="rgba(67,47,46,0.08)", zerolinecolor="rgba(67,47,46,0.15)")
    fig.update_yaxes(gridcolor="rgba(67,47,46,0.08)", zerolinecolor="rgba(67,47,46,0.15)")
    return fig
