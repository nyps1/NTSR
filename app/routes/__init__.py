from .auth import auth_bp
from .user_routes import user_bp
from .ehs_routes import ehs_bp
from .tc_routes import tc_bp
from .admin_routes import admin_bp

__all__ = ["auth_bp", "user_bp", "ehs_bp", "tc_bp", "admin_bp"]
