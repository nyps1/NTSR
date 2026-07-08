from collections import defaultdict
from datetime import date, datetime
from io import BytesIO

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
from app.models import Request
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
def apply_ntsr_search(query):
    """
    支援用 NTSR No. 後面的號碼搜尋。

    可搜尋：
    - 2604001
    - 4001
    - NTSR2604001
    - NTSR 2604001
    """
    keyword = (request.args.get("q") or "").strip()

    if not keyword:
        return query, ""

    keyword_clean = (
        keyword
        .upper()
        .replace("NTSR", "")
        .replace(" ", "")
        .strip()
    )

    clean_ntsr_no = func.replace(Request.ntsr_no, " ", "")

    query = query.filter(
        clean_ntsr_no.ilike(f"%{keyword_clean}%")
    )

    return query, keyword

def apply_ehs_list_search(query, reviewer_columns=None):
    """
    EHS CP list common search.

    支援搜尋：
    - NTSR No.
    - PGP Type
    - Product / Project
    - Module
    - Part No.
    - Part Description
    - Coordinator
    - PR Issuer
    - PR Issuer Dept
    - Area Owner
    - Tool User
    - 對應 CP Reviewer
    """

    keyword = (request.args.get("q") or "").strip()

    if not keyword:
        return query, ""

    keyword_clean = (
        keyword
        .upper()
        .replace("NTSR", "")
        .replace(" ", "")
        .strip()
    )

    clean_ntsr_no = func.replace(Request.ntsr_no, " ", "")

    if reviewer_columns is None:
        reviewer_columns = []

    search_conditions = [
        clean_ntsr_no.ilike(f"%{keyword_clean}%"),

        func.coalesce(Request.pgp_type, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.product_project, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.module, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.part_no, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.part_description, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.coordinator, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.pr_issuer, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.pr_issuer_dept, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.area_owner, "").ilike(f"%{keyword}%"),
        func.coalesce(Request.tool_user, "").ilike(f"%{keyword}%"),
    ]

    for reviewer_column in reviewer_columns:
        search_conditions.append(
            func.coalesce(reviewer_column, "").ilike(f"%{keyword}%")
        )

    query = query.filter(
        or_(*search_conditions)
    )

    return query, keyword

def has_safety_risk():
    """
    Any one of 9 safety risk fields is Y.
    """
    return or_(
        func.upper(func.trim(Request.electrical)) == "Y",
        func.upper(func.trim(Request.ionizing_radiation)) == "Y",
        func.upper(func.trim(Request.laser)) == "Y",
        func.upper(func.trim(Request.lifting)) == "Y",
        func.upper(func.trim(Request.chemical_gas)) == "Y",
        func.upper(func.trim(Request.thermal)) == "Y",
        func.upper(func.trim(Request.ergonomics)) == "Y",
        func.upper(func.trim(Request.mechanical)) == "Y",
        func.upper(func.trim(Request.work_high_tool)) == "Y",
    )


def is_empty_result(column):
    return or_(
        column.is_(None),
        column == "",
        column == EMPTY_RESULT,
    )


def is_not_empty_result(column):
    return ~is_empty_result(column)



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

    base_query = Request.query

    base_query = Request.query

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
    base_query = base_query.filter(is_not_cancelled_request())

    risk_query = base_query.filter(has_safety_risk())

    # =========================
    # Filter Options
    # =========================
    option_query = Request.query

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
            result_column != EMPTY_RESULT,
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
    cp_minus1_requests = (
        base_query
        .filter(is_empty_result(Request.cp_minus1_result))
        .order_by(Request.created_at.desc())
        .all()
    )

    cp0_requests = (
        risk_query
        .filter(
            Request.cp_minus1_result == "Passed",
            is_empty_result(Request.cp0_result),
        )
        .order_by(Request.created_at.desc())
        .all()
    )

    cp1_requests = (
        risk_query
        .filter(
            Request.cp0_result == "Passed",
            is_empty_result(Request.cp1_result),
        )
        .order_by(Request.created_at.desc())
        .all()
    )

    cp2_requests = (
        risk_query
        .filter(
            Request.cp1_result == "Passed",
            is_empty_result(Request.cp2_result),
        )
        .order_by(Request.created_at.desc())
        .all()
    )

    cp3_requests = (
        risk_query
        .filter(
            Request.cp2_result == "Passed",
            is_empty_result(Request.cp3_result),
        )
        .order_by(Request.created_at.desc())
        .all()
    )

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
        "ehs/dashboard.html",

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

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp0_reviewer]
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

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp1_reviewer]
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

    query, q = apply_ehs_list_search(
        query,
        reviewer_columns=[Request.cp2_reviewer]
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

    return render_template(
        "ehs/review_detail.html",
        r=r,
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
    rows = Request.query.order_by(Request.id.desc()).all()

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
            update_existing=True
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
