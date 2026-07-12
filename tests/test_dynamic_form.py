import unittest
from app import create_app
from app.extensions import db
from app.models.dynamic_form_field import DynamicFormField
from app.services.dynamic_form_service import DynamicFormService

class TestDynamicForm(unittest.TestCase):
    def setUp(self):
        class TestConfig:
            TESTING = True
            SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
            WTF_CSRF_ENABLED = False

        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.service = DynamicFormService()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_create_field(self):
        """測試新增動態欄位"""
        field_data = {
            "field_key": "test_reason",
            "label": "Reason",
            "field_type": "text",
            "options": [],
            "is_required": True,
            "display_order": 1,
            "is_active": True
        }
        field = self.service.create_field(field_data)
        
        self.assertIsNotNone(field.id)
        self.assertEqual(field.field_key, "test_reason")
        self.assertEqual(field.label, "Reason")
        self.assertTrue(field.is_required)

        # 確保 DB 確實寫入
        saved = DynamicFormField.query.get(field.id)
        self.assertIsNotNone(saved)

    def test_update_field(self):
        """測試更新動態欄位"""
        # 1. 建立
        field = self.service.create_field({
            "field_key": "test_reason",
            "label": "Reason",
            "field_type": "text",
            "options": [],
            "is_required": True,
            "display_order": 1,
            "is_active": True
        })

        # 2. 更新
        updated = self.service.update_field(field.id, {
            "label": "Updated Reason",
            "is_required": False
        })
        self.assertEqual(updated.label, "Updated Reason")
        self.assertFalse(updated.is_required)

    def test_get_active_fields(self):
        """測試取得啟用欄位 (用於表單渲染)"""
        self.service.create_field({
            "field_key": "f1",
            "label": "F1",
            "field_type": "text",
            "options": [],
            "is_required": True,
            "display_order": 2,
            "is_active": True
        })
        self.service.create_field({
            "field_key": "f2",
            "label": "F2",
            "field_type": "text",
            "options": [],
            "is_required": False,
            "display_order": 1,
            "is_active": True
        })
        self.service.create_field({
            "field_key": "f3",
            "label": "F3",
            "field_type": "text",
            "options": [],
            "is_required": True,
            "display_order": 3,
            "is_active": False # 停用
        })

        active_fields = self.service.get_active_fields()
        # 應只回傳 f1, f2，且根據 display_order 排序 (f2 優先)
        self.assertEqual(len(active_fields), 2)
        self.assertEqual(active_fields[0]["field_key"], "f2")
        self.assertEqual(active_fields[1]["field_key"], "f1")

    def test_delete_field(self):
        """測試刪除動態欄位"""
        field = self.service.create_field({
            "field_key": "to_delete",
            "label": "To Delete",
            "field_type": "text",
            "options": [],
            "is_required": True,
            "display_order": 1,
            "is_active": True
        })
        
        self.service.delete_field(field.id)
        deleted = DynamicFormField.query.get(field.id)
        self.assertIsNone(deleted)

if __name__ == "__main__":
    unittest.main()
