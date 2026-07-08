from app.extensions import db
from sqlalchemy import CheckConstraint


class Request(db.Model):
    __tablename__ = "requests"

    __table_args__ = (

        # =====================
        # Basic checks
        # =====================
        CheckConstraint("pgp_type IN ('PGP', 'N-PGP')"),

        CheckConstraint("""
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
        """),

        # =====================
        # Risk type checks
        # =====================
        CheckConstraint("electrical IN ('Y','N')"),
        CheckConstraint("ionizing_radiation IN ('Y','N')"),
        CheckConstraint("laser IN ('Y','N')"),
        CheckConstraint("lifting IN ('Y','N')"),
        CheckConstraint("chemical_gas IN ('Y','N')"),
        CheckConstraint("thermal IN ('Y','N')"),
        CheckConstraint("ergonomics IN ('Y','N')"),
        CheckConstraint("mechanical IN ('Y','N')"),
        CheckConstraint("work_high_tool IN ('Y','N')"),
        CheckConstraint("safety_risk IN ('Y','N')"),

        # =====================
        # Safety / PR checks
        # =====================
        CheckConstraint("safety_certified IN ('Y','N')"),
        CheckConstraint("pr_status IN ('未開PR','已開PR')"),

        # =====================
        # CP result checks
        # =====================
        CheckConstraint("""
            cp_minus1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp_minus1_result IS NULL
        """),

        CheckConstraint("""
            cp0_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp0_result IS NULL
        """),

        CheckConstraint("""
            cp1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp1_result IS NULL
        """),

        CheckConstraint("""
            cp2_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp2_result IS NULL
        """),

        CheckConstraint("""
            cp3_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel'
            )
            OR cp3_result IS NULL
        """),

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
        nullable=True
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
    cp_minus1_reviewer = db.Column(
        db.String(100),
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
    cp0_reviewer = db.Column(
        db.String(100),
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
    cp1_reviewer = db.Column(
        db.String(100),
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
    cp2_reviewer = db.Column(
        db.String(100),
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
    cp3_reviewer = db.Column(
        db.String(100),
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
        server_default=db.func.now(),
        nullable=False
    )

    # =====================
    # Relationships
    # =====================
    applicant = db.relationship(
        "User",
        foreign_keys=[applicant_id]
    )

    custom_fields = db.relationship(
        "CustomField",
        back_populates="request",
        uselist=False,
        cascade="all, delete-orphan"
    )

    # =====================
    # Helper
    # =====================
    def calculate_safety_risk(self):
        fields = [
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

        self.safety_risk = "Y" if any(value == "Y" for value in fields) else "N"

    def __repr__(self):
        return f"<Request {self.ntsr_no}>"