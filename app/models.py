from datetime import datetime, date
from sqlalchemy import (String, Integer, DateTime, Date, ForeignKey, Index,
                        CheckConstraint, UniqueConstraint, text, func)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    role: Mapped[str] = mapped_column(String(10), default="member", server_default="member")
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)     # always lowercase
    phone: Mapped[str] = mapped_column(String(16), unique=True)      # E.164, e.g. +919876543210
    password_hash: Mapped[str] = mapped_column(String(255))
    age: Mapped[int | None]
    city: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint("role IN ('admin','member')", name="ck_users_role"),
        CheckConstraint("email = lower(email)", name="ck_users_email_lower"),
        CheckConstraint(r"phone ~ '^\+[1-9][0-9]{7,14}$'", name="ck_users_phone_e164"),
        CheckConstraint("age IS NULL OR age BETWEEN 10 AND 100", name="ck_users_age"),
        # At most ONE row with role='admin' can ever exist.
        Index("uq_single_admin", "role", unique=True, postgresql_where=text("role = 'admin'")),
    )


class Membership(Base):
    __tablename__ = "memberships"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    renewed_on: Mapped[date] = mapped_column(Date)          # server's IST date when admin renewed
    gap_days: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_continuation: Mapped[bool] = mapped_column(default=False, server_default="false")
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # pending your OK

    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_membership_dates"),
        CheckConstraint("gap_days >= 0", name="ck_membership_gap"),
        # One renewal per member per day (blocks accidental double renewals)
        UniqueConstraint("user_id", "renewed_on", name="uq_one_renewal_per_day"),
    )


class Attendance(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    photo_url: Mapped[str | None] = mapped_column(String(500))   # NULL after the retention job deletes it
    checked_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # server clock
    local_date: Mapped[date] = mapped_column(Date)                            # IST date
    status: Mapped[str] = mapped_column(String(10), default="approved", server_default="approved")

    __table_args__ = (
        UniqueConstraint("user_id", "local_date", name="uq_one_checkin_per_day"),
        CheckConstraint("status IN ('approved','rejected')", name="ck_attendance_status"),
    )


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(50))         # e.g. "renew", "delete_user"
    target_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    details: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())