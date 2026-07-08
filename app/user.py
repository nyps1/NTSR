from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import CheckConstraint

from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'ehs', 'tc')",
            name="chk_users_role"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.Text, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    # =====================
    # Relationships
    # =====================

    # 使用者自己提交的申請單
    submitted_requests = db.relationship(
        "Request",
        foreign_keys="Request.applicant_id",
        back_populates="applicant",
        lazy=True
    )

    # CP1 reviewer
    cp1_reviewed_requests = db.relationship(
        "Request",
        foreign_keys="Request.cp1_reviewer_id",
        back_populates="cp1_reviewer",
        lazy=True
    )

    # CP1 host
    cp1_hosted_requests = db.relationship(
        "Request",
        foreign_keys="Request.cp1_host_id",
        back_populates="cp1_host",
        lazy=True
    )

    # CP2 host
    cp2_hosted_requests = db.relationship(
        "Request",
        foreign_keys="Request.cp2_host_id",
        back_populates="cp2_host",
        lazy=True
    )

    # =====================
    # Password helpers
    # =====================
    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self):
        return f"<User id={self.id} username={self.username} role={self.role}>"