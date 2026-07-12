from app.core.transaction import transactional
from app.repositories.master_data_repository import MasterDataRepository
from app.core.exceptions import ValidationError, EntityNotFoundError

class MasterDataService:
    def __init__(self, repository: MasterDataRepository = None):
        self._repo = repository or MasterDataRepository()

    def get_all(self, data_type: str):
        return self._repo.find_all(data_type)

    def get_all_active(self, data_type: str):
        return self._repo.find_all_active(data_type)

    @transactional
    def add_item(self, data_type: str, name: str):
        name = name.strip()
        if not name:
            raise ValidationError("Name cannot be empty")
            
        existing = self._repo.find_by_name(data_type, name)
        if existing:
            raise ValidationError(f"Item '{name}' already exists.")
            
        return self._repo.create(data_type, name)

    @transactional
    def toggle_item(self, data_type: str, item_id: int):
        item = self._repo.find_by_id(data_type, item_id)
        if not item:
            raise EntityNotFoundError("Item not found.")
            
        item.is_active = 0 if item.is_active else 1
        return item

    @transactional
    def rename_item(self, data_type: str, item_id: int, new_name: str):
        new_name = new_name.strip()
        if not new_name:
            raise ValidationError("Name cannot be empty")
            
        item = self._repo.find_by_id(data_type, item_id)
        if not item:
            raise EntityNotFoundError("Item not found.")

        existing = self._repo.find_by_name(data_type, new_name)
        if existing and existing.id != item_id:
            raise ValidationError(f"Item '{new_name}' already exists.")
            
        item.name = new_name
        return item
