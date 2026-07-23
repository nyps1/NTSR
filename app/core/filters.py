from flask import request
from sqlalchemy import func, or_
from app.models.request import Request
from app.core.constants import EMPTY_RESULT

def apply_ntsr_search(query):
    """
    支援用 NTSR No. 後面的號碼搜尋。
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
    query = query.filter(clean_ntsr_no.ilike(f"%{keyword_clean}%"))
    return query, keyword

def apply_ehs_list_search(query, reviewer_columns=None):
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
    ]

    for reviewer_column in reviewer_columns:
        search_conditions.append(
            func.coalesce(reviewer_column, "").ilike(f"%{keyword}%")
        )

    query = query.filter(or_(*search_conditions))
    return query, keyword

def has_safety_risk():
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
        column == "--",
        column == EMPTY_RESULT,
    )

def is_not_empty_result(column):
    return ~is_empty_result(column)

def is_not_cancelled_until_cp2():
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

def is_cancel(column):
    return column == "Cancel"

def is_not_cancelled_request():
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

def is_cp_minus1_passed():
    return Request.cp_minus1_result == "Passed"
