from sqlalchemy import CheckConstraint

from app.extensions import db


class Request(db.Model):
    __tablename__ = "requests"

    __table_args__ = (
        # =====================
        # Basic checks
        # =====================
        CheckConstraint(
            "pgp_type IN ('PGP', 'N-PGP')",
            name="chk_requests_pgp_type"
        ),

        CheckConstraint(
            """
            (
                pgp_type = 'N-PGP'
                AND product_project = 'N-PGP'
                AND module = 'N-PGP'
            )
            OR
            (
                pgp_type = 'PGP'
                AND product_project <> 'N-PGP'
                AND module <> 'N-PGP'
            )
            """,
            name="chk_requests_pgp_rule"
        ),

        # =====================
        # Risk type checks
        # =====================
        CheckConstraint(
            "electrical IN ('Y', 'N')",
            name="chk_requests_electrical"
        ),
        CheckConstraint(
            "ionizing_radiation IN ('Y', 'N')",
            name="chk_requests_ionizing_radiation"
        ),
        CheckConstraint(
            "laser IN ('Y', 'N')",
            name="chk_requests_laser"
        ),
        CheckConstraint(
            "lifting IN ('Y', 'N')",
            name="chk_requests_lifting"
        ),
        CheckConstraint(
            "chemical_gas IN ('Y', 'N')",
            name="chk_requests_chemical_gas"
        ),
        CheckConstraint(
            "thermal IN ('Y', 'N')",
            name="chk_requests_thermal"
        ),
        CheckConstraint(
            "ergonomics IN ('Y', 'N')",
            name="chk_requests_ergonomics"
        ),
        CheckConstraint(
            "mechanical IN ('Y', 'N')",
            name="chk_requests_mechanical"
        ),
        CheckConstraint(
            "work_high_tool IN ('Y', 'N')",
            name="chk_requests_work_high_tool"
        ),
        CheckConstraint(
            "safety_risk IN ('Y', 'N')",
            name="chk_requests_safety_risk"
        ),

        # =====================
        # Safety / PR checks
        # =====================
        CheckConstraint(
            "safety_certified IN ('Y', 'N')",
            name="chk_requests_safety_certified"
        ),

        CheckConstraint(
            "pr_status IN ('未開PR', '已開PR')",
            name="chk_requests_pr_status"
        ),

        # =====================
        # CP result checks
        # =====================
        CheckConstraint(
            """
            cp_minus1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp_minus1_result IS NULL
            """,
            name="chk_requests_cp_minus1_result"
        ),

        CheckConstraint(
            """
            cp0_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp0_result IS NULL
            """,
            name="chk_requests_cp0_result"
        ),

        CheckConstraint(
            """
            cp1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp1_result IS NULL
            """,
            name="chk_requests_cp1_result"
        ),

        CheckConstraint(
            """
            cp2_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp2_result IS NULL
            """,
            name="chk_requests_cp2_result"
        ),

        CheckConstraint(
            """
            cp3_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp3_result IS NULL
            """,
            name="chk_requests_cp3_result"
        ),

        {"sqlite_autoincrement": True},
    )

    # =====================
    # Basic Information
    # =====================
    id = db.Column(
        db.Integer,
        primary_key=True
    )

    ntsr_no = db.Column(
        db.String(30),
        unique=True,
        nullable=True,
        index=True
    )

    applicant_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    pgp_type = db.Column(
        db.String(10),
        nullable=False
    )

    product_project = db.Column(
        db.String(100),
        nullable=False
    )

    module = db.Column(
        db.String(100),
        nullable=False
    )

    part_no = db.Column(
        db.String(100),
        nullable=False
    )

    part_description = db.Column(
        db.String(255),
        nullable=False
    )

    coordinator = db.Column(
        db.String(100),
        nullable=False
    )

    pr_issuer = db.Column(
        db.String(100),
        nullable=False
    )

    pr_issuer_dept = db.Column(
        db.String(100),
        nullable=False
    )

    ntsr_register_date = db.Column(
        db.Date,
        nullable=False
    )

    # =====================
    # Risk Type
    # =====================
    electrical = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    ionizing_radiation = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    laser = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    lifting = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    chemical_gas = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    thermal = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    ergonomics = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    mechanical = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    work_high_tool = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    safety_risk = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    # =====================
    # Safety Information
    # =====================
    safety_certified = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

    safety_certification = db.Column(
        db.Text,
        nullable=False
    )

    function_description = db.Column(
        db.Text,
        nullable=False
    )

    r_status = db.Column(
        db.String(50),
        nullable=False
    )

    work_center = db.Column(
        db.String(255),
        nullable=False
    )

    area_owner = db.Column(
        db.String(100),
        nullable=False
    )

    # tool_user 現在是文字欄位，不綁 users table
    tool_user = db.Column(
        db.String(100),
        nullable=False
    )

    # =====================
    # Planned Date
    # =====================
    pr_status = db.Column(
        db.String(10),
        nullable=False
    )

    planned_pr_date = db.Column(
        db.Date,
        nullable=False
    )

    planned_entry_date = db.Column(
        db.Date,
        nullable=False
    )

    # =====================
    # CP-1 Pre-screen
    # =====================
    cp_minus1_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    cp_minus1_result = db.Column(
        db.String(50),
        nullable=True,
        default=" -- "
    )

    cp_minus1_date = db.Column(
        db.Date,
        nullable=True
    )

    cp_minus1_notes = db.Column(
        db.Text,
        nullable=True
    )

    # =====================
    # CP0
    # =====================
    cp0_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    cp0_result = db.Column(
        db.String(50),
        nullable=True,
        default=" -- "
    )

    cp0_date = db.Column(
        db.Date,
        nullable=True
    )

    cp0_notes = db.Column(
        db.Text,
        nullable=True
    )

    # =====================
    # CP1
    # =====================
    cp1_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    cp1_result = db.Column(
        db.String(50),
        nullable=True,
        default=" -- "
    )

    cp1_date = db.Column(
        db.Date,
        nullable=True
    )

    cp1_notes = db.Column(
        db.Text,
        nullable=True
    )

    # =====================
    # CP2
    # =====================
    cp2_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    cp2_result = db.Column(
        db.String(50),
        nullable=True,
        default=" -- "
    )

    cp2_date = db.Column(
        db.Date,
        nullable=True
    )

    cp2_notes = db.Column(
        db.Text,
        nullable=True
    )

    # =====================
    # CP3
    # =====================
    cp3_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    cp3_result = db.Column(
        db.String(50),
        nullable=True,
        default=" -- "
    )

    cp3_date = db.Column(
        db.Date,
        nullable=True
    )

    cp3_notes = db.Column(
        db.Text,
        nullable=True
    )

    # =====================
    # System
    # =====================
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now()
    )

    # =====================
    # Relationships
    # =====================
    applicant = db.relationship(
        "User",
        foreign_keys=[applicant_id]
    )

    cp_minus1_reviewer = db.relationship(
        "User",
        foreign_keys=[cp_minus1_reviewer_id]
    )

    cp0_reviewer = db.relationship(
        "User",
        foreign_keys=[cp0_reviewer_id]
    )

    cp1_reviewer = db.relationship(
        "User",
        foreign_keys=[cp1_reviewer_id]
    )

    cp2_reviewer = db.relationship(
        "User",
        foreign_keys=[cp2_reviewer_id]
    )

    cp3_reviewer = db.relationship(
        "User",
        foreign_keys=[cp3_reviewer_id]
    )

    custom_fields = db.relationship(
        "CustomField",
        back_populates="request",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # =====================
    # Helper properties
    # =====================
    @property
    def is_cp_minus1_pending(self) -> bool:
        return self.cp_minus1_result in (None, " -- ")

    @property
    def is_cp0_pending(self) -> bool:
        return self.cp_minus1_result == "Passed" and self.cp0_result in (None, " -- ")

    @property
    def is_cp1_pending(self) -> bool:
        return self.cp0_result == "Passed" and self.cp1_result in (None, " -- ")

    @property
    def is_cp2_pending(self) -> bool:
        return self.cp1_result == "Passed" and self.cp2_result in (None, " -- ")

    @property
    def is_cp3_pending(self) -> bool:
        return self.cp2_result == "Passed" and self.cp3_result in (None, " -- ")

    @property
    def is_cancelled(self) -> bool:
        return "Cancel" in (
            self.cp_minus1_result,
            self.cp0_result,
            self.cp1_result,
            self.cp2_result,
            self.cp3_result,
        )

    @property
    def is_requires_action(self) -> bool:
        return "Requires action" in (
            self.cp_minus1_result,
            self.cp0_result,
            self.cp1_result,
            self.cp2_result,
            self.cp3_result,
        )

    @property
    def is_completed(self) -> bool:
        return self.cp3_result == "Passed"

    # =====================
    # Helper methods
    # =====================
    def calculate_safety_risk(self):
        risk_values = [
            self.electrical,
            self.ionizing_radiation,
            self.laser,
            self.lifting,
            self.chemical_gas,
            self.thermal,
            self.ergonomics,
            self.mechanical,
            self.work_high_tool,
        ]

        self.safety_risk = "Y" if any(value == "Y" for value in risk_values) else "N"

    def __repr__(self):
        return f"<Request id={self.id} ntsr_no={self.ntsr_no}>"
