from app.extensions import db
from app.models.custom_field_definition import CustomFieldDefinition
from sqlalchemy.exc import IntegrityError

class CustomFieldRepository:
    def find_all(self):
        return CustomFieldDefinition.query.order_by(CustomFieldDefinition.created_at.desc()).all()

    def find_all_active(self):
        return CustomFieldDefinition.query.filter_by(is_active=1).order_by(CustomFieldDefinition.id).all()

    def find_by_id(self, field_id: int) -> CustomFieldDefinition:
        return CustomFieldDefinition.query.get(field_id)

    def find_by_key(self, field_key: str) -> CustomFieldDefinition:
        return CustomFieldDefinition.query.filter_by(field_key=field_key).first()

    def create(self, field_key: str, display_name: str, field_type: str, select_options: str, is_required: int) -> CustomFieldDefinition:
        field = CustomFieldDefinition(
            field_key=field_key,
            display_name=display_name,
            field_type=field_type,
            select_options=select_options,
            is_required=is_required,
            is_active=1
        )
        db.session.add(field)
        return field

    def delete(self, field_id: int):
        field = self.find_by_id(field_id)
        if field:
            db.session.delete(field)
        return field
