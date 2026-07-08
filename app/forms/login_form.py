from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="請輸入帳號"),
            Length(max=50, message="帳號長度不可超過 50")
        ]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired(message="請輸入密碼")]
    )

    submit = SubmitField("Login")