import unittest
import os
from datetime import datetime
from app import create_app
from app.extensions import db
from app.models.request import Request
from sql.init_sqlite_db import init_sqlite_db

class TestIntegration(unittest.TestCase):
    def setUp(self):
        # 建立測試用 SQLite 檔案絕對路徑，確保 SQLite 連線引擎能正確定位
        self.test_db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_ntsr.db"))
        
        # 使用 TestConfig 來初始化 app，確保在 create_app 執行當下即設定好正確的 URI
        class TestConfig:
            TESTING = True
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.test_db_path}"
            WTF_CSRF_ENABLED = False

        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        # 初始化資料庫 tables 與 triggers
        init_sqlite_db(self.test_db_path, reset_db=True)
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        self.app_context.pop()
        
        # 清理測試用的資料庫檔案
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except OSError:
                pass

    def test_database_triggers(self):
        """測試 SQLite 觸發器（Trigger）是否能在資料庫寫入時自動生成案號與計算風險"""
        req = Request(
            applicant_id=1,
            pgp_type="PGP",
            product_project="eP6 XLE",
            module="Column",
            part_no="IT-99999",
            part_description="Integration Test Part",
            coordinator="Coord",
            pr_issuer="Issuer",
            pr_issuer_dept="Dept",
            ntsr_register_date=datetime.today().date(),
            planned_pr_date=datetime.today().date(),
            planned_entry_date=datetime.today().date(),
            safety_certification="None",
            function_description="Test Function",
            pr_status="未開PR",
            r_status="R0",
            work_center="WC",
            area_owner="Owner",
            tool_user="User",
            # 設定電氣與雷射為 Y
            electrical="Y",
            laser="Y",
            safety_risk="N"
        )
        
        db.session.add(req)
        db.session.commit()
        
        # 從資料庫重新讀取
        saved = Request.query.filter_by(part_no="IT-99999").first()
        self.assertIsNotNone(saved)
        
        # 1. 驗證案號由 Trigger 自動生成，且為 NTSR 開頭
        self.assertIsNotNone(saved.ntsr_no)
        self.assertTrue(saved.ntsr_no.startswith("NTSR"))
        
        # 2. 驗證 Trigger 自動判定 safety_risk 為 Y
        self.assertEqual(saved.safety_risk, "Y")

    def test_api_crud_operations(self):
        """測試 API 路由是否能正常執行 CRUD 整合操作"""
        payload = {
            "pgp_type": "PGP",
            "product_project": "waze2.0",
            "module": "Column",
            "part_no": "API-112233",
            "part_description": "API Test",
            "coordinator": "API Coord",
            "pr_issuer": "API Issuer",
            "pr_issuer_dept": "API Dept",
            "ntsr_register_date": "2026-07-12",
            "planned_cp1_date": "2026-07-15",
            "planned_pr_date": "2026-07-16",
            "planned_entry_date": "2026-07-17",
            "safety_risk": "N",
            "safety_certification": "None",
            "area_owner": "API Owner",
            "tool_user": "API Tool User"
        }
        
        # 1. Create (POST)
        response = self.client.post(
            "/api/requests",
            json=payload
        )
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data["message"], "created")
        request_id = data["id"]
        
        # 2. Read (GET List)
        response = self.client.get("/api/requests")
        self.assertEqual(response.status_code, 200)
        lst = response.get_json()
        self.assertTrue(len(lst) > 0)
        self.assertEqual(lst[0]["id"], request_id)
        
        # 3. Read Single (GET Detail)
        response = self.client.get(f"/api/requests/{request_id}")
        self.assertEqual(response.status_code, 200)
        detail = response.get_json()
        self.assertEqual(detail["part_no"], "API-112233")
        
        # 4. Update (PUT)
        update_payload = {
            "case_status": "Closed",
            "product_project": "eScan2200",
            "module": "stage"
        }
        response = self.client.put(
            f"/api/requests/{request_id}",
            json=update_payload
        )
        self.assertEqual(response.status_code, 200)
        
        # 再次查詢確認更新成功
        response = self.client.get(f"/api/requests/{request_id}")
        detail = response.get_json()
        self.assertEqual(detail["case_status"], "Closed")
        
        # 5. Delete (DELETE)
        response = self.client.delete(f"/api/requests/{request_id}")
        self.assertEqual(response.status_code, 200)
        
        # 確認已被刪除
        response = self.client.get(f"/api/requests/{request_id}")
        self.assertEqual(response.status_code, 404)

if __name__ == "__main__":
    unittest.main()
