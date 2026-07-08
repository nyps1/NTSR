from flask import (
    Blueprint,
    request,
    render_template,
    abort,
    current_app,
    redirect,
    url_for,
    flash,
)

from app.extensions import db
from app.models import User

internal_admin_bp = Blueprint("internal_admin", __name__)


@internal_admin_bp.route("/_internal/create-user", methods=["GET", "POST"])
def create_user_internal():
    # =====================
    # 1. 驗證 secret key
    # =====================
    key = request.args.get("key")
    admin_key = current_app.config.get("ADMIN_CREATE_USER_KEY")

    if not admin_key or key != admin_key:
        abort(403)

    # =====================
    # 2. 處理表單送出
    # =====================
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "").strip()
        full_name = request.form.get("full_name", "").strip()

        # 基本驗證
        if not username or not password or role not in ("user", "ehs", "tc"):
            flash("Invalid input", "danger")
            return render_template(
                "internal/create_user.html",
                key=key,
            )

        # 檢查是否已存在
        if User.query.filter_by(username=username).first():
            flash("Username already exists", "danger")
            return render_template(
                "internal/create_user.html",
                key=key,
            )

        # =====================
        # 3. 建立使用者（關鍵）
        # =====================
        u = User(
            username=username,
            full_name=full_name or username,
            role=role,
            is_active=True,
        )
        u.set_password(password)

        db.session.add(u)
        db.session.commit()

        flash(f"User '{username}' created successfully", "success")

        # ✅ redirect 時明確保留 key
        return redirect(url_for("internal_admin.create_user_internal", key=key))

    # =====================
    # 4. GET 顯示表單
    # =====================
    return render_template(
        "internal/create_user.html",
        key=key,
    )