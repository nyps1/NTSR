from app.extensions import db
from app.models.master_data import PgpType, ProductProject, ModuleOption
from sqlalchemy.exc import IntegrityError

class MasterDataRepository:
    _models = {
        "pgp_type": PgpType,
        "product_project": ProductProject,
        "module": ModuleOption,
    }

    def _get_model(self, data_type: str):
        if data_type not in self._models:
            raise ValueError(f"Unknown data_type: {data_type}")
        return self._models[data_type]

    def find_all_active(self, data_type: str):
        model = self._get_model(data_type)
        return model.query.filter_by(is_active=1).order_by(model.name).all()

    def find_all(self, data_type: str):
        model = self._get_model(data_type)
        return model.query.order_by(model.created_at.desc()).all()

    def find_by_id(self, data_type: str, item_id: int):
        model = self._get_model(data_type)
        return model.query.get(item_id)

    def find_by_name(self, data_type: str, name: str):
        model = self._get_model(data_type)
        return model.query.filter(
            db.func.lower(model.name) == db.func.lower(name)
        ).first()

    def create(self, data_type: str, name: str):
        model = self._get_model(data_type)
        item = model(name=name)
        db.session.add(item)
        return item

    def delete(self, data_type: str, item_id: int):
        item = self.find_by_id(data_type, item_id)
        if item:
            db.session.delete(item)
        return item
