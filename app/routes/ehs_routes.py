from collections import defaultdict
from datetime import date, datetime
from io import BytesIO

from app.services.dynamic_form_service import DynamicFormService
from flask import (
    Blueprint,
    redirect,
    render_template,
    request,
    url_for,
    flash,
    send_file,
)

from flask_login import current_user, login_required
from sqlalchemy import func, or_

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from app.extensions import db
from app.forms.review_form import EHSReviewForm
from app.models import Request, User
from app.utils.decorators import role_required
from app.utils.import_excel import import_excel_file


ehs_bp = Blueprint("ehs", __name__)


# =========================
# Constants
# =========================
EMPTY_RESULT = " -- "

ALLOWED_CP_RESULTS = {
    " -- ",
    "Requires action",
    "Passed",
    "Cancel",
}


# =========================
# Helper functions
# =========================
from app.utils.helpers import (
    apply_ntsr_search,
    apply_ehs_list_search,
    has_safety_risk,
    is_empty_field as is_empty_result,
    is_not_empty_field as is_not_empty_result,
)



def is_not_cancelled_until_cp2():
    """
    CP-1 / CP0 / CP1 / CP2 任一 Cancel，就不進 active list。
    CP3 例外：CP3 Cancel 仍然留在 CP3。
    """
    return (
        (Request.cp_minus1_result != "Cancel") |
        (Request.cp_minus1_result.is_(None))
    ) & (
        (Request.cp0_result != "Cancel") |
        (Request.cp0_result.is_(None))
    ) & (
        (Request.cp1_result != "Cancel") |
        (Request.cp1_result.is_(None))
    ) & (
        (Request.cp2_result != "Cancel") |
        (Request.cp2_result.is_(None))
    )



def safe_date(value):
    if not value:
        return ""

    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")

    return str(value)


def get_form_value(form, field_name, default=None):
    if hasattr(form, field_name):
        return getattr(form, field_name).data

    return request.form.get(field_name, default)


def get_cp_result_from_form(field_name):
    value = request.form.get(field_name, EMPTY_RESULT)

    if value in ALLOWED_CP_RESULTS:
        return value

    return EMPTY_RESULT


def get_text_from_form(field_name):
    value = request.form.get(field_name)

    if value is None:
        return None

    value = value.strip()

    return value if value else None


def get_date_from_form(field_name):
    value = request.form.get(field_name)

    if not value:
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except Exception:
        return None


def update_cp_fields(r, step):
    """
    更新 CP reviewer / result / date / notes。

    Reviewer 現在是文字欄位：
    cp_minus1_reviewer
    cp0_reviewer
    cp1_reviewer
    cp2_reviewer
    cp3_reviewer
    """
    result_field = f"{step}_result"
    date_field = f"{step}_date"
    notes_field = f"{step}_notes"
    reviewer_field = f"{step}_reviewer"

    result_value = get_cp_result_from_form(result_field)
    date_value = get_date_from_form(date_field)
    notes_value = get_text_from_form(notes_field)
    reviewer_value = get_text_from_form(reviewer_field)

    setattr(r, result_field, result_value)
    setattr(r, notes_field, notes_value)

    if hasattr(r, reviewer_field):
        setattr(r, reviewer_field, reviewer_value)

    if date_value:
        setattr(r, date_field, date_value)
    else:
        setattr(r, date_field, None)

    # 有填 result 但沒填日期，自動補今天
    if result_value != EMPTY_RESULT and not getattr(r, date_field):
        setattr(r, date_field, date.today())

    # result 清空時，日期也清空
    if result_value == EMPTY_RESULT:
        setattr(r, date_field, None)

def make_funnel_row(r, stage, review_issue):
    return {
        "id": r.id,
        "ntsr_no": r.ntsr_no or f"ID {r.id}",
        "stage": stage,
        "review_issue": review_issue,

        "part_no": r.part_no or "—",
        "function_description": r.function_description or "—",
        "part_description": r.part_description or "—",
        "pr_issuer_dept": r.pr_issuer_dept or "—",
        "coordinator": r.coordinator or "—",

        "cp_minus1_result": r.cp_minus1_result or "—",
        "cp0_result": r.cp0_result or "—",
        "cp1_result": r.cp1_result or "—",
        "cp2_result": r.cp2_result or "—",
        "cp3_result": r.cp3_result or "—",
    }



# =========================
# Dashboard
# =========================
@ehs_bp.route("/dashboard")
@login_required
@role_required("ehs")
def dashboard():
    from app.services.dashboard_service import DashboardService
    service = DashboardService()
    
    filter_params = {
        "start_month": request.args.get("start_month"),
        "end_month": request.args.get("end_month"),
        "pgp_type": request.args.get("pgp_type") or "",
        "product_project": request.args.get("product_project") or "",
        "module": request.args.get("module") or "",
        "coordinator": request.args.get("coordinator") or "",
        "pr_issuer_dept": request.args.get("pr_issuer_dept") or "",
        "planned_pr_start": request.args.get("planned_pr_start") or "",
        "planned_pr_end": request.args.get("planned_pr_end") or "",
        "planned_entry_start": request.args.get("planned_entry_start") or "",
        "planned_entry_end": request.args.get("planned_entry_end") or "",
    }

    def month_to_yymm(value):
        if not value: return None
        try: return f"{int(value[0:4]) % 100:02d}{int(value[5:7]):02d}"
        except: return None
        
    filter_params["start_yymm"] = month_to_yymm(filter_params["start_month"])
    filter_params["end_yymm"] = month_to_yymm(filter_params["end_month"])

    data = service.get_dashboard_data(filter_params)

    return render_template(
        "ehs/dashboard.html",
        start_date=filter_params["start_month"],
        end_date=filter_params["end_month"],
        filter_pgp_type=filter_params["pgp_type"],
        filter_product_project=filter_params["product_project"],
        filter_module=filter_params["module"],
        filter_coordinator=filter_params["coordinator"],
        filter_pr_issuer_dept=filter_params["pr_issuer_dept"],
        filter_planned_pr_start=filter_params["planned_pr_start"],
        filter_planned_pr_end=filter_params["planned_pr_end"],
        filter_planned_entry_start=filter_params["planned_entry_start"],
        filter_planned_entry_end=filter_params["planned_entry_end"],
        pgp_type_options=data["filter_options"]["pgp_type"],
        product_project_options=data["filter_options"]["product_project"],
        module_options=data["filter_options"]["module"],
        coordinator_options=data["filter_options"]["coordinator"],
        pr_issuer_dept_options=data["filter_options"]["pr_issuer_dept"],
        
        total=data["total"],
        pgp=data["pgp"],
        npgp=data["npgp"],
        risk_count=data["risk_count"],
        risk_labels=data["risk_labels"],
        risk_values=data["risk_values"],
        cp1_pass=data["cp1_pass"], cp1_total=data["cp1_total"], cp1_rate=data["cp1_rate"],
        cp2_pass=data["cp2_pass"], cp2_total=data["cp2_total"], cp2_rate=data["cp2_rate"],
        cp3_pass=data["cp3_pass"], cp3_total=data["cp3_total"], cp3_rate=data["cp3_rate"],
        cp_labels=data["cp_labels"],
        cp_rates=data["cp_rates"],
        risk_per_request_rows=data["risk_per_request_rows"],
        funnel_labels=data["funnel_labels"],
        funnel_values=data["funnel_values"],
        funnel_summary_data=data["funnel_summary_data"],
        
        cp_monthly_labels=data["monthly_summary"]["labels"],
        cp1_monthly_pass=data["monthly_summary"]["cp1_pass"],
        cp1_monthly_fail=data["monthly_summary"]["cp1_fail"],
        cp1_monthly_pending=data["monthly_summary"]["cp1_pending"],
        cp2_monthly_pass=data["monthly_summary"]["cp2_pass"],
        cp2_monthly_fail=data["monthly_summary"]["cp2_fail"],
        cp2_monthly_pending=data["monthly_summary"]["cp2_pending"],
        cp1_monthly_details=data["monthly_summary"]["cp1_details"],
        cp2_monthly_details=data["monthly_summary"]["cp2_details"],
    )


def get_current_step(r):
    if r.cp_minus1_result in (None, EMPTY_RESULT, ""):
        return "CP-1"

    if r.cp_minus1_result == "Requires action":
        return "CP-1 Requires action"

    if r.cp_minus1_result == "Cancel":
        return "Cancelled"

    if r.cp0_result in (None, EMPTY_RESULT, ""):
        return "CP0"

    if r.cp0_result == "Requires action":
        return "CP0 Requires action"

    if r.cp0_result == "Cancel":
        return "Cancelled"

    if r.cp1_result in (None, EMPTY_RESULT, ""):
        return "CP1"

    if r.cp1_result == "Requires action":
        return "CP1 Requires action"

    if r.cp1_result == "Cancel":
        return "Cancelled"

    if r.cp2_result in (None, EMPTY_RESULT, ""):
        return "CP2"

    if r.cp2_result == "Requires action":
        return "CP2 Requires action"

    if r.cp2_result == "Cancel":
        return "Cancelled"

    if r.cp3_result in (None, EMPTY_RESULT, ""):
        return "CP3"

    if r.cp3_result == "Passed":
        return "Completed"

    if r.cp3_result == "Requires action":
        return "CP3 Requires action"

    if r.cp3_result == "Cancel":
        return "Cancelled"

    return "Unknown"


def normalize_result_group(value):
    if not value or value == EMPTY_RESULT:
        return "Pending"

    if value == "Passed":
        return "Pass"

    if value == "Requires action":
        return "Fail"

    if value == "Cancel":
        return "Cancel"

    return "Pending"


def parse_month_bucket(value):
    if not value:
        return None

    raw = str(value).strip()

    if not raw:
        return None

    if raw.startswith("2099"):
        return None

    try:
        dt = datetime.strptime(raw[0:10], "%Y-%m-%d")
    except Exception:
        return None

    year = int(dt.year)
    month = int(dt.month)

    if year <= 2025:
        return "2025 Total"

    return f"{year}-{month}"


def bucket_sort_key(label):
    if label == "2025 Total":
        return (2025, 0)

    try:
        year_str, month_str = label.split("-")
        return (int(year_str), int(month_str))
    except Exception:
        return (9999, 99)


def build_cp_monthly_result_summary(rows):
    cp1_monthly = defaultdict(lambda: {
        "Pass": 0,
        "Fail": 0,
        "Pending": 0,
    })

    cp2_monthly = defaultdict(lambda: {
        "Pass": 0,
        "Fail": 0,
        "Pending": 0,
    })

    cp1_monthly_details = defaultdict(list)
    cp2_monthly_details = defaultdict(list)

    def display_status(group):
        if group == "Pass":
            return "Passed"
        if group == "Fail":
            return "Requires action"
        return "Awaiting Review"

    def make_monthly_detail_row(r, cp_type, group):
        if cp_type == "cp1":
            return {
                "id": r.id,
                "ntsr_no": r.ntsr_no or f"ID {r.id}",
                "part_no": r.part_no or "—",
                "part_description": r.part_description or "—",
                "function_description": r.function_description or "—",
                "pr_issuer_dept": r.pr_issuer_dept or "—",
                "coordinator": r.coordinator or "—",
                "planned_date": safe_date(r.planned_pr_date),
                "result": r.cp1_result or "Pending",
                "status": display_status(group),
                "step": "cp1",
            }

        return {
            "id": r.id,
            "ntsr_no": r.ntsr_no or f"ID {r.id}",
            "part_no": r.part_no or "—",
            "part_description": r.part_description or "—",
            "function_description": r.function_description or "—",
            "pr_issuer_dept": r.pr_issuer_dept or "—",
            "coordinator": r.coordinator or "—",
            "planned_date": safe_date(r.planned_entry_date),
            "result": r.cp2_result or "Pending",
            "status": display_status(group),
            "step": "cp2",
        }

    for r in rows:
        cp1_bucket = parse_month_bucket(r.planned_pr_date)

        if cp1_bucket:
            cp1_group = normalize_result_group(r.cp1_result)

            if cp1_group != "Cancel":
                cp1_monthly[cp1_bucket][cp1_group] += 1
                cp1_monthly_details[cp1_bucket].append(
                    make_monthly_detail_row(r, "cp1", cp1_group)
                )

        cp2_bucket = parse_month_bucket(r.planned_entry_date)

        if cp2_bucket:
            cp2_group = normalize_result_group(r.cp2_result)

            if cp2_group != "Cancel":
                cp2_monthly[cp2_bucket][cp2_group] += 1
                cp2_monthly_details[cp2_bucket].append(
                    make_monthly_detail_row(r, "cp2", cp2_group)
                )

    all_labels = sorted(
        set(list(cp1_monthly.keys()) + list(cp2_monthly.keys())),
        key=bucket_sort_key
    )

    return {
        "labels": all_labels,

        "cp1_pass": [cp1_monthly[label]["Pass"] for label in all_labels],
        "cp1_fail": [cp1_monthly[label]["Fail"] for label in all_labels],
        "cp1_pending": [cp1_monthly[label]["Pending"] for label in all_labels],

        "cp2_pass": [cp2_monthly[label]["Pass"] for label in all_labels],
        "cp2_fail": [cp2_monthly[label]["Fail"] for label in all_labels],
        "cp2_pending": [cp2_monthly[label]["Pending"] for label in all_labels],

        "cp1_details": dict(cp1_monthly_details),
        "cp2_details": dict(cp2_monthly_details),
    }




def is_action_required_or_empty(column):
    return or_(
        column.is_(None),
        column == "",
        column == EMPTY_RESULT,
        column == "Requires action",
    )


def is_cancel(column):
    return column == "Cancel"


def is_not_cancelled_request():
    """
    任一 CP step 只要 Cancel，就不算 active list。
    Cancel 後只會在 History 顯示。
    """
    return (
        (Request.cp_minus1_result != "Cancel") |
        (Request.cp_minus1_result.is_(None))
    ) & (
        (Request.cp0_result != "Cancel") |
        (Request.cp0_result.is_(None))
    ) & (
        (Request.cp1_result != "Cancel") |
        (Request.cp1_result.is_(None))
    ) & (
        (Request.cp2_result != "Cancel") |
        (Request.cp2_result.is_(None))
    ) & (
        (Request.cp3_result != "Cancel") |
        (Request.cp3_result.is_(None))
    )


# =========================
# CP Lists
# =========================
@ehs_bp.route("/cp-minus1/pending")
@login_required
@role_required("ehs")
def cp_minus1_list():
    """
    CP-1:
    - User request 後進 CP-1
    - Empty / Requires action 留在 CP-1
    - Passed 往後走
    - Cancel 只在 History
    """
    query = Request.query.filter(
        or_(
            is_empty_result(Request.cp_minus1_result),
            Request.cp_minus1_result == "Requires action",
        ),
        or_(
            Request.cp_minus1_result.is_(None),
            Request.cp_minus1_result != "Cancel",
        ),
    )

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp_minus1_reviewer]
    )
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "ehs/cp_minus1_list.html",
        rows=rows,
        q=q
    )


@ehs_bp.route("/cp0/pending")
@login_required
@role_required("ehs")
def cp0_list():
    """
    CP0:
    - CP-1 Passed
    - Safety Risk = Y
    - CP1 result 還是 empty
    - CP0 empty / Requires action / Passed 都留在 CP0
    - CP0 Cancel 只在 History
    """
    query = Request.query.filter(
        has_safety_risk(),
        is_not_cancelled_until_cp2(),
        Request.cp_minus1_result == "Passed",
        is_empty_result(Request.cp1_result),
        or_(
            is_empty_result(Request.cp0_result),
            Request.cp0_result == "Requires action",
            Request.cp0_result == "Passed",
        ),
    )

    if current_user.username != 'ehs':
        query = query.filter(Request.cp0_reviewer == current_user.username)

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp1_reviewer]
    )
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "ehs/cp0_list.html",
        rows=rows,
        q=q
    )

@ehs_bp.route("/cp1/pending")
@login_required
@role_required("ehs")
def cp1_list():
    """
    CP1:
    - CP1 result 已經有結果
    - CP2 result 還是 empty
    - CP1 Requires action / Passed 都留在 CP1
    - CP1 Cancel 只在 History
    """
    query = Request.query.filter(
        has_safety_risk(),
        is_not_cancelled_until_cp2(),
        Request.cp_minus1_result == "Passed",
        is_not_empty_result(Request.cp1_result),
        is_empty_result(Request.cp2_result),
        or_(
            Request.cp1_result == "Requires action",
            Request.cp1_result == "Passed",
        ),
    )

    if current_user.username != 'ehs':
        query = query.filter(Request.cp1_reviewer == current_user.username)

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp2_reviewer]
    )
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "ehs/cp1_list.html",
        rows=rows,
        q=q
    )


@ehs_bp.route("/cp2/pending")
@login_required
@role_required("ehs")
def cp2_list():
    """
    CP2:
    - CP2 result 已經有結果
    - CP3 result 還是 empty
    - CP2 Requires action / Passed 都留在 CP2
    - CP2 Cancel 只在 History
    """
    query = Request.query.filter(
        has_safety_risk(),
        is_not_cancelled_until_cp2(),
        Request.cp_minus1_result == "Passed",
        is_not_empty_result(Request.cp2_result),
        is_empty_result(Request.cp3_result),
        or_(
            Request.cp2_result == "Requires action",
            Request.cp2_result == "Passed",
        ),
    )

    if current_user.username != 'ehs':
        query = query.filter(Request.cp2_reviewer == current_user.username)

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp3_reviewer]
    )
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "ehs/cp2_list.html",
        rows=rows,
        q=q
    )


@ehs_bp.route("/cp3/pending")
@login_required
@role_required("ehs")
def cp3_list():
    """
    CP3:
    - CP3 result 已經有結果
    - CP3 Passed / Requires action / Cancel 都留在 CP3
    """
    query = Request.query.filter(
        has_safety_risk(),

        # 前面關卡如果 Cancel，就不應該進 CP3
        or_(
            Request.cp_minus1_result.is_(None),
            Request.cp_minus1_result != "Cancel",
        ),
        or_(
            Request.cp0_result.is_(None),
            Request.cp0_result != "Cancel",
        ),
        or_(
            Request.cp1_result.is_(None),
            Request.cp1_result != "Cancel",
        ),
        or_(
            Request.cp2_result.is_(None),
            Request.cp2_result != "Cancel",
        ),

        # CP3 有結果後進 CP3，且不管結果是什麼都留在 CP3
        is_not_empty_result(Request.cp3_result),
        Request.cp3_result.in_([
            "Requires action",
            "Passed",
            "Cancel",
        ]),
    )

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp3_reviewer]
    )
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "ehs/cp3_list.html",
        rows=rows,
        q=q
    )


# =========================
# Unified Review Detail
# =========================
@ehs_bp.route("/review/<int:request_id>", methods=["GET", "POST"])
@login_required
@role_required("ehs")
def review_detail(request_id):
    r = Request.query.get_or_404(request_id)

    step = request.args.get("step", "cp_minus1")

    # Authorization Check
    # Super user 'ehs' bypasses checks
    if current_user.username != 'ehs':
        if step in ["cp_minus1", "cp0"]:
            if current_user.username != 'vivan':
                flash("You do not have permission to review this stage. Only Vivan can review CP-1/CP0.", "danger")
                return redirect(url_for("ehs.dashboard"))
        elif step == "cp1":
            if current_user.username != r.cp1_reviewer:
                flash("You are not the designated reviewer for CP1.", "danger")
                return redirect(url_for("ehs.dashboard"))
        elif step == "cp2":
            if current_user.username != r.cp2_reviewer:
                flash("You are not the designated reviewer for CP2.", "danger")
                return redirect(url_for("ehs.dashboard"))

    form = EHSReviewForm(obj=r)

    if request.method == "POST":
        if form.validate_on_submit():
            # =========================
            # Basic Information
            # =========================
            r.pgp_type = form.pgp_type.data

            if r.pgp_type == "N-PGP":
                r.product_project = "N-PGP"
                r.module = "N-PGP"
            else:
                r.product_project = form.product_project.data
                r.module = form.module.data

            r.part_no = form.part_no.data
            r.part_description = form.part_description.data
            r.coordinator = form.coordinator.data
            r.pr_issuer = form.pr_issuer.data
            r.pr_issuer_dept = form.pr_issuer_dept.data
            r.ntsr_register_date = form.ntsr_register_date.data

            # =========================
            # Risk Type
            # =========================
            r.electrical = form.electrical.data
            r.ionizing_radiation = form.ionizing_radiation.data
            r.laser = form.laser.data
            r.lifting = form.lifting.data
            r.chemical_gas = form.chemical_gas.data
            r.thermal = form.thermal.data
            r.ergonomics = form.ergonomics.data
            r.mechanical = form.mechanical.data
            r.work_high_tool = form.work_high_tool.data

            r.calculate_safety_risk()

            # =========================
            # Safety Information
            # =========================
            r.safety_certified = form.safety_certified.data
            r.sra = form.sra.data
            r.safety_certification = form.safety_certification.data
            r.function_description = form.function_description.data

            # =========================
            # Status / Owner
            # =========================
            r.r_status = form.r_status.data
            r.work_center = form.work_center.data

            if hasattr(form, "area_owner"):
                r.area_owner = form.area_owner.data

            if hasattr(form, "tool_user"):
                r.tool_user = form.tool_user.data

            # =========================
            # Planned Date
            # =========================
            r.pr_status = form.pr_status.data
            r.planned_pr_date = form.planned_pr_date.data
            r.planned_entry_date = form.planned_entry_date.data

            # =========================
            # Save Dynamic Custom Fields
            # =========================
            service = DynamicFormService()
            active_dyn_fields = service.get_active_fields()
            dynamic_data = dict(r.dynamic_data) if r.dynamic_data else {}

            for cf in active_dyn_fields:
                if cf["field_type"] == "checkbox":
                    val = request.form.getlist(f"dynamic_{cf['field_key']}")
                else:
                    val = request.form.get(f"dynamic_{cf['field_key']}", "")
                dynamic_data[cf["field_key"]] = val

            r.dynamic_data = dynamic_data
            from sqlalchemy.orm.attributes import flag_modified
            flag_modified(r, "dynamic_data")

            # =========================
            # Save all CP fields
            # =========================
            for cp_step in ["cp_minus1", "cp0", "cp1", "cp2", "cp3"]:
                update_cp_fields(r, cp_step)

            # =========================
            # Flow automation rules
            # =========================
            r.calculate_safety_risk()

            if (
                r.cp_minus1_result == "Passed"
                and r.safety_risk == "N"
            ):
                r.cp0_result = "Passed"

                if not r.cp0_date:
                    r.cp0_date = date.today()

                if hasattr(r, "cp0_reviewer") and not r.cp0_reviewer:
                    r.cp0_reviewer = r.cp_minus1_reviewer or "Auto"

                if not r.cp0_notes:
                    r.cp0_notes = "Auto passed because Safety Risk is N."

            db.session.commit()

            flash("Review detail updated successfully.", "success")

            return redirect(
                url_for(
                    "ehs.review_detail",
                    request_id=r.id,
                    step=step
                )
            )

        flash("Please check the form errors.", "danger")

    service = DynamicFormService()
    dynamic_fields = service.get_active_fields()
    return render_template(
        "ehs/review_detail.html",
        r=r,
        dynamic_fields=dynamic_fields,
        form=form,
        step=step,
        can_edit=True,
    )

@ehs_bp.route("/cp3/review/<int:request_id>")
@login_required
@role_required("ehs")
def cp3_review(request_id):
    return redirect(
        url_for(
            "ehs.review_detail",
            request_id=request_id,
            step="cp3"
        )
    )


# =========================
# History
# =========================
@ehs_bp.route("/history")
@login_required
@role_required("ehs")
def history():
    query = Request.query

    query, q = apply_ntsr_search(query)

    rows = (
        query
        .order_by(Request.created_at.desc())
        .all()
    )

    return render_template(
        "ehs/history.html",
        rows=rows,
        q=q
    )


# =========================
# Download Excel
# =========================
@ehs_bp.route("/history/export")
@login_required
@role_required("ehs")
def history_export():
    rows = Request.query.order_by(Request.id.asc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "EHS History"

    headers = [
        "ID",
        "NTSR No",
        "Applicant",
        "Applicant ID",

        "PGP Type",
        "Product / Project",
        "Module",
        "Part No",
        "Part Description",
        "Coordinator",
        "PR Issuer",
        "PR Issuer Dept",
        "NTSR Register Date",

        "Electrical",
        "Ionizing Radiation",
        "Laser",
        "Lifting",
        "Chemical Gas",
        "Thermal",
        "Ergonomics",
        "Mechanical",
        "Work High Tool",
        "Safety Risk",

        "Safety Certified",
        "SRA",
        "Safety Certification",
        "Function Description",

        "R Status",
        "Work Center",
        "Area Owner",
        "Tool User",

        "PR Status",
        "Planned PR Date",
        "Planned Entry Date",

        "CP-1 Reviewer",
        "CP-1 Result",
        "CP-1 Date",
        "CP-1 Notes",

        "CP1 Reviewer",
        "CP1 Result",
        "CP1 Date",
        "CP1 Notes",

        "CP2 Reviewer",
        "CP2 Result",
        "CP2 Date",
        "CP2 Notes",

        "CP3 Reviewer",
        "CP3 Result",
        "CP3 Date",
        "CP3 Notes",

        "Addition0",
        "Addition1",
        "Addition2",
        "Addition3",
        "Addition4",
        "Addition5",
        "Addition6",
        "Addition7",
        "Addition8",
        "Addition9",
        "Addition10",

        "Created At",
    ]

    ws.append(headers)

    header_fill = PatternFill(
        start_color="D9EAF7",
        end_color="D9EAF7",
        fill_type="solid"
    )

    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r in rows:
        applicant_name = ""

        if getattr(r, "applicant", None):
            applicant_name = r.applicant.full_name or ""

        custom = getattr(r, "custom_fields", None)

        ws.append([
            r.id,
            r.ntsr_no or "",
            applicant_name,
            r.applicant_id or "",

            r.pgp_type or "",
            r.product_project or "",
            r.module or "",
            r.part_no or "",
            r.part_description or "",
            r.coordinator or "",
            r.pr_issuer or "",
            r.pr_issuer_dept or "",
            safe_date(r.ntsr_register_date),

            r.electrical or "",
            r.ionizing_radiation or "",
            r.laser or "",
            r.lifting or "",
            r.chemical_gas or "",
            r.thermal or "",
            r.ergonomics or "",
            r.mechanical or "",
            r.work_high_tool or "",
            r.safety_risk or "",

            r.safety_certified or "",
            r.sra or "",
            r.safety_certification or "",
            r.function_description or "",

            r.r_status or "",
            r.work_center or "",
            r.area_owner or "",
            r.tool_user or "",

            r.pr_status or "",
            safe_date(r.planned_pr_date),
            safe_date(r.planned_entry_date),

            r.cp_minus1_reviewer or "",
            r.cp_minus1_result or "",
            safe_date(r.cp_minus1_date),
            r.cp_minus1_notes or "",

            r.cp1_reviewer or "",
            r.cp1_result or "",
            safe_date(r.cp1_date),
            r.cp1_notes or "",

            r.cp2_reviewer or "",
            r.cp2_result or "",
            safe_date(r.cp2_date),
            r.cp2_notes or "",

            r.cp3_reviewer or "",
            r.cp3_result or "",
            safe_date(r.cp3_date),
            r.cp3_notes or "",

            custom.addition0 if custom else "",
            custom.addition1 if custom else "",
            custom.addition2 if custom else "",
            custom.addition3 if custom else "",
            custom.addition4 if custom else "",
            custom.addition5 if custom else "",
            custom.addition6 if custom else "",
            custom.addition7 if custom else "",
            custom.addition8 if custom else "",
            custom.addition9 if custom else "",
            custom.addition10 if custom else "",

            safe_date(r.created_at),
        ])

    for column_cells in ws.columns:
        max_length = 0
        column_letter = column_cells[0].column_letter

        for cell in column_cells:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))

        ws.column_dimensions[column_letter].width = min(max_length + 3, 50)

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="ehs_history_all.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@ehs_bp.route("/history/import", methods=["POST"])
@login_required
@role_required("ehs")
def import_excel():

    file = request.files.get("excel_file")

    if not file:
        flash("Please select an Excel file.", "danger")
        return redirect(url_for("ehs.history"))

    if not file.filename.lower().endswith(".xlsx"):
        flash("Only .xlsx files are allowed.", "danger")
        return redirect(url_for("ehs.history"))

    try:
        result = import_excel_file(
            excel_file=file,
            sheet_name="EHS History",
            update_existing=True,
            overwrite_all=True
        )

        flash(
            (
                f"Import completed. "
                f"Success={result['success']} "
                f"Updated={result['updated']} "
                f"Skipped={result['skipped']} "
                f"Failed={result['failed']}"
            ),
            "success"
        )

    except Exception as e:
        flash(f"Import failed: {str(e)}", "danger")

    return redirect(url_for("ehs.history"))

# =========================
# Upload Buffer
# =========================
from app.models.upload_buffer import UploadBuffer
from app.utils.import_excel import build_column_map, get_by_key, clean, apply_row_to_request, sync_ntsr_sequence
from sqlalchemy.exc import IntegrityError
import json

@ehs_bp.route("/upload_buffer")
@login_required
@role_required("ehs")
def upload_buffer_list():
    buffers = UploadBuffer.query.order_by(UploadBuffer.created_at.desc()).all()
    return render_template("ehs/upload_buffer.html", buffers=buffers)

@ehs_bp.route("/upload_buffer/<int:buffer_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("ehs")
def upload_buffer_edit(buffer_id):
    buf = UploadBuffer.query.get_or_404(buffer_id)
    raw_dict = json.loads(buf.raw_data)
    
    if request.method == "POST":
        # Update raw_dict with form data
        for key in raw_dict.keys():
            if key in request.form:
                raw_dict[key] = request.form.get(key)
                
        # Try to save to request
        try:
            col_map = build_column_map(raw_dict.keys())
                            
            ntsr_no = clean(get_by_key(raw_dict, col_map, "ntsr_no"))
            if not ntsr_no:
                raise ValueError("NTSR No. is blank")
                
            req = Request.query.filter_by(ntsr_no=ntsr_no).first()
            default_user = User.query.filter_by(username="user").first() or User.query.first()

            if not req:
                req = Request()
                
            apply_row_to_request(req, raw_dict, col_map, default_user)
            
            if not req.id:
                db.session.add(req)
                
            db.session.commit()
            sync_ntsr_sequence()
            
            # If success, delete buffer
            db.session.delete(buf)
            db.session.commit()
            flash(f"NTSR {ntsr_no} imported successfully!", "success")
            return redirect(url_for('ehs.upload_buffer_list'))
            
        except Exception as e:
            db.session.rollback()
            buf.raw_data = json.dumps(raw_dict, default=str)
            buf.error_message = str(e)
            db.session.commit()
            flash(f"Import failed: {str(e)}", "danger")
            
    return render_template("ehs/upload_buffer_edit.html", buf=buf, raw_dict=raw_dict)

@ehs_bp.route("/upload_buffer/<int:buffer_id>/delete", methods=["POST"])
@login_required
@role_required("ehs")
def upload_buffer_delete(buffer_id):
    buf = UploadBuffer.query.get_or_404(buffer_id)
    db.session.delete(buf)
    db.session.commit()
    flash("Buffer record deleted.", "info")
    return redirect(url_for('ehs.upload_buffer_list'))
