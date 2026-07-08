from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*roles):
    """
    使用方式：
    @role_required("user")
    @role_required("ehs")
    @role_required("ehs", "tc")
    """
    def decorator(func):
        @wraps(func)
        @login_required
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)

            if current_user.role not in roles:
                abort(403)

            return func(*args, **kwargs)
        return wrapper
    return decorator