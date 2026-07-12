class EntityNotFoundError(Exception):
    """資料不存在錯誤"""
    pass

class ValidationError(Exception):
    """資料驗證錯誤"""
    pass

class PermissionDeniedError(Exception):
    """權限不足錯誤"""
    pass
