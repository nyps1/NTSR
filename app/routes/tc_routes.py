from datetime import date

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
)

from flask_login import login_required, current_user
from sqlalchemy import or_, and_, func

from app.extensions import db
from app.forms import CP3ReviewForm
from app.models import Request
from app.utils.decorators import role_required

tc_bp = Blueprint("tc", __name__)


# =========================
# Constants
# =========================
EMPTY_RESULT = " -- "

ALLOWED_CP_RESULTS = {
    " -- ",
    "Requires action",
    "Passed",
}


# =========================
# Common Search Helper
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


# =========================
# Common Query Conditions
# =========================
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
    """
    New DB empty CP result:
    - NULL
    - ""
    - " -- "
    """
    return or_(
        column.is_(None),
        column == "",
        column == EMPTY_RESULT,
    )


def is_not_empty_result(column):
    return ~is_empty_result(column)


def is_not_cancelled_request():
    """
    任一 CP step 只要 Cancel，就不算 active case。
    """
    return and_(
        or_(Request.cp_minus1_result.is_(None), Request.cp_minus1_result != "Cancel"),
        or_(Request.cp0_result.is_(None), Request.cp0_result != "Cancel"),
        or_(Request.cp1_result.is_(None), Request.cp1_result != "Cancel"),
        or_(Request.cp2_result.is_(None), Request.cp2_result != "Cancel"),
        or_(Request.cp3_result.is_(None), Request.cp3_result != "Cancel"),
    )


def cp3_has_any_result():
    return is_not_empty_result(Request.cp3_result)


def get_cp3_result_from_form():
    """
    不做 normalize，只接受 DB allowed values。
    """
    value = request.form.get("cp3_result", EMPTY_RESULT)

    if value in ALLOWED_CP_RESULTS:
        return value

    return EMPTY_RESULT


# =========================
# Dashboard
# =========================
@tc_bp.route("/dashboard")
@login_required
@role_required("tc")
def dashboard():
    cp3_count = (
        Request.query
        .filter(
            has_safety_risk(),
            is_not_cancelled_request(),
            Request.cp2_result == "Passed",
            is_empty_result(Request.cp3_result),
        )
        .count()
    )

    cp3_history_count = (
        Request.query
        .filter(
            has_safety_risk(),
            is_not_cancelled_request(),
            cp3_has_any_result(),
        )
        .count()
    )

    return render_template(
        "tc/dashboard.html",
        cp3_count=cp3_count,
        cp3_history_count=cp3_history_count,
    )


# =========================
# TC CP3 Pending List
# =========================
@tc_bp.route("/cp3/pending")
@login_required
@role_required("tc")
def cp3_list():
    """
    CP3 Pending 條件：
    1. With Safety Risk
    2. Not Cancelled
    3. CP2 Result = Passed
    4. CP3 Result is empty
    """
    query = (
        Request.query
        .filter(
            has_safety_risk(),
            is_not_cancelled_request(),
            Request.cp2_result == "Passed",
            is_empty_result(Request.cp3_result),
        )
    )

    query, q = apply_ntsr_search(query)

    rows = (
        query
        .order_by(Request.created_at.asc())
        .all()
    )

    return render_template(
        "tc/cp3_list.html",
        rows=rows,
        q=q
    )


# =========================
# CP3 Review / Detail
# =========================
@tc_bp.route("/cp3/<int:request_id>/review", methods=["GET", "POST"])
@login_required
@role_required("tc")
def review_cp3(request_id):
    row = Request.query.get_or_404(request_id)

    form = CP3ReviewForm(obj=row)

    if form.validate_on_submit():
        cp3_result = get_cp3_result_from_form()

        row.cp3_reviewer_id = current_user.id
        row.cp3_result = cp3_result

        # 新欄位：cp3_date
        if hasattr(form, "cp3_date"):
            row.cp3_date = form.cp3_date.data
        else:
            row.cp3_date = None

        # 新欄位：cp3_notes
        if hasattr(form, "cp3_notes"):
            row.cp3_notes = form.cp3_notes.data
        else:
            row.cp3_notes = request.form.get("cp3_notes")

        # 有 CP3 result 但沒有日期，自動補今天
        if row.cp3_result != EMPTY_RESULT and not row.cp3_date:
            row.cp3_date = date.today()

        # 如果 CP3 result 被清空，日期也一起清空
        if row.cp3_result == EMPTY_RESULT:
            row.cp3_date = None

        db.session.commit()

        flash("CP3 updated successfully.", "success")

        return redirect(url_for("tc.cp3_list"))

    return render_template(
        "tc/review_detail.html",
        r=row,
        form=form
    )


# =========================
# TC History
# =========================
@tc_bp.route("/history")
@login_required
@role_required("tc")
def history():
    """
    TC History 條件：
    1. With Safety Risk
    2. Not Cancelled
    3. CP3 result has value
    """
    query = (
        Request.query
        .filter(
            has_safety_risk(),
            is_not_cancelled_request(),
            cp3_has_any_result(),
        )
    )

    query, q = apply_ntsr_search(query)

    rows = (
        query
        .order_by(Request.created_at.desc())
        .all()
    )

    return render_template(
        "tc/history.html",
        rows=rows,
        q=q
    )


# =========================
# Optional: TC CP3 Completed History
# =========================
@tc_bp.route("/cp3/history")
@login_required
@role_required("tc")
def cp3_history():
    query = (
        Request.query
        .filter(
            has_safety_risk(),
            is_not_cancelled_request(),
            cp3_has_any_result(),
        )
    )

    query, q = apply_ntsr_search(query)

    rows = (
        query
        .order_by(Request.created_at.desc())
        .all()
    )

    return render_template(
        "tc/history.html",
        rows=rows,
        q=q
    )
