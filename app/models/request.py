from app.extensions import db
from sqlalchemy import CheckConstraint


class Request(db.Model):
    __tablename__ = "requests"

    __table_args__ = (

        # =====================
        # Basic checks
        # =====================
        CheckConstraint("pgp_type IN ('PGP', 'N-PGP', 'NA')"),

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
        CheckConstraint("electrical IN ('Y','N','NA')"),
        CheckConstraint("ionizing_radiation IN ('Y','N','NA')"),
        CheckConstraint("laser IN ('Y','N','NA')"),
        CheckConstraint("lifting IN ('Y','N','NA')"),
        CheckConstraint("chemical_gas IN ('Y','N','NA')"),
        CheckConstraint("thermal IN ('Y','N','NA')"),
        CheckConstraint("ergonomics IN ('Y','N','NA')"),
        CheckConstraint("mechanical IN ('Y','N','NA')"),
        CheckConstraint("work_high_tool IN ('Y','N','NA')"),
        CheckConstraint("safety_risk IN ('Y','N','NA')"),

        # =====================
        # Safety / PR checks
        # =====================
        CheckConstraint("safety_certified IN ('Y','N','NA')"),
        CheckConstraint("pr_status IN ('未開PR','已開PR','NA')"),

        # =====================
        # CP result checks
        # =====================
        CheckConstraint("""
            cp_minus1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel',
                'NA'
            )
            OR cp_minus1_result IS NULL
        """),

        CheckConstraint("""
            cp0_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel',
                'NA'
            )
            OR cp0_result IS NULL
        """),

        CheckConstraint("""
            cp1_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel',
                'NA'
            )
            OR cp1_result IS NULL
        """),

        CheckConstraint("""
            cp2_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel',
                'NA'
            )
            OR cp2_result IS NULL
        """),

        CheckConstraint("""
            cp3_result IN (
                ' -- ',
                'Requires action',
                'Passed',
                'Cancel',
                'NA'
            )
            OR cp3_result IS NULL
        """),

        CheckConstraint("intake_result IN (' -- ', 'Y', 'N') OR intake_result IS NULL"),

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
    sra = db.Column(
        db.String(1),
        nullable=False,
        default="N"
    )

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
    # TC Case Intake
    # =====================
    intake_result = db.Column(
        db.String(20),
        nullable=True,
        default=" -- "
    )

    intake_date = db.Column(
        db.Date,
        nullable=True
    )

    intake_reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    intake_notes = db.Column(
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
    # Dynamic Custom Data
    # =====================
    dynamic_data = db.Column(
        db.JSON,
        nullable=True,
        default=dict
    )

    # =====================
    # Relationships
    # =====================
    applicant = db.relationship(
        "User",
        foreign_keys=[applicant_id]
    )

    intake_reviewer = db.relationship(
        "User",
        foreign_keys=[intake_reviewer_id]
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

    @property
    def custom_fields_mapped(self):
        """將儲存的 custom_data 與目前資料庫中的定義對照，回傳帶有顯示名稱的自訂欄位列表"""
        from app.models.custom_field_definition import CustomFieldDefinition
        definitions = CustomFieldDefinition.query.all()
        mapping = {df.field_key: df.display_name for df in definitions}
        
        result = []
        if self.custom_data:
            # 依據創建順序排序以維持介面一致性
            for df in definitions:
                if df.field_key in self.custom_data:
                    result.append({
                        "display_name": df.display_name,
                        "value": self.custom_data[df.field_key]
                    })
            # 防禦性處理：若有定義中被刪除但 custom_data 仍存在的欄位，也將其顯示出來
            for key, val in self.custom_data.items():
                if key not in mapping:
                    result.append({
                        "display_name": key,
                        "value": val
                    })
        return result

    def __repr__(self):
        return f"<Request {self.ntsr_no}>"