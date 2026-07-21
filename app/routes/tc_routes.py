from datetime import date

from app.services.dynamic_form_service import DynamicFormService
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
)

from flask_login import login_required, current_user
from sqlalchemy import or_, and_, not_

from app.extensions import db
from app.forms import CP3ReviewForm, IntakeReviewForm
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

ALLOWED_INTAKE_RESULTS = {
    " -- ",
    "Y",
    "N",
}

from app.core.filters import (
    has_safety_risk,
    is_not_cancelled_request,
    is_empty_result,
    is_not_empty_result,
)
from app.utils.helpers import (
    cp3_has_any_result,
    apply_ntsr_search,
)

def get_cp3_result_from_form():
    """
    CP3 result validation.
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
    intake_pending_count = (
        Request.query
        .filter(
            not_(has_safety_risk()),
            is_not_cancelled_request(),
            Request.cp_minus1_result == "Passed",
            Request.intake_result.in_([" -- ", None])
        )
        .count()
    )

    cp3_count = (
        Request.query
        .filter(
            is_not_cancelled_request(),
            is_empty_result(Request.cp3_result),
            or_(
                and_(has_safety_risk(), Request.cp2_result == "Passed"),
                and_(not_(has_safety_risk()), Request.intake_result == "Y")
            )
        )
        .count()
    )

    tc_history_count = (
        Request.query
        .filter(
            is_not_cancelled_request(),
            or_(
                # Normal flow: safety_risk = Y, CP3 has result
                and_(has_safety_risk(), cp3_has_any_result()),
                # Fast-track rejected: safety_risk = N, intake = N
                and_(not_(has_safety_risk()), Request.intake_result == "N"),
                # Fast-track accepted + CP3 done: safety_risk = N, intake = Y, CP3 has result
                and_(not_(has_safety_risk()), Request.intake_result == "Y", cp3_has_any_result()),
            )
        )
        .count()
    )

    # Fetch top 10 managed cases for TC
    tc_cases_query = (
        Request.query
        .filter(
            is_not_cancelled_request(),
            or_(
                # safety = Y, cp-1,1,2有資料, cp3=passed
                and_(
                    has_safety_risk(),
                    is_not_empty_result(Request.cp_minus1_result),
                    is_not_empty_result(Request.cp1_result),
                    is_not_empty_result(Request.cp2_result),
                    Request.cp3_result == "Passed"
                ),
                # safety = N, cp-1=passed, intake = accept
                and_(
                    not_(has_safety_risk()),
                    Request.cp_minus1_result == "Passed",
                    Request.intake_result == "Y"
                )
            )
        )
        .order_by(Request.created_at.desc())
        .limit(10)
    )
    recent_cases = tc_cases_query.all()

    return render_template(
        "tc/dashboard.html",
        intake_pending_count=intake_pending_count,
        cp3_count=cp3_count,
        tc_history_count=tc_history_count,
        recent_cases=recent_cases,
    )


# =========================
# Case Intake Pending List
# =========================
@tc_bp.route("/intake/pending")
@login_required
@role_required("tc")
def intake_pending_list():
    query = Request.query.filter(
        not_(has_safety_risk()),
        is_not_cancelled_request(),
        Request.cp_minus1_result == "Passed",
        Request.intake_result.in_([" -- ", None])
    )

    query, q = apply_ntsr_search(query)
    rows = query.order_by(Request.created_at.asc()).all()

    return render_template(
        "tc/intake_pending_list.html",
        rows=rows,
        q=q
    )


# =========================
# Intake Review (GET + POST)
# =========================
@tc_bp.route("/intake/<int:request_id>/review", methods=["GET", "POST"])
@login_required
@role_required("tc")
def review_intake(request_id):
    row = Request.query.get_or_404(request_id)

    form = IntakeReviewForm(obj=row)

    if form.validate_on_submit():
        intake_result = form.intake_result.data
        if intake_result not in ALLOWED_INTAKE_RESULTS:
            intake_result = EMPTY_RESULT

        row.intake_result = intake_result
        row.intake_reviewer_id = current_user.id

        if hasattr(form, "intake_date"):
            row.intake_date = form.intake_date.data
        else:
            row.intake_date = None

        if hasattr(form, "intake_notes"):
            row.intake_notes = form.intake_notes.data
        else:
            row.intake_notes = request.form.get("intake_notes")

        # Auto-fill date if result is set but date is empty
        if row.intake_result != EMPTY_RESULT and not row.intake_date:
            row.intake_date = date.today()

        # Clear date if result is reset
        if row.intake_result == EMPTY_RESULT:
            row.intake_date = None

        db.session.commit()

        flash("Intake updated successfully.", "success")

        return redirect(url_for("tc.intake_pending_list"))

    service = DynamicFormService()
    dynamic_fields = service.get_active_fields()
    return render_template(
        "tc/review_detail.html",
        r=row,
        form=form,
        dynamic_fields=dynamic_fields,
        is_intake_mode=True
    )


# =========================
# TC CP3 Pending List
# =========================
@tc_bp.route("/cp3/pending")
@login_required
@role_required("tc")
def cp3_list():
    """
    CP3 Pending conditions:
    1. Normal flow: safety_risk = Y, CP2 Passed, CP3 empty
    2. Fast-track: safety_risk = N, intake_result = Y, CP3 empty
    """
    query = Request.query.filter(
        is_not_cancelled_request(),
        is_empty_result(Request.cp3_result),
        or_(
            and_(has_safety_risk(), Request.cp2_result == "Passed"),
            and_(not_(has_safety_risk()), Request.intake_result == "Y")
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

        if hasattr(form, "cp3_date"):
            row.cp3_date = form.cp3_date.data
        else:
            row.cp3_date = None

        if hasattr(form, "cp3_notes"):
            row.cp3_notes = form.cp3_notes.data
        else:
            row.cp3_notes = request.form.get("cp3_notes")

        # Auto-fill date
        if row.cp3_result != EMPTY_RESULT and not row.cp3_date:
            row.cp3_date = date.today()

        # Clear date if result reset
        if row.cp3_result == EMPTY_RESULT:
            row.cp3_date = None

        db.session.commit()

        flash("CP3 updated successfully.", "success")

        return redirect(url_for("tc.cp3_list"))

    service = DynamicFormService()
    dynamic_fields = service.get_active_fields()
    return render_template(
        "tc/review_detail.html",
        r=row,
        form=form,
        dynamic_fields=dynamic_fields,
        is_intake_mode=False
    )


# =========================
# TC History
# =========================
@tc_bp.route("/history")
@login_required
@role_required("tc")
def history():
    """
    TC History conditions:
    1. Normal: safety_risk = Y, CP3 has result
    2. Fast-track rejected: safety_risk = N, intake_result = N
    3. Fast-track completed: safety_risk = N, intake_result = Y, CP3 has result
    """
    query = (
        Request.query
        .filter(
            is_not_cancelled_request(),
            or_(
                and_(has_safety_risk(), cp3_has_any_result()),
                and_(not_(has_safety_risk()), Request.intake_result == "N"),
                and_(not_(has_safety_risk()), Request.intake_result == "Y", cp3_has_any_result()),
            )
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
