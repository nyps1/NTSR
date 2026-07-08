from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    SelectField,
    DateField,
    SubmitField,
)
from wtforms.validators import DataRequired, Length


# =====================
# Common choices
# =====================

YES_NO_CHOICES_REQUIRED = [
    ("", "-- Select --"),
    ("Y", "Y"),
    ("N", "N"),
]

PR_STATUS_CHOICES = [
    ("", "-- Select --"),
    ("未開PR", "未開PR"),
    ("已開PR", "已開PR"),
]


class RequestForm(FlaskForm):
    # =====================
    # Basic Classification
    # choices 由 user_routes.py 從 DB 動態塞入
    # =====================

    pgp_type = SelectField(
        "PGP / N-PGP",
        choices=[],
        validators=[DataRequired(message="請選擇 PGP / N-PGP")]
    )

    product_project = SelectField(
        "Product / Project",
        choices=[],
        validators=[DataRequired(message="請選擇 Product / Project")]
    )

    module = SelectField(
        "Module",
        choices=[],
        validators=[DataRequired(message="請選擇 Module")]
    )

    # =====================
    # Basic Information
    # DB: NOT NULL
    # =====================

    part_no = StringField(
        "Part No. (12NC)",
        validators=[
            DataRequired(message="請填寫 Part No."),
            Length(max=100)
        ]
    )

    part_description = StringField(
        "Part Description",
        validators=[
            DataRequired(message="請填寫 Part Description"),
            Length(max=255)
        ]
    )

    coordinator = StringField(
        "Coordinator",
        validators=[
            DataRequired(message="請填寫 Coordinator"),
            Length(max=100)
        ]
    )

    pr_issuer = StringField(
        "PR Issuer",
        validators=[
            DataRequired(message="請填寫 PR Issuer"),
            Length(max=100)
        ]
    )

    pr_issuer_dept = StringField(
        "PR Issuer Dept",
        validators=[
            DataRequired(message="請填寫 PR Issuer Dept"),
            Length(max=100)
        ]
    )

    ntsr_register_date = DateField(
        "NTSR Register Date",
        format="%Y-%m-%d",
        validators=[
            DataRequired(message="請填寫 NTSR Register Date")
        ]
    )

    # =====================
    # Risk Type
    # DB: NOT NULL, default N, CHECK Y/N
    # 前端仍設必填，避免空值送出
    # =====================

    electrical = SelectField(
        "Electrical",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Electrical")]
    )

    ionizing_radiation = SelectField(
        "Ionizing Radiation",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Ionizing Radiation")]
    )

    laser = SelectField(
        "Laser",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Laser")]
    )

    lifting = SelectField(
        "Lifting",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Lifting")]
    )

    chemical_gas = SelectField(
        "Chemical / Gas",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Chemical / Gas")]
    )

    thermal = SelectField(
        "Thermal",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Thermal")]
    )

    ergonomics = SelectField(
        "Ergonomics",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Ergonomics")]
    )

    mechanical = SelectField(
        "Mechanical",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Mechanical")]
    )

    work_high_tool = SelectField(
        "Work @ High Tool",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Work @ High Tool")]
    )

    # =====================
    # Safety Information
    # DB: NOT NULL
    # =====================

    safety_certified = SelectField(
        "Safety Certified",
        choices=YES_NO_CHOICES_REQUIRED,
        validators=[DataRequired(message="請選擇 Safety Certified")]
    )

    safety_certification = TextAreaField(
        "Safety Certification",
        validators=[
            DataRequired(message="請填寫 Safety Certification")
        ]
    )

    function_description = TextAreaField(
        "Function Description",
        validators=[
            DataRequired(message="請填寫 Function Description")
        ]
    )

    r_status = StringField(
        "R Status",
        validators=[
            DataRequired(message="請填寫 R Status"),
            Length(max=50)
        ]
    )

    work_center = StringField(
        "Location / Work Center",
        validators=[
            DataRequired(message="請填寫 Work Center"),
            Length(max=255)
        ]
    )

    area_owner = StringField(
        "Area Owner",
        validators=[
            DataRequired(message="請填寫 Area Owner"),
            Length(max=100)
        ]
    )

    # tool_user 現在是文字欄位，不綁 users table
    tool_user = StringField(
        "Tool User",
        validators=[
            DataRequired(message="請填寫 Tool User"),
            Length(max=100)
        ]
    )

    # =====================
    # Planned Date
    # DB: NOT NULL
    # =====================

    pr_status = SelectField(
        "PR Status",
        choices=PR_STATUS_CHOICES,
        validators=[DataRequired(message="請選擇 PR Status")]
    )

    planned_pr_date = DateField(
        "Planned PR Date",
        format="%Y-%m-%d",
        validators=[
            DataRequired(message="請填寫 Planned PR Date")
        ]
    )

    planned_entry_date = DateField(
        "Planned Entry Date",
        format="%Y-%m-%d",
        validators=[
            DataRequired(message="請填寫 Planned Entry Date")
        ]
    )

    submit = SubmitField("Submit")

    # =====================
    # Dynamic dropdown choices
    # user_routes.py 必須在 validate_on_submit() 前呼叫
    # =====================

    def set_master_choices(self, pgp_types, products, modules):
        self.pgp_type.choices = [
            ("", "-- Select --")
        ] + [
            (x.name, x.name)
            for x in pgp_types
            if getattr(x, "is_active", True)
        ]

        self.product_project.choices = [
            ("", "-- Select --")
        ] + [
            (x.name, x.name)
            for x in products
            if getattr(x, "is_active", True)
        ]

        self.module.choices = [
            ("", "-- Select --")
        ] + [
            (x.name, x.name)
            for x in modules
            if getattr(x, "is_active", True)
        ]

    # =====================
    # Custom validation
    # 對應 DB PGP rule:
    #
    # N-PGP:
    #   product_project 必須是 N-PGP
    #   module 必須是 N-PGP
    #
    # PGP:
    #   product_project 不能是 N-PGP
    #   module 不能是 N-PGP
    # =====================

    def validate(self, extra_validators=None):
        is_valid = super().validate(extra_validators=extra_validators)

        if not is_valid:
            return False

        pgp_type = self.pgp_type.data
        product_project = self.product_project.data
        module = self.module.data

        if pgp_type == "N-PGP":
            if product_project != "N-PGP":
                self.product_project.errors.append(
                    "PGP Type 為 N-PGP 時，Product / Project 必須為 N-PGP"
                )
                is_valid = False

            if module != "N-PGP":
                self.module.errors.append(
                    "PGP Type 為 N-PGP 時，Module 必須為 N-PGP"
                )
                is_valid = False

        elif pgp_type == "PGP":
            if product_project == "N-PGP":
                self.product_project.errors.append(
                    "PGP Type 為 PGP 時，Product / Project 不能為 N-PGP"
                )
                is_valid = False

            if module == "N-PGP":
                self.module.errors.append(
                    "PGP Type 為 PGP 時，Module 不能為 N-PGP"
                )
                is_valid = False

        return is_valid