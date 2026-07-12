from app.extensions import db

class CustomFieldDefinition(db.Model):
    __tablename__ = "custom_field_definitions"
    
    id = db.Column(db.Integer, primary_key=True)
    field_key = db.Column(db.String(50), unique=True, nullable=False) # 系統內部鍵值，例如 "vendor_name"
    display_name = db.Column(db.String(100), nullable=False)           # 欄位展示名稱，例如 "廠商名稱"
    field_type = db.Column(db.String(20), nullable=False, default="text") # "text" 或 "select"
    select_options = db.Column(db.Text, nullable=True)                 # 逗號分隔的下拉選單選項，例如 "Intel,TSMC,ASML"
    is_required = db.Column(db.Boolean, default=False, nullable=False)  # 是否必填
    is_active = db.Column(db.Boolean, default=True, nullable=False)    # 是否啟用
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)

    def __repr__(self):
        return f"<CustomFieldDefinition {self.field_key} ({self.display_name})>"
