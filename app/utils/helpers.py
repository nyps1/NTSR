from datetime import datetime

from collections import defaultdict
from flask_login import current_user
from app.core.constants import EMPTY_RESULT


from app.models import Request
from sqlalchemy import and_, or_, func
from flask import request

from app.core.filters import (
    apply_ntsr_search,
    apply_ehs_list_search,
    has_safety_risk,
    is_not_cancelled_request,
    is_cancel
)

def is_cancelled_request():
    return ~is_not_cancelled_request()

def is_empty_field(field):
    """
    欄位沒有值或為空指標
    """
    return or_(
        field.is_(None),
        func.trim(field) == "",
        field == EMPTY_RESULT
    )

def is_not_empty_field(field):
    """
    欄位有值
    """
    return ~is_empty_field(field)




def cp3_has_no_result():
    """
    CP3 尚未有任何結果。
    """
    return is_empty_field(Request.cp3_result)



def cp3_has_any_result():
    """
    CP3 已有任何結果。
    """
    return is_not_empty_field(Request.cp3_result)



def parse_date(value):
    if not value:
        return None

    return datetime.strptime(
        value,
        "%Y-%m-%d"
    ).date()


def to_int_or_none(value):
    if value in (None, "", "None"):
        return None

    return int(value)

def make_funnel_row(r, stage, review_issue):
    can_review = False
    
    if hasattr(current_user, "username"):
        username = current_user.username
        if username == 'ehs':
            can_review = True
        elif stage == 'CP0' and username == getattr(r, 'cp0_reviewer', None):
            can_review = True
        elif stage == 'CP1' and username == getattr(r, 'cp1_reviewer', None):
            can_review = True
        elif stage == 'CP2' and username == getattr(r, 'cp2_reviewer', None):
            can_review = True
        elif stage == 'CP3' and username == getattr(r, 'cp3_reviewer', None):
            can_review = True

    return {
        "id": r.id,
        "ntsr_no": r.ntsr_no or f"ID {r.id}",
        "stage": stage,
        "review_issue": review_issue,
        "can_review": can_review,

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

def safe_date(value):
    if not value:
        return ""

    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")

    return str(value)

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