"""SQLite/SQLAlchemy engine, session management, and deterministic initial seed."""
from contextlib import contextmanager
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from config import DB_URL, DEFAULT_MENU_CATALOG

Base = declarative_base()

_connect_args = {"check_same_thread": False} if DB_URL.startswith("sqlite") else {}
engine = create_engine(DB_URL, connect_args=_connect_args, future=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


@contextmanager
def get_session():
    """Provide a transactional SQLAlchemy session scope."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Create all tables and seed default menu items, sample events, and surprise day if empty."""
    from database.models import CampusEvent, MenuItem, SurpriseDayRecord

    Base.metadata.create_all(bind=engine)
    with get_session() as db:
        if db.query(MenuItem).count() == 0:
            for item in DEFAULT_MENU_CATALOG:
                db.add(MenuItem(**item))

        if db.query(CampusEvent).count() == 0:
            sample_events = [
                CampusEvent(
                    event_date=date(2026, 12, 18),
                    meal_slot="Lunch",
                    event_name="Annual Tech Symposium",
                    event_type="Tech Fest",
                    expected_multiplier=1.35,
                    is_cancelled=False,
                    approved_by="Dean Student Affairs",
                    notes="Inter-college symposium; +35% lunch footfall expected.",
                ),
                CampusEvent(
                    event_date=date(2026, 12, 22),
                    meal_slot="Snacks",
                    event_name="Winter Cultural Evening",
                    event_type="Cultural Fest",
                    expected_multiplier=1.40,
                    is_cancelled=False,
                    approved_by="Cultural Committee",
                    notes="High snacks demand expected between 4 PM and 6 PM.",
                ),
                CampusEvent(
                    event_date=date(2026, 12, 24),
                    meal_slot="Lunch",
                    event_name="Department Seminar Day",
                    event_type="Seminar",
                    expected_multiplier=1.20,
                    is_cancelled=False,
                    approved_by="HOD CSE",
                    notes="Guest lecture lunch surge.",
                ),
            ]
            db.add_all(sample_events)

        if db.query(SurpriseDayRecord).count() == 0:
            db.add(
                SurpriseDayRecord(
                    surprise_date=date(2026, 10, 14),
                    meal_slot="Lunch",
                    item_id="ITEM_BIRYANI",
                    expected_demand=128.0,
                    actual_observed_demand=208.0,
                    root_cause="Unannounced regional sports tournament visitors + heavy rain kept students on campus instead of eating outside.",
                    lesson_learned="Log external visitor counts and sudden rain advisories in campus events calendar; widen uncertainty buffer on rainy mid-week days.",
                    documented_by="ML-05 Team",
                )
            )


def reset_db():
    """Drop and recreate all tables (used primarily in automated test suites)."""
    Base.metadata.drop_all(bind=engine)
    init_db()
