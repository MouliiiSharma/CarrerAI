# skillgap/src/database.py
"""
Relational Database Layer — CareerAI
--------------------------------------
Supports both SQLite (default, zero-configuration local file)
and PostgreSQL (production via DATABASE_URL environment variable).

Tables:
    - users: User credentials, roles (student/recruiter/admin), timestamps
    - match_records: Historical record of candidate evaluations & fit scores
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent / "data"

# Auto-detect PostgreSQL or default to local SQLite database
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    db_file = DATA_DIR / "career_ai.db"
    DATABASE_URL = f"sqlite:///{db_file}"

# SQLite requires check_same_thread=False
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="student", nullable=False)  # student, recruiter, faculty_admin
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    matches = relationship("MatchRecord", back_populates="user", cascade="all, delete-orphan")


class MatchRecord(Base):
    __tablename__ = "match_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    candidate_name = Column(String(255), nullable=False)
    target_role = Column(String(100), nullable=False)
    fit_score = Column(Float, nullable=False)
    ml_fit_probability = Column(Float, nullable=True)
    recommendation = Column(String(10), nullable=False)
    matched_skills = Column(Text, nullable=True)
    missing_required = Column(Text, nullable=True)
    missing_preferred = Column(Text, nullable=True)
    experience_years = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="matches")


def init_db():
    """Create all tables if they do not already exist."""
    Base.metadata.create_all(bind=engine)
    print(f"[Database] Initialized tables on: {DATABASE_URL}")


def get_db():
    """FastAPI dependency to yield a database session per request."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
