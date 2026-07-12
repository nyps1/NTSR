from functools import wraps
from app.extensions import db

def transactional(f):
    """
    自動 commit/rollback 的 decorator。
    用於 Service 層方法，包裹資料庫操作。
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        try:
            result = f(*args, **kwargs)
            db.session.commit()
            return result
        except Exception:
            db.session.rollback()
            raise
    return wrapper
