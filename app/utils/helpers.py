from datetime import datetime

from attrs import field



from app.models import Request
from sqlalchemy import and_, or_, func


def is_cancelled_request():
    """
    任一 CP result 是 Cancel，就視為 cancelled request。
    """
    return or_(
        Request.cp1_result == "Cancel",
        Request.cp2_result == "Cancel",
        Request.cp3_result == "Cancel",
    )



def is_not_cancelled_request():
    """
    非 cancelled request。
    NULL / 空字串 都視為非 cancel。
    """
    return and_(
        or_(
            Request.cp1_result.is_(None),
            func.trim(Request.cp1_result) == "",
            func.lower(func.trim(Request.cp1_result)) != "cancel",
        ),
        or_(
            Request.cp2_result.is_(None),
            func.trim(Request.cp2_result) == "",
            func.lower(func.trim(Request.cp2_result)) != "cancel",
        ),
        or_(
            Request.cp3_result.is_(None),
            func.trim(Request.cp3_result) == "",
            func.lower(func.trim(Request.cp3_result)) != "cancel",
        ),
    )

def is_empty_field(field):
    """
    欄位沒有值
    """
    
    return or_(
        field.is_(None),
        func.trim(field) == ""
    )



def is_not_empty_field(field):
    """
    欄位有值
    """
    
    return and_(
        field.isnot(None),
        func.trim(field) != "")
    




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