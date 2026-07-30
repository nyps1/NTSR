from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from datetime import datetime
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.forms import RequestForm
from app.models import Request, PgpType, ProductProject, ModuleOption
from app.utils.decorators import role_required
from sqlalchemy import or_, func
from app.utils.helpers import (
    is_not_cancelled_request,
    has_safety_risk,
    build_cp_monthly_result_summary,
    get_current_step,
    is_empty_field,
    make_funnel_row
)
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
    start_month = request.args.get("start_month")
    end_month = request.args.get("end_month")

    filter_pgp_type = request.args.get("pgp_type") or ""
    filter_product_project = request.args.get("product_project") or ""
    filter_module = request.args.get("module") or ""
    filter_coordinator = request.args.get("coordinator") or ""
    filter_pr_issuer_dept = request.args.get("pr_issuer_dept") or ""
    filter_planned_pr_start = request.args.get("planned_pr_start") or ""
    filter_planned_pr_end = request.args.get("planned_pr_end") or ""
    filter_planned_entry_start = request.args.get("planned_entry_start") or ""
    filter_planned_entry_end = request.args.get("planned_entry_end") or ""

    # 數據範圍限定為當前登入之 user 的 Requests
    base_query = Request.query.filter(Request.applicant_id == current_user.id)

    def parse_filter_date(value):
        if not value:
            return None
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except Exception:
            return None

    def month_to_yymm(value):
        if not value:
            return None
        try:
            year = int(value[0:4])
            month = int(value[5:7])
            return f"{year % 100:02d}{month:02d}"
        except Exception:
            return None

    start_yymm = month_to_yymm(start_month)
    end_yymm = month_to_yymm(end_month)

    clean_ntsr_no = func.replace(Request.ntsr_no, " ", "")
    ntsr_yymm = func.substr(clean_ntsr_no, 5, 4)

    if start_yymm:
        base_query = base_query.filter(ntsr_yymm >= start_yymm)

    if end_yymm:
        base_query = base_query.filter(ntsr_yymm <= end_yymm)

    if filter_pgp_type:
        base_query = base_query.filter(Request.pgp_type == filter_pgp_type)

    if filter_product_project:
        base_query = base_query.filter(Request.product_project == filter_product_project)

    if filter_module:
        base_query = base_query.filter(Request.module == filter_module)

    if filter_coordinator:
        base_query = base_query.filter(Request.coordinator == filter_coordinator)

    if filter_pr_issuer_dept:
        base_query = base_query.filter(Request.pr_issuer_dept == filter_pr_issuer_dept)

    planned_pr_start_date = parse_filter_date(filter_planned_pr_start)
    planned_pr_end_date = parse_filter_date(filter_planned_pr_end)

    planned_entry_start_date = parse_filter_date(filter_planned_entry_start)
    planned_entry_end_date = parse_filter_date(filter_planned_entry_end)

    if planned_pr_start_date:
        base_query = base_query.filter(Request.planned_pr_date >= planned_pr_start_date)

    if planned_pr_end_date:
        base_query = base_query.filter(Request.planned_pr_date <= planned_pr_end_date)

    if planned_entry_start_date:
        base_query = base_query.filter(Request.planned_entry_date >= planned_entry_start_date)

    if planned_entry_end_date:
        base_query = base_query.filter(Request.planned_entry_date <= planned_entry_end_date)
    
    raw_query = base_query
    base_query = base_query.filter(is_not_cancelled_request())

    risk_query = base_query.filter(has_safety_risk())

    # =========================
    # Filter Options
    # =========================
    option_query = Request.query.filter(Request.applicant_id == current_user.id)

    pgp_type_options = [
        row[0] for row in
        option_query.with_entities(Request.pgp_type)
        .filter(Request.pgp_type.isnot(None), Request.pgp_type != "")
        .distinct()
        .order_by(Request.pgp_type.asc())
        .all()
    ]

    product_project_options = [
        row[0] for row in
        option_query.with_entities(Request.product_project)
        .filter(Request.product_project.isnot(None), Request.product_project != "")
        .distinct()
        .order_by(Request.product_project.asc())
        .all()
    ]

    module_options = [
        row[0] for row in
        option_query.with_entities(Request.module)
        .filter(Request.module.isnot(None), Request.module != "")
        .distinct()
        .order_by(Request.module.asc())
        .all()
    ]

    coordinator_options = [
        row[0] for row in
        option_query.with_entities(Request.coordinator)
        .filter(Request.coordinator.isnot(None), Request.coordinator != "")
        .distinct()
        .order_by(Request.coordinator.asc())
        .all()
    ]

    pr_issuer_dept_options = [
        row[0] for row in
        option_query.with_entities(Request.pr_issuer_dept)
        .filter(Request.pr_issuer_dept.isnot(None), Request.pr_issuer_dept != "")
        .distinct()
        .order_by(Request.pr_issuer_dept.asc())
        .all()
    ]

    # =========================
    # Basic KPI
    # =========================
    total = base_query.count()
    pgp = base_query.filter(Request.pgp_type == "PGP").count()
    npgp = base_query.filter(Request.pgp_type == "N-PGP").count()
    risk_count = risk_query.count()

    # =========================
    # Risk Type Distribution
    # =========================
    risk_labels = [
        "Electrical",
        "Ionizing Radiation",
        "Laser",
        "Lifting",
        "Chemical / Gas",
        "Thermal",
        "Ergonomics",
        "Mechanical",
        "Work @ High Tool",
    ]

    risk_values = [
        base_query.filter(func.upper(func.trim(Request.electrical)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.ionizing_radiation)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.laser)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.lifting)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.chemical_gas)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.thermal)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.ergonomics)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.mechanical)) == "Y").count(),
        base_query.filter(func.upper(func.trim(Request.work_high_tool)) == "Y").count(),
    ]

    risk_pairs = sorted(
        zip(risk_labels, risk_values),
        key=lambda x: x[1],
        reverse=True
    )

    risk_labels = [x[0] for x in risk_pairs]
    risk_values = [x[1] for x in risk_pairs]

    # =========================
    # CP Pass Rate
    # =========================
    def calc_pass_rate(query, result_column):
        total_count = query.filter(
            result_column.isnot(None),
            result_column != "",
            result_column != " -- ",
        ).count()

        pass_count = query.filter(
            result_column == "Passed"
        ).count()

        rate = round(pass_count / total_count * 100, 1) if total_count else 0

        return pass_count, total_count, rate

    cp1_pass, cp1_total, cp1_rate = calc_pass_rate(risk_query, Request.cp1_result)
    cp2_pass, cp2_total, cp2_rate = calc_pass_rate(risk_query, Request.cp2_result)
    cp3_pass, cp3_total, cp3_rate = calc_pass_rate(risk_query, Request.cp3_result)

    cp_labels = ["CP1", "CP2", "CP3"]
    cp_rates = [cp1_rate, cp2_rate, cp3_rate]

    # =========================
    # Risk Per Request Table
    # =========================
    request_rows = (
        base_query
        .order_by(Request.created_at.desc())
        .all()
    )

    risk_per_request_rows = []

    for r in request_rows:
        risk_number = sum([
            1 if str(r.electrical).strip().upper() == "Y" else 0,
            1 if str(r.ionizing_radiation).strip().upper() == "Y" else 0,
            1 if str(r.laser).strip().upper() == "Y" else 0,
            1 if str(r.lifting).strip().upper() == "Y" else 0,
            1 if str(r.chemical_gas).strip().upper() == "Y" else 0,
            1 if str(r.thermal).strip().upper() == "Y" else 0,
            1 if str(r.ergonomics).strip().upper() == "Y" else 0,
            1 if str(r.mechanical).strip().upper() == "Y" else 0,
            1 if str(r.work_high_tool).strip().upper() == "Y" else 0,
        ])

        risk_per_request_rows.append({
            "id": r.id,
            "ntsr_no": r.ntsr_no or f"ID {r.id}",
            "product_project": r.product_project or "—",
            "module": r.module or "—",
            "risk_number": risk_number,
            "current_step": get_current_step(r),
        })

    # =========================
    # Funnel
    # =========================
    from app.repositories.request_repository import RequestRepository
    req_repo = RequestRepository()
    
    # Funnel (uses raw query because stage filters handle cancellation logic themselves)
    cp_minus1_requests = req_repo.get_cp_requests(raw_query, "cp_minus1")
    cp0_requests = req_repo.get_cp_requests(raw_query.filter(has_safety_risk()), "cp0")
    cp1_requests = req_repo.get_cp_requests(raw_query.filter(has_safety_risk()), "cp1")
    cp2_requests = req_repo.get_cp_requests(raw_query.filter(has_safety_risk()), "cp2")
    cp3_requests = req_repo.get_cp_requests(raw_query.filter(has_safety_risk()), "cp3")


    cp_minus1_rows = [
        make_funnel_row(r, "CP-1", "Waiting for CP-1 result")
        for r in cp_minus1_requests
    ]

    cp0_rows = [
        make_funnel_row(r, "CP0", "Waiting for CP0 result")
        for r in cp0_requests
    ]

    cp1_rows = [
        make_funnel_row(r, "CP1", "Waiting for CP1 result")
        for r in cp1_requests
    ]

    cp2_rows = [
        make_funnel_row(r, "CP2", "Waiting for CP2 result")
        for r in cp2_requests
    ]

    cp3_rows = [
        make_funnel_row(r, "CP3", "Waiting for CP3 result")
        for r in cp3_requests
    ]

    funnel_labels = ["CP0", "CP1", "CP2", "CP3"]

    funnel_values = [
        len(cp0_rows),
        len(cp1_rows),
        len(cp2_rows),
        len(cp3_rows),
    ]

    funnel_summary_data = {
        "CP0": cp0_rows,
        "CP1": cp1_rows,
        "CP2": cp2_rows,
        "CP3": cp3_rows,
    }

    # =========================
    # Monthly CP1 / CP2 Summary
    # =========================
    monthly_summary = build_cp_monthly_result_summary(risk_query.all())

    return render_template(
        "user/dashboard.html",

        start_date=start_month,
        end_date=end_month,

        total=total,
        pgp=pgp,
        npgp=npgp,
        risk_count=risk_count,

        risk_labels=risk_labels,
        risk_values=risk_values,

        cp1_pass=cp1_pass,
        cp1_total=cp1_total,
        cp1_rate=cp1_rate,

        cp2_pass=cp2_pass,
        cp2_total=cp2_total,
        cp2_rate=cp2_rate,

        cp3_pass=cp3_pass,
        cp3_total=cp3_total,
        cp3_rate=cp3_rate,

        cp_labels=cp_labels,
        cp_rates=cp_rates,

        risk_per_request_rows=risk_per_request_rows,

        funnel_labels=funnel_labels,
        funnel_values=funnel_values,
        funnel_summary_data=funnel_summary_data,

        cp_monthly_labels=monthly_summary["labels"],

        cp1_monthly_pass=monthly_summary["cp1_pass"],
        cp1_monthly_fail=monthly_summary["cp1_fail"],
        cp1_monthly_pending=monthly_summary["cp1_pending"],

        cp2_monthly_pass=monthly_summary["cp2_pass"],
        cp2_monthly_fail=monthly_summary["cp2_fail"],
        cp2_monthly_pending=monthly_summary["cp2_pending"],

        cp1_monthly_details=monthly_summary["cp1_details"],
        cp2_monthly_details=monthly_summary["cp2_details"],

        filter_pgp_type=filter_pgp_type,
        filter_product_project=filter_product_project,
        filter_module=filter_module,
        filter_coordinator=filter_coordinator,
        filter_pr_issuer_dept=filter_pr_issuer_dept,

        pgp_type_options=pgp_type_options,
        product_project_options=product_project_options,
        module_options=module_options,
        coordinator_options=coordinator_options,
        pr_issuer_dept_options=pr_issuer_dept_options,

        filter_planned_pr_start=filter_planned_pr_start,
        filter_planned_pr_end=filter_planned_pr_end,
        filter_planned_entry_start=filter_planned_entry_start,
        filter_planned_entry_end=filter_planned_entry_end,
    )


# =========================
# Create Request
# =========================
@user_bp.route("/requests/create", methods=["GET", "POST"])
@login_required
@role_required("user")
def create_request():
    form = RequestForm()

    pgp_types, products, modules = get_active_master_data()
    from app.services.dynamic_form_service import DynamicFormService
    service = DynamicFormService()
    dynamic_fields = service.get_active_fields()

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
                    dynamic_fields=dynamic_fields,
                )

        # =========================
        # =========================
        # Dynamic Custom Fields Data
        # =========================
        dynamic_data = {}
        for cf in dynamic_fields:
            if cf["field_type"] == "checkbox":
                # Get all checked values for checkboxes
                val = request.form.getlist(f"dynamic_{cf['field_key']}")
            else:
                val = request.form.get(f"dynamic_{cf['field_key']}", "")
            dynamic_data[cf["field_key"]] = val

        # =========================
        # Create request with Retry Loop
        # =========================
        for attempt in range(3):
            try:
                new_request = Request(
                    applicant_id=current_user.id,
                    dynamic_data=dynamic_data,

                    # =====================
                    # Basic Information
                    # =====================
                    pgp_type=pgp_type or "",
                    product_project=product_project or "",
                    module=module or "",

                    part_no=form.part_no.data or "",
                    part_description=form.part_description.data or "",
                    coordinator=form.coordinator.data or "",
                    pr_issuer=form.pr_issuer.data or "",
                    pr_issuer_dept=form.pr_issuer_dept.data or "",
                    ntsr_register_date=datetime.today().date(),

                    # =====================
                    # Risk Type
                    # =====================
                    electrical=form.electrical.data or "N",
                    ionizing_radiation=form.ionizing_radiation.data or "N",
                    laser=form.laser.data or "N",
                    lifting=form.lifting.data or "N",
                    chemical_gas=form.chemical_gas.data or "N",
                    thermal=form.thermal.data or "N",
                    ergonomics=form.ergonomics.data or "N",
                    mechanical=form.mechanical.data or "N",
                    work_high_tool=form.work_high_tool.data or "N",

                    # =====================
                    # Safety Information
                    # =====================
                    safety_certified=form.safety_certified.data or "N",
                    sra=form.sra.data or "N",
                    safety_certification=form.safety_certification.data or "",
                    function_description=form.function_description.data or "",

                    r_status=form.r_status.data or "",
                    work_center=form.work_center.data or "",
                    area_owner=form.area_owner.data or "",
                    tool_user=form.tool_user.data or "",

                    # =====================
                    # Planned Date
                    # =====================
                    pr_status=form.pr_status.data or "未開PR",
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
                
            except IntegrityError:
                db.session.rollback()
                sync_ntsr_sequence()
                if attempt == 2:
                    flash("Failed to create request due to sequence conflict. Please try again.", "danger")
                    break

        # Fallthrough to render_template if all retries failed
    return render_template(
        "user/create_request.html",
        form=form,
        pgp_types=pgp_types,
        products=products,
        modules=modules,
        dynamic_fields=dynamic_fields,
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

    from app.services.dynamic_form_service import DynamicFormService
    service = DynamicFormService()
    dynamic_fields = service.get_active_fields()

    return render_template(
        "user/request_detail.html",
        r=row,
        dynamic_fields=dynamic_fields
    )
