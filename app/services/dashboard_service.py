from app.repositories.request_repository import RequestRepository
from app.models.request import Request
from app.core.filters import is_not_cancelled_request, has_safety_risk
from app.utils.helpers import get_current_step, build_cp_monthly_result_summary, make_funnel_row

class DashboardService:
    def __init__(self, request_repo: RequestRepository = None):
        self._req_repo = request_repo or RequestRepository()

    def get_dashboard_data(self, filter_params: dict):
        base_query = Request.query
        
        # apply global filters (yymm, options, dates)
        base_query = self._req_repo.apply_dashboard_filters(base_query, filter_params)
        
        # all queries for KPI should exclude cancelled
        active_query = base_query.filter(is_not_cancelled_request())
        risk_query = active_query.filter(has_safety_risk())

        # KPIs
        total = self._req_repo.count(active_query)
        pgp = self._req_repo.count(active_query.filter(Request.pgp_type == "PGP"))
        npgp = self._req_repo.count(active_query.filter(Request.pgp_type == "N-PGP"))
        risk_count = self._req_repo.count(risk_query)

        # Risk Distribution
        risk_counts = self._req_repo.get_risk_counts(active_query)
        risk_pairs = sorted(risk_counts.items(), key=lambda x: x[1], reverse=True)
        risk_labels = [x[0] for x in risk_pairs]
        risk_values = [x[1] for x in risk_pairs]

        # Pass Rates
        cp1_pass, cp1_total, cp1_rate = self._req_repo.get_pass_rate(risk_query, Request.cp1_result)
        cp2_pass, cp2_total, cp2_rate = self._req_repo.get_pass_rate(risk_query, Request.cp2_result)
        cp3_pass, cp3_total, cp3_rate = self._req_repo.get_pass_rate(risk_query, Request.cp3_result)
        
        cp_labels = ["CP1", "CP2", "CP3"]
        cp_rates = [cp1_rate, cp2_rate, cp3_rate]

        # Risk per request rows
        all_active_reqs = active_query.order_by(Request.created_at.desc()).all()
        risk_per_request_rows = []
        for r in all_active_reqs:
            risk_number = sum([
                1 if str(r.electrical).strip().upper() == "Y" else 0,
                1 if str(r.ionizing_radiation).strip().upper() == "Y" else 0,
                1 if str(r.laser).strip().upper() == "Y" else 0,
                1 if str(r.lifting).strip().upper() == "Y" else 0,
                1 if str(r.chemical_gas).strip().upper() == "Y" else 0,
                1 if str(r.thermal).strip().upper() == "Y" else 0,
                1 if str(r.ergonomics).strip().upper() == "Y" else 0,
                1 if str(r.mechanical).strip().upper() == "Y" else 0,
                1 if str(r.work_high_tool).strip().upper() == "Y" else 0,
            ])
            risk_per_request_rows.append({
                "id": r.id,
                "ntsr_no": r.ntsr_no or f"ID {r.id}",
                "product_project": r.product_project or "—",
                "module": r.module or "—",
                "risk_number": risk_number,
                "current_step": get_current_step(r),
            })

        # Funnel
        cp_minus1_reqs = self._req_repo.get_cp_requests(active_query, "cp_minus1")
        cp0_reqs = self._req_repo.get_cp_requests(risk_query, "cp0")

        for r in cp0_reqs[:10]:
            print(
                f"ID={r.id}",
                f"CP-1={repr(r.cp_minus1_result)}",
                f"CP0={repr(r.cp0_result)}",
                f"CP1={repr(r.cp1_result)}"
            )
        
        cp1_reqs = self._req_repo.get_cp_requests(risk_query, "cp1")
        cp2_reqs = self._req_repo.get_cp_requests(risk_query, "cp2")
        cp3_reqs = self._req_repo.get_cp_requests(risk_query, "cp3")

        funnel_summary_data = {
            "CP-1": [make_funnel_row(r, "CP-1", "Waiting for CP-1 result") for r in cp_minus1_reqs],
            "CP0": [make_funnel_row(r, "CP0", "Waiting for CP0 result") for r in cp0_reqs],
            "CP1": [make_funnel_row(r, "CP1", "Waiting for CP1 result") for r in cp1_reqs],
            "CP2": [make_funnel_row(r, "CP2", "Waiting for CP2 result") for r in cp2_reqs],
            "CP3": [make_funnel_row(r, "CP3", "Waiting for CP3 result") for r in cp3_reqs],
        }

        funnel_labels = ["CP-1", "CP0", "CP1", "CP2", "CP3"]
        funnel_values = [len(funnel_summary_data[stage]) for stage in funnel_labels]

        monthly_summary = build_cp_monthly_result_summary(risk_query.all())

        # Options for UI filters
        pgp_type_options = self._req_repo.get_distinct_options("pgp_type")
        product_project_options = self._req_repo.get_distinct_options("product_project")
        module_options = self._req_repo.get_distinct_options("module")
        coordinator_options = self._req_repo.get_distinct_options("coordinator")
        pr_issuer_dept_options = self._req_repo.get_distinct_options("pr_issuer_dept")

        return {
            "total": total,
            "pgp": pgp,
            "npgp": npgp,
            "risk_count": risk_count,
            "risk_labels": risk_labels,
            "risk_values": risk_values,
            "cp1_pass": cp1_pass, "cp1_total": cp1_total, "cp1_rate": cp1_rate,
            "cp2_pass": cp2_pass, "cp2_total": cp2_total, "cp2_rate": cp2_rate,
            "cp3_pass": cp3_pass, "cp3_total": cp3_total, "cp3_rate": cp3_rate,
            "cp_labels": cp_labels,
            "cp_rates": cp_rates,
            "risk_per_request_rows": risk_per_request_rows,
            "funnel_labels": funnel_labels,
            "funnel_values": funnel_values,
            "funnel_summary_data": funnel_summary_data,
            "monthly_summary": monthly_summary,
            "filter_options": {
                "pgp_type": pgp_type_options,
                "product_project": product_project_options,
                "module": module_options,
                "coordinator": coordinator_options,
                "pr_issuer_dept": pr_issuer_dept_options,
            }
        }
