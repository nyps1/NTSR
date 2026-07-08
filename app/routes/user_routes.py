from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required

from app.extensions import db
from app.forms import RequestForm
from app.models import Request, PgpType, ProductProject, ModuleOption
from app.utils.decorators import role_required
from sqlalchemy import or_
user_bp = Blueprint("user", __name__)


# =========================
# Helper: Load master data
# =========================
def get_active_master_data():
    pgp_types = (
        PgpType.query
        .filter_by(is_active=True)
        .order_by(PgpType.name.asc())
        .all()
    )

    products = (
        ProductProject.query
        .filter_by(is_active=True)
        .order_by(ProductProject.name.asc())
        .all()
    )

    modules = (
        ModuleOption.query
        .filter_by(is_active=True)
        .order_by(ModuleOption.name.asc())
        .all()
    )

    return pgp_types, products, modules


# =========================
# Dashboard
# =========================
@user_bp.route("/dashboard")
@login_required
@role_required("user")
def dashboard():
    return render_template("user/dashboard.html")


# =========================
# Create Request
# =========================
@user_bp.route("/requests/create", methods=["GET", "POST"])
@login_required
@role_required("user")
def create_request():
    form = RequestForm()

    pgp_types, products, modules = get_active_master_data()

    # 一定要在 validate_on_submit() 前面設定 choices
    form.set_master_choices(
        pgp_types=pgp_types,
        products=products,
        modules=modules,
    )

    if form.validate_on_submit():
        pgp_type = form.pgp_type.data

        # =========================
        # PGP / N-PGP rule
        # =========================
        if pgp_type == "N-PGP":
            product_project = "N-PGP"
            module = "N-PGP"
        else:
            product_project = form.product_project.data
            module = form.module.data

            if product_project == "N-PGP" or module == "N-PGP":
                flash(
                    "When PGP Type is PGP, Product / Project and Module cannot be N-PGP.",
                    "danger"
                )

                return render_template(
                    "user/create_request.html",
                    form=form,
                    pgp_types=pgp_types,
                    products=products,
                    modules=modules,
                )

        # =========================
        # Create request
        # =========================
        new_request = Request(
            applicant_id=current_user.id,

            # =====================
            # Basic Information
            # =====================
            pgp_type=pgp_type,
            product_project=product_project,
            module=module,

            part_no=form.part_no.data,
            part_description=form.part_description.data,
            coordinator=form.coordinator.data,
            pr_issuer=form.pr_issuer.data,
            pr_issuer_dept=form.pr_issuer_dept.data,
            ntsr_register_date=form.ntsr_register_date.data,

            # =====================
            # Risk Type
            # =====================
            electrical=form.electrical.data,
            ionizing_radiation=form.ionizing_radiation.data,
            laser=form.laser.data,
            lifting=form.lifting.data,
            chemical_gas=form.chemical_gas.data,
            thermal=form.thermal.data,
            ergonomics=form.ergonomics.data,
            mechanical=form.mechanical.data,
            work_high_tool=form.work_high_tool.data,

            # =====================
            # Safety Information
            # =====================
            safety_certified=form.safety_certified.data,
            safety_certification=form.safety_certification.data,
            function_description=form.function_description.data,

            r_status=form.r_status.data,
            work_center=form.work_center.data,
            area_owner=form.area_owner.data,
            tool_user=form.tool_user.data,

            # =====================
            # Planned Date
            # =====================
            pr_status=form.pr_status.data,
            planned_pr_date=form.planned_pr_date.data,
            planned_entry_date=form.planned_entry_date.data,

            # =====================
            # CP default values
            # =====================
            cp_minus1_result=" -- ",
            cp0_result=" -- ",
            cp1_result=" -- ",
            cp2_result=" -- ",
            cp3_result=" -- ",
        )

        # Python 端先算一次，DB trigger 也會再保護一次
        new_request.calculate_safety_risk()

        db.session.add(new_request)
        db.session.commit()

        flash("Request created successfully.", "success")
        return redirect(url_for("user.my_requests"))

    return render_template(
        "user/create_request.html",
        form=form,
        pgp_types=pgp_types,
        products=products,
        modules=modules,
    )


# =========================
# My Requests
# =========================
@user_bp.route("/my-requests")
@login_required
@role_required("user")
def my_requests():
    q = (request.args.get("q") or "").strip()

    query = Request.query.filter_by(
        applicant_id=current_user.id
    )

    if q:
        keyword = f"%{q}%"

        query = query.filter(
            or_(
                Request.ntsr_no.ilike(keyword),
                Request.module.ilike(keyword),
                Request.product_project.ilike(keyword),
                Request.part_no.ilike(keyword),
                Request.part_description.ilike(keyword),
                Request.coordinator.ilike(keyword),
                Request.pr_issuer.ilike(keyword),
                Request.pr_issuer_dept.ilike(keyword),
            )
        )

    rows = (
        query
        .order_by(Request.created_at.desc())
        .all()
    )

    return render_template(
        "user/my_requests.html",
        rows=rows,
        q=q
    )

# =========================
# Detail
# =========================
@user_bp.route("/requests/<int:request_id>")
@login_required
@role_required("user")
def request_detail(request_id):
    row = Request.query.get_or_404(request_id)

    # 避免 user 看別人的 request
    if row.applicant_id != current_user.id:
        flash("You are not allowed to view this request.", "danger")
        return redirect(url_for("user.my_requests"))

    return render_template(
        "user/request_detail.html",
        r=row
    )
