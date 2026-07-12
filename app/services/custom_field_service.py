import time
from app.core.transaction import transactional
from app.repositories.custom_field_repository import CustomFieldRepository
from app.core.exceptions import ValidationError, EntityNotFoundError

class CustomFieldService:
    def __init__(self, repository: CustomFieldRepository = None):
        self._repo = repository or CustomFieldRepository()

    def get_all(self):
        return self._repo.find_all()

    def get_all_active(self):
        return self._repo.find_all_active()

    @transactional
    def add_field(self, display_name: str, field_type: str, select_options: str, is_required: int):
        display_name = display_name.strip()
        if not display_name:
            raise ValidationError("Display Name cannot be empty")
            
        field_key = f"field_{int(time.time())}"
        
        return self._repo.create(
            field_key=field_key,
            display_name=display_name,
            field_type=field_type,
            select_options=select_options,
            is_required=is_required
        )

    @transactional
    def edit_field(self, field_id: int, display_name: str, field_type: str, select_options: str, is_required: int):
        field = self._repo.find_by_id(field_id)
        if not field:
            raise EntityNotFoundError("Field not found.")
            
        display_name = display_name.strip()
        if not display_name:
            raise ValidationError("Display Name cannot be empty")
            
        field.display_name = display_name
        field.field_type = field_type
        field.select_options = select_options
        field.is_required = is_required
        return field

    @transactional
    def toggle_field(self, field_id: int):
        field = self._repo.find_by_id(field_id)
        if not field:
            raise EntityNotFoundError("Field not found.")
            
        field.is_active = 0 if field.is_active else 1
        return field

    @transactional
    def delete_field(self, field_id: int):
        field = self._repo.find_by_id(field_id)
        if not field:
            raise EntityNotFoundError("Field not found.")
            
        return self._repo.delete(field_id)
