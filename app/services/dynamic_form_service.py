import json
from app.core.transaction import transactional
from app.repositories.dynamic_form_repository import DynamicFormRepository
from app.models.dynamic_form_field import DynamicFormField

class DynamicFormService:
    def __init__(self):
        self.repo = DynamicFormRepository()

    def get_all_fields(self):
        fields = self.repo.get_all()
        return [f.to_dict() for f in fields]

    def get_active_fields(self):
        fields = self.repo.get_active()
        return [f.to_dict() for f in fields]

    @transactional
    def create_field(self, data: dict):
        label = data.get("label", "").strip()
        if not label:
            raise ValueError("Label is required")
            
        import re
        base_key = re.sub(r'[^a-z0-9]', '_', label.lower())
        base_key = re.sub(r'_+', '_', base_key).strip('_')
        if not base_key:
            base_key = "custom_field"
            
        field_key = base_key
        counter = 1
        while self.repo.get_by_field_key(field_key):
            field_key = f"{base_key}_{counter}"
            counter += 1

        options = data.get("options")
        if isinstance(options, list):
            options = json.dumps(options)
        elif options is None:
            options = ""

        field = DynamicFormField(
            field_key=field_key,
            label=label,
            section=data.get("section", "Basic Information"),
            field_type=data.get("field_type", "text"),
            options=options,
            is_required=1 if data.get("is_required") else 0,
            display_order=int(data.get("display_order", 0)),
            is_active=1 if data.get("is_active", True) else 0
        )
        self.repo.save(field)
        return field

    @transactional
    def update_field(self, field_id: int, data: dict):
        field = self.repo.get_by_id(field_id)
        if not field:
            raise ValueError("Field not found")

        if "label" in data:
            field.label = data["label"]
        if "section" in data:
            field.section = data["section"]
        if "field_type" in data:
            field.field_type = data["field_type"]
        if "options" in data:
            options = data["options"]
            if isinstance(options, list):
                options = json.dumps(options)
            field.options = options
        if "is_required" in data:
            field.is_required = 1 if data["is_required"] else 0
        if "display_order" in data:
            field.display_order = int(data["display_order"])
        if "is_active" in data:
            field.is_active = 1 if data["is_active"] else 0
            
        self.repo.save(field)
        return field

    @transactional
    def delete_field(self, field_id: int):
        field = self.repo.get_by_id(field_id)
        if not field:
            raise ValueError("Field not found")
        self.repo.delete(field)
