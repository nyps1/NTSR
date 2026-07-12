import unittest
import os
from datetime import datetime
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.request import Request
from sql.init_sqlite_db import init_sqlite_db

class TestSystemWorkflow(unittest.TestCase):
    def setUp(self):
        # 建立測試用的 SQLite 檔案絕對路徑
        self.test_db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "test_system_ntsr.db"))
        
        # 使用 TestConfig 初始化，確保連線指向獨立測試資料庫
        class TestConfig:
            TESTING = True
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.test_db_path}"
            WTF_CSRF_ENABLED = False  # 停用 CSRF

        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        # 初始化資料庫（包含預設測試帳號）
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

    def login(self, username, password):
        """模擬使用者登入輔助函數"""
        return self.client.post(
            "/login",
            data=dict(username=username, password=password),
            follow_redirects=True
        )

    def test_end_to_end_approval_workflow(self):
        """測試完整的 NTSR 審核生命週期工作流（E2E Workflow）"""
        
        # ==========================================
        # 步驟 1: User 登入並建立申請單
        # ==========================================
        login_res = self.login("user", "user")
        self.assertEqual(login_res.status_code, 200)
        
        # 建立一筆帶有安全風險的申請單
        user_obj = User.query.filter_by(username="user").first()
        self.assertIsNotNone(user_obj)
        
        req = Request(
            applicant_id=user_obj.id,
            pgp_type="PGP",
            product_project="eP6 XLE",
            module="Column",
            part_no="SYS-E2E-100",
            part_description="System E2E Test Part",
            coordinator="E2E Coord",
            pr_issuer="E2E Issuer",
            pr_issuer_dept="E2E Dept",
            ntsr_register_date=datetime.today().date(),
            planned_pr_date=datetime.today().date(),
            planned_entry_date=datetime.today().date(),
            safety_certification="Tested System",
            function_description="System E2E test description",
            pr_status="未開PR",
            r_status="R0",
            work_center="WC",
            area_owner="Owner",
            tool_user="User",
            # 設定帶有電氣風險
            electrical="Y",
            safety_risk="N"
        )
        db.session.add(req)
        db.session.commit()
        
        # 重新查詢，確認已寫入資料庫並觸發 Trigger 生成案號
        saved_req = Request.query.filter_by(part_no="SYS-E2E-100").first()
        self.assertIsNotNone(saved_req)
        ntsr_no = saved_req.ntsr_no
        self.assertIsNotNone(ntsr_no)
        
        # 驗證 User Dashboard 與 My Requests 能成功渲染且包含該案號
        dash_res = self.client.get("/user/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        
        list_res = self.client.get("/user/my-requests")
        self.assertEqual(list_res.status_code, 200)
        self.assertIn(ntsr_no, list_res.get_data(as_text=True))

        # ==========================================
        # 步驟 2: EHS 登入，驗證待審核清單（CP-1 與 CP0 待審）
        # ==========================================
        # 登出 user，登入 ehs
        self.client.get("/logout")
        login_res = self.login("ehs", "ehs")
        self.assertEqual(login_res.status_code, 200)
        
        # 剛建立的 Request，cp_minus1_result 應為空，出現在 CP-1 待審清單中
        cp_minus1_res = self.client.get("/ehs/cp-minus1/pending")
        self.assertEqual(cp_minus1_res.status_code, 200)
        self.assertIn(ntsr_no, cp_minus1_res.get_data(as_text=True))
        
        # 將申請單推進至 CP0 階段（CP-1 設為 Passed）
        saved_req.cp_minus1_result = "Passed"
        saved_req.cp_minus1_date = datetime.today().date()
        db.session.commit()
        
        # 此時 cp1_result 為空，應該出現在 CP0 待審清單中
        cp0_list_res = self.client.get("/ehs/cp0/pending")
        self.assertEqual(cp0_list_res.status_code, 200)
        self.assertIn(ntsr_no, cp0_list_res.get_data(as_text=True))

        # ==========================================
        # 步驟 3: EHS 審核通過 CP0，進入 CP1 待審階段
        # ==========================================
        # 將 CP0 設為 Passed，CP1 設為 Passed
        saved_req.cp0_result = "Passed"
        saved_req.cp0_date = datetime.today().date()
        saved_req.cp1_result = "Passed"
        saved_req.cp1_date = datetime.today().date()
        db.session.commit()
        
        # 此時 cp1 有結果，且 cp2 為空，應該出現在 EHS 的 CP1 清單中
        cp1_list_res = self.client.get("/ehs/cp1/pending")
        self.assertEqual(cp1_list_res.status_code, 200)
        self.assertIn(ntsr_no, cp1_list_res.get_data(as_text=True))

        # ==========================================
        # 步驟 4: EHS 審核通過 CP2，進入 CP3 待審階段
        # ==========================================
        # 將 CP2 設為 Passed
        saved_req.cp2_result = "Passed"
        saved_req.cp2_date = datetime.today().date()
        db.session.commit()
        
        cp2_list_res = self.client.get("/ehs/cp2/pending")
        self.assertEqual(cp2_list_res.status_code, 200)
        self.assertIn(ntsr_no, cp2_list_res.get_data(as_text=True))

        # ==========================================
        # 步驟 5: TC 登入，進行 CP3 最終審核
        # ==========================================
        # 登出 ehs，登入 tc
        self.client.get("/logout")
        login_res = self.login("tc", "tc")
        self.assertEqual(login_res.status_code, 200)
        
        # 因為已完成 CP2 且 CP3 為空，它應該出現在 TC 的 CP3 待審核清單中
        tc_cp3_res = self.client.get("/tc/cp3/pending")
        self.assertEqual(tc_cp3_res.status_code, 200)
        self.assertIn(ntsr_no, tc_cp3_res.get_data(as_text=True))
        
        # TC 審核 Passed 歸檔
        saved_req.cp3_result = "Passed"
        saved_req.cp3_date = datetime.today().date()
        db.session.commit()
        
        # 驗證案號已從 CP3 待審核清單中移除
        tc_cp3_res = self.client.get("/tc/cp3/pending")
        self.assertNotIn(ntsr_no, tc_cp3_res.get_data(as_text=True))
        
        # 驗證案號出現在 TC 歷史紀錄 (History) 清單中
        tc_history_res = self.client.get("/tc/history")
        self.assertEqual(tc_history_res.status_code, 200)
        self.assertIn(ntsr_no, tc_history_res.get_data(as_text=True))

if __name__ == "__main__":
    unittest.main()
