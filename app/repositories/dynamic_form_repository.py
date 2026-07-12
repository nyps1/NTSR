from app.models.dynamic_form_field import DynamicFormField
from app.extensions import db

class DynamicFormRepository:
    """
    Repository for DynamicFormField
    """
    def get_all(self):
        return DynamicFormField.query.order_by(DynamicFormField.display_order.asc(), DynamicFormField.id.asc()).all()

    def get_active(self):
        return DynamicFormField.query.filter_by(is_active=1).order_by(DynamicFormField.display_order.asc(), DynamicFormField.id.asc()).all()

    def get_by_id(self, field_id):
        return DynamicFormField.query.get(field_id)

    def get_by_field_key(self, field_key):
        return DynamicFormField.query.filter_by(field_key=field_key).first()

    def save(self, field: DynamicFormField):
        db.session.add(field)
        # Flush or commit usually handled in service/transaction
    
    def delete(self, field: DynamicFormField):
        db.session.delete(field)
