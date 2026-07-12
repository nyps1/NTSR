import unittest
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.request import Request

class TestUnitModels(unittest.TestCase):
    def setUp(self):
        # 定義測試配置並傳遞給 Flask Factory
        class TestConfig:
            TESTING = True
            SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
            WTF_CSRF_ENABLED = False

        self.app = create_app(TestConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_user_password_hashing(self):
        """測試使用者密碼雜湊與驗證功能"""
        u = User(username="test_user", role="user", full_name="Test User")
        u.set_password("secret_pass123")
        
        # 驗證密碼雜湊成功
        self.assertIsNotNone(u.password_hash)
        self.assertNotEqual(u.password_hash, "secret_pass123")
        
        # 驗證正確密碼
        self.assertTrue(u.check_password("secret_pass123"))
        
        # 驗證錯誤密碼
        self.assertFalse(u.check_password("wrong_password"))

    def test_request_safety_risk_calculation(self):
        """測試 Request 模型安全風險的自動計算邏輯"""
        req = Request(
            applicant_id=1,
            pgp_type="PGP",
            product_project="Test Project",
            module="Test Module",
            part_no="123456",
            part_description="Test Part",
            coordinator="Coordinator",
            pr_issuer="Issuer",
            pr_issuer_dept="Dept",
            r_status="R0",
            work_center="WC",
            area_owner="Owner",
            tool_user="User",
            pr_status="未開PR",
            safety_certification="None",
            function_description="Test Function",
            # 預設所有風險為 N
            electrical="N",
            ionizing_radiation="N",
            laser="N",
            lifting="N",
            chemical_gas="N",
            thermal="N",
            ergonomics="N",
            mechanical="N",
            work_high_tool="N"
        )
        
        # 初次計算，安全風險應為 N
        req.calculate_safety_risk()
        self.assertEqual(req.safety_risk, "N")
        
        # 將其中一項安全風險設為 Y，安全風險應變為 Y
        req.electrical = "Y"
        req.calculate_safety_risk()
        self.assertEqual(req.safety_risk, "Y")
        
        # 將該風險設回 N，並將另一項設為 Y，安全風險仍應為 Y
        req.electrical = "N"
        req.laser = "Y"
        req.calculate_safety_risk()
        self.assertEqual(req.safety_risk, "Y")

    def test_request_status_properties(self):
        """測試 Request 狀態輔助屬性（如 is_cancelled、is_completed）"""
        req = Request(
            applicant_id=1,
            pgp_type="PGP",
            product_project="Test Project",
            module="Test Module",
            part_no="123456",
            part_description="Test Part",
            coordinator="Coordinator",
            pr_issuer="Issuer",
            pr_issuer_dept="Dept",
            r_status="R0",
            work_center="WC",
            area_owner="Owner",
            tool_user="User",
            pr_status="未開PR",
            safety_certification="None",
            function_description="Test Function",
            # 預設為等待審核狀態
            cp_minus1_result=" -- ",
            cp0_result=" -- ",
            cp1_result=" -- ",
            cp2_result=" -- ",
            cp3_result=" -- "
        )
        
        # 初始狀態應未取消、未完成
        self.assertFalse(req.is_cancelled)
        self.assertFalse(req.is_completed)
        self.assertTrue(req.is_cp_minus1_pending)
        
        # 當任一審核結果為 Cancel，應該標記為已取消
        req.cp1_result = "Cancel"
        self.assertTrue(req.is_cancelled)
        self.assertFalse(req.is_completed)
        
        # 還原並設定為完成狀態
        req.cp1_result = "Passed"
        req.cp_minus1_result = "Passed"
        req.cp0_result = "Passed"
        req.cp2_result = "Passed"
        req.cp3_result = "Passed"
        
        self.assertFalse(req.is_cancelled)
        self.assertTrue(req.is_completed)

if __name__ == "__main__":
    unittest.main()
