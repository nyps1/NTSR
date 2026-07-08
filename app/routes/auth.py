from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app.forms import LoginForm
from app.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.role == "user":
            return redirect(url_for("user.dashboard"))
        elif current_user.role == "ehs":
            return redirect(url_for("ehs.dashboard"))
        elif current_user.role == "tc":
            return redirect(url_for("tc.dashboard"))
        elif current_user.role == "admin":
            return redirect(url_for("admin.master_data_home"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.role == "user":
            return redirect(url_for("user.dashboard"))
        elif current_user.role == "ehs":
            return redirect(url_for("ehs.dashboard"))
        elif current_user.role == "tc":
            return redirect(url_for("tc.dashboard"))
        elif current_user.role == "admin":
            return redirect(url_for("admin.master_data_home"))

    form = LoginForm()

    print("DEBUG method =", request.method)
    print("DEBUG validate_on_submit =", form.validate_on_submit())
    print("DEBUG form errors =", form.errors)

    if form.validate_on_submit():
        username = form.username.data.strip()
        password = form.password.data

        print("DEBUG username =", username)

        user = User.query.filter_by(username=username).first()
        print("DEBUG user found =", user)

        if user is not None:
            print("DEBUG password check =", user.check_password(password))
            print("DEBUG is_active =", user.is_active)
            print("DEBUG role =", user.role)

        if user and user.check_password(password) and user.is_active:
            login_user(user)
            print("DEBUG login success")

            flash("登入成功", "success")

            if user.role == "user":
                return redirect(url_for("user.dashboard"))
            elif user.role == "ehs":
                return redirect(url_for("ehs.dashboard"))
            elif user.role == "tc":
                return redirect(url_for("tc.dashboard"))
            elif current_user.role == "admin":
                return redirect(url_for("admin.master_data_home"))

        flash("帳號或密碼錯誤，或帳號未啟用", "danger")

    return render_template("login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("您已登出", "info")
    return redirect(url_for("auth.login"))