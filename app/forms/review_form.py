from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    TextAreaField,
    SelectField,
    DateField,
    SubmitField,
)
from wtforms.validators import Optional, Length


# =====================
# Common choices
# =====================

YESNO_CHOICES = [
    ("Y", "Yes"),
    ("N", "No"),
]

PGP_TYPE_CHOICES = [
    ("PGP", "PGP"),
    ("N-PGP", "N-PGP"),
]

PR_STATUS_CHOICES = [
    ("未開PR", "未開PR"),
    ("已開PR", "已開PR"),
]

CP_RESULT_CHOICES = [
    (" -- ", "--"),
    ("Requires action", "Requires action"),
    ("Passed", "Passed"),
    ("Cancel", "Cancel"),
]


class EHSReviewForm(FlaskForm):
    # =====================
    # Basic Information
    # =====================

    pgp_type = SelectField(
        "PGP / N-PGP",
        choices=PGP_TYPE_CHOICES,
        validators=[Optional()]
    )

    product_project = StringField(
        "Product / Project",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    module = StringField(
        "Module",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    part_no = StringField(
        "Part No",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    part_description = StringField(
        "Part Description",
        validators=[
            Optional(),
            Length(max=255)
        ]
    )

    coordinator = StringField(
        "Coordinator",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    pr_issuer = StringField(
        "PR Issuer",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    pr_issuer_dept = StringField(
        "PR Issuer Dept",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    ntsr_register_date = DateField(
        "NTSR Register Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    # =====================
    # Risk Type
    # =====================

    electrical = SelectField(
        "Electrical",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    ionizing_radiation = SelectField(
        "Ionizing Radiation",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    laser = SelectField(
        "Laser",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    lifting = SelectField(
        "Lifting",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    chemical_gas = SelectField(
        "Chemical / Gas",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    thermal = SelectField(
        "Thermal",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    ergonomics = SelectField(
        "Ergonomics",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    mechanical = SelectField(
        "Mechanical",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    work_high_tool = SelectField(
        "Work @ High Tool",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    # =====================
    # Safety Information
    # =====================

    sra = SelectField(
        "SRA",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )


    safety_certified = SelectField(
        "Safety Certified",
        choices=YESNO_CHOICES,
        validators=[Optional()]
    )

    safety_certification = TextAreaField(
        "Safety Certification",
        validators=[Optional()]
    )

    function_description = TextAreaField(
        "Function Description",
        validators=[Optional()]
    )

    r_status = StringField(
        "R Status",
        validators=[
            Optional(),
            Length(max=50)
        ]
    )

    work_center = StringField(
        "Work Center",
        validators=[
            Optional(),
            Length(max=255)
        ]
    )

    area_owner = StringField(
        "Area Owner",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    tool_user = StringField(
        "Tool User",
        validators=[
            Optional(),
            Length(max=100)
        ]
    )

    # =====================
    # Planned Date
    # =====================

    pr_status = SelectField(
        "PR Status",
        choices=PR_STATUS_CHOICES,
        validators=[Optional()]
    )

    planned_pr_date = DateField(
        "Planned PR Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    planned_entry_date = DateField(
        "Planned Entry Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    # =====================
    # CP-1 Pre-screen
    # =====================
    cp_minus1_reviewer = StringField("CP-1 Reviewer")

    cp_minus1_result = SelectField(
        "CP-1 Result",
        choices=CP_RESULT_CHOICES,
        validators=[Optional()]
    )

    cp_minus1_date = DateField(
        "CP-1 Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    cp_minus1_notes = TextAreaField(
        "CP-1 Notes",
        validators=[Optional()]
    )

    # =====================
    # CP0
    # =====================
    cp0_reviewer = StringField("CP0 Reviewer")

    cp0_result = SelectField(
        "CP0 Result",
        choices=CP_RESULT_CHOICES,
        validators=[Optional()]
    )

    cp0_date = DateField(
        "CP0 Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    cp0_notes = TextAreaField(
        "CP0 Notes",
        validators=[Optional()]
    )

    # =====================
    # CP1
    # =====================
    cp1_reviewer = StringField("CP1 Reviewer")

    cp1_result = SelectField(
        "CP1 Result",
        choices=CP_RESULT_CHOICES,
        validators=[Optional()]
    )

    cp1_date = DateField(
        "CP1 Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    cp1_notes = TextAreaField(
        "CP1 Notes",
        validators=[Optional()]
    )

    # =====================
    # CP2
    # =====================
    cp2_reviewer = StringField("CP2 Reviewer")

    cp2_result = SelectField(
        "CP2 Result",
        choices=CP_RESULT_CHOICES,
        validators=[Optional()]
    )

    cp2_date = DateField(
        "CP2 Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    cp2_notes = TextAreaField(
        "CP2 Notes",
        validators=[Optional()]
    )

    # =====================
    # CP3
    # =====================
    cp3_reviewer = StringField("CP3 Reviewer")
    
    cp3_result = SelectField(
        "CP3 Result",
        choices=CP_RESULT_CHOICES,
        validators=[Optional()]
    )

    cp3_date = DateField(
        "CP3 Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    cp3_notes = TextAreaField(
        "CP3 Notes",
        validators=[Optional()]
    )

    submit = SubmitField("Save")