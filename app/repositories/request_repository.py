from datetime import datetime
from sqlalchemy import func, or_, and_
from app.extensions import db
from app.models.request import Request
from app.core.filters import has_safety_risk, is_not_cancelled_request, is_empty_result, is_not_empty_result, is_not_cancelled_until_cp2, apply_ntsr_search, apply_ehs_list_search

class RequestRepository:
    def find_by_id(self, request_id: int) -> Request:
        return Request.query.get(request_id)

    def find_all(self):
        return Request.query.order_by(Request.created_at.desc()).all()

    def find_by_applicant(self, user_id: int):
        return Request.query.filter_by(applicant_id=user_id).order_by(Request.created_at.desc()).all()
    
    def apply_dashboard_filters(self, base_query, filter_params: dict):
        # Applies the filters from dashboard
        query = base_query

        if filter_params.get("start_yymm"):
            query = query.filter(func.substr(func.replace(Request.ntsr_no, " ", ""), 5, 4) >= filter_params["start_yymm"])
        
        if filter_params.get("end_yymm"):
            query = query.filter(func.substr(func.replace(Request.ntsr_no, " ", ""), 5, 4) <= filter_params["end_yymm"])
        
        for field in ["pgp_type", "product_project", "module", "coordinator", "pr_issuer_dept"]:
            val = filter_params.get(field)
            if val:
                query = query.filter(getattr(Request, field) == val)
        
        for date_field in ["planned_pr_date", "planned_entry_date"]:
            start_val = filter_params.get(f"{date_field}_start")
            end_val = filter_params.get(f"{date_field}_end")
            
            if start_val:
                query = query.filter(getattr(Request, date_field) >= start_val)
            if end_val:
                query = query.filter(getattr(Request, date_field) <= end_val)
        
        return query

    def get_distinct_options(self, field_name: str):
        col = getattr(Request, field_name)
        return [row[0] for row in Request.query.with_entities(col).filter(col.isnot(None), col != "").distinct().order_by(col.asc()).all()]

    def count(self, query):
        return query.count()

    def get_risk_counts(self, query):
        return {
            "Electrical": query.filter(func.upper(func.trim(Request.electrical)) == "Y").count(),
            "Ionizing Radiation": query.filter(func.upper(func.trim(Request.ionizing_radiation)) == "Y").count(),
            "Laser": query.filter(func.upper(func.trim(Request.laser)) == "Y").count(),
            "Lifting": query.filter(func.upper(func.trim(Request.lifting)) == "Y").count(),
            "Chemical / Gas": query.filter(func.upper(func.trim(Request.chemical_gas)) == "Y").count(),
            "Thermal": query.filter(func.upper(func.trim(Request.thermal)) == "Y").count(),
            "Ergonomics": query.filter(func.upper(func.trim(Request.ergonomics)) == "Y").count(),
            "Mechanical": query.filter(func.upper(func.trim(Request.mechanical)) == "Y").count(),
            "Work @ High Tool": query.filter(func.upper(func.trim(Request.work_high_tool)) == "Y").count(),
        }

    def get_pass_rate(self, query, result_column):
        from app.core.constants import EMPTY_RESULT
        total = query.filter(result_column.isnot(None), result_column != "", result_column != EMPTY_RESULT).count()
        passed = query.filter(result_column == "Passed").count()
        rate = round(passed / total * 100, 1) if total else 0
        return passed, total, rate

    def get_cp_requests(self, query, stage: str):
        if stage == "cp_minus1":
            return query.filter(
                or_(
                    is_empty_result(Request.cp_minus1_result),
                    Request.cp_minus1_result == "Requires action",
                ),
                or_(
                    Request.cp_minus1_result.is_(None),
                    Request.cp_minus1_result != "Cancel",
                )
            ).order_by(Request.created_at.desc()).all()
        elif stage == "cp0":
            return query.filter(
                is_not_cancelled_until_cp2(),
                Request.cp_minus1_result == "Passed",
                is_empty_result(Request.cp1_result),
                or_(
                    is_empty_result(Request.cp0_result),
                    Request.cp0_result == "Requires action",
                    Request.cp0_result == "Passed",
                )
            ).order_by(Request.created_at.desc()).all()
        elif stage == "cp1":
            return query.filter(
                is_not_cancelled_until_cp2(),
                Request.cp_minus1_result == "Passed",
                is_not_empty_result(Request.cp1_result),
                is_empty_result(Request.cp2_result),
                or_(
                    Request.cp1_result == "Requires action",
                    Request.cp1_result == "Passed",
                )
            ).order_by(Request.created_at.desc()).all()
        elif stage == "cp2":
            return query.filter(
                is_not_cancelled_until_cp2(),
                Request.cp_minus1_result == "Passed",
                is_not_empty_result(Request.cp2_result),
                is_empty_result(Request.cp3_result),
                or_(
                    Request.cp2_result == "Requires action",
                    Request.cp2_result == "Passed",
                )
            ).order_by(Request.created_at.desc()).all()
        elif stage == "cp3":
            return query.filter(
                or_(Request.cp_minus1_result.is_(None), Request.cp_minus1_result != "Cancel"),
                or_(Request.cp0_result.is_(None), Request.cp0_result != "Cancel"),
                or_(Request.cp1_result.is_(None), Request.cp1_result != "Cancel"),
                or_(Request.cp2_result.is_(None), Request.cp2_result != "Cancel"),
                is_not_empty_result(Request.cp3_result),
                Request.cp3_result.in_(["Requires action", "Passed", "Cancel"])
            ).order_by(Request.created_at.desc()).all()
        return []

    def get_cp_list(self, stage: str, keyword: str = ""):
        from flask import request
        # 暫時為了兼容舊路由而寫的 wrapper，將由 service 層調用
        # 但這個可以直接把搜尋條件包進來
        query = Request.query
        
        # apply search keyword if any
        if keyword:
            # mock request object for apply_ehs_list_search
            pass
            
        return query

    def create(self, **kwargs) -> Request:
        req = Request(**kwargs)
        db.session.add(req)
        return req

    def delete(self, request_id: int):
        req = self.find_by_id(request_id)
        if req:
            db.session.delete(req)
        return req
