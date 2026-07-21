from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, TextAreaField, SubmitField, DateField
from wtforms.validators import DataRequired, Optional, Length
from app.forms.review_form import EHSReviewForm

# Common Choices
# DB allowed values:
# - " -- "
# - "Requires action"
# - "Passed"
# - "Cancel"
# =========================

CP_RESULT_CHOICES = [
    (" -- ", " -- "),
    ("Requires action", "Requires action"),
    ("Passed", "Passed"),
    ("Cancel", "Cancel"),
]


# =========================
# CP1 Review Form
# =========================
class CP1ReviewForm(FlaskForm):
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

    submit = SubmitField("Submit CP1")


# =========================
# CP2 Review Form
# =========================
class CP2ReviewForm(FlaskForm):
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

    submit = SubmitField("Submit CP2")


# =========================
# CP3 Review Form
# Used by TC route
# =========================
from wtforms import StringField, SelectField, TextAreaField, DateField
from wtforms.validators import Optional


class CP3ReviewForm(FlaskForm):
    cp3_reviewer = StringField(
        "CP3 Reviewer",
        validators=[Optional()]
    )

    cp3_result = SelectField(
        "CP3 Result",
        choices=[
            (" -- ", " -- "),
            ("Requires action", "Requires action"),
            ("Passed", "Passed"),
            ("Cancel", "Cancel"),
        ],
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


    submit = SubmitField("Submit CP3")


# =========================
# Intake Review Form
# Used by TC route for Case Intake
# =========================
class IntakeReviewForm(FlaskForm):
    intake_result = SelectField(
        "Intake Result",
        choices=[
            (" -- ", " -- "),
            ("Y", "Accept (Y)"),
            ("N", "Reject (N)"),
        ],
        validators=[Optional()],
        default=" -- "
    )

    intake_date = DateField(
        "Intake Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    intake_reviewer = StringField(
        "Intake Reviewer",
        validators=[Optional()]
    )

    intake_notes = TextAreaField(
        "Intake Notes",
        validators=[Optional()]
    )

    submit = SubmitField("Submit Intake")


# =========================
# TC Review Form (Unified for TC Intake & CP3)
# =========================
class TCReviewForm(EHSReviewForm):
    intake_result = SelectField(
        "Intake Result",
        choices=[
            (" -- ", " -- "),
            ("Y", "Accept (Y)"),
            ("N", "Reject (N)"),
        ],
        validators=[Optional()],
        default=" -- "
    )

    intake_date = DateField(
        "Intake Date",
        format="%Y-%m-%d",
        validators=[Optional()]
    )

    intake_reviewer = StringField(
        "Intake Reviewer",
        validators=[Optional()]
    )

    intake_notes = TextAreaField(
        "Intake Notes",
        validators=[Optional()]
    )

