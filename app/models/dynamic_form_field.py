from app.extensions import db
from datetime import datetime

class DynamicFormField(db.Model):
    __tablename__ = "dynamic_form_fields"

    id = db.Column(db.Integer, primary_key=True)
    field_key = db.Column(db.String(50), unique=True, nullable=False)
    label = db.Column(db.String(100), nullable=False)
    section = db.Column(db.String(100), nullable=False, default="Basic Information")
    field_type = db.Column(db.String(50), nullable=False, default="text")
    options = db.Column(db.Text, nullable=True) # JSON array string for select options
    is_required = db.Column(db.Integer, default=0)
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        import json
        options_list = []
        if self.options:
            try:
                options_list = json.loads(self.options)
            except:
                options_list = []

        return {
            "id": self.id,
            "field_key": self.field_key,
            "label": self.label,
            "section": self.section,
            "field_type": self.field_type,
            "options": options_list,
            "is_required": bool(self.is_required),
            "display_order": self.display_order,
            "is_active": bool(self.is_active)
        }
