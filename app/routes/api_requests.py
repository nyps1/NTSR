from flask import Blueprint, request, jsonify, abort
from datetime import datetime
from app.extensions import db
from app.models import Request

api_requests_bp = Blueprint("api_requests", __name__)


# =========================
# GET all requests
# =========================
@api_requests_bp.route("/api/requests", methods=["GET"])
def get_requests():
    rows = Request.query.order_by(Request.id.desc()).all()
    return jsonify([
        {
            "id": r.id,
            "ntsr_no": r.ntsr_no,
            "pgp_type": r.pgp_type,
            "product_project": r.product_project,
            "module": r.module,
            "case_status": "Closed" if r.is_completed else "Open",
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ])


# =========================
# GET single request
# =========================
@api_requests_bp.route("/api/requests/<int:request_id>", methods=["GET"])
def get_request(request_id):
    r = Request.query.get_or_404(request_id)
    return jsonify({
        "id": r.id,
        "ntsr_no": r.ntsr_no,
        "pgp_type": r.pgp_type,
        "product_project": r.product_project,
        "module": r.module,
        "part_no": r.part_no,
        "case_status": "Closed" if r.is_completed else "Open",
    })


# =========================
# CREATE request
# =========================
@api_requests_bp.route("/api/requests", methods=["POST"])
def create_request():
    data = request.get_json()
    if not data:
        abort(400, "JSON body required")

    r = Request(
        applicant_id=1,  # ⚠️ 暫時寫死，測試用
        pgp_type=data["pgp_type"],
        product_project=data["product_project"],
        module=data["module"],
        part_no=data["part_no"],
        part_description=data.get("part_description", ""),
        coordinator=data.get("coordinator", ""),
        pr_issuer=data.get("pr_issuer", ""),
        pr_issuer_dept=data.get("pr_issuer_dept", ""),
        ntsr_register_date=datetime.strptime(data["ntsr_register_date"], "%Y-%m-%d").date(),
        safety_risk=data.get("safety_risk", ""),
        safety_certified=data.get("safety_certified", "N"),
        sra=data.get("sra", "N"),
        safety_certification=data.get("safety_certification", ""),
        function_description=data.get("function_description", ""),
        r_status=data.get("r_status", "R0"),
        work_center=data.get("work_center", "WC"),
        area_owner=data.get("area_owner", ""),
        tool_user=data.get("tool_user", ""),
        pr_status=data.get("pr_status", "未開PR"),
        cp1_date=datetime.strptime(data["planned_cp1_date"], "%Y-%m-%d").date() if data.get("planned_cp1_date") else None,
        planned_pr_date=datetime.strptime(data["planned_pr_date"], "%Y-%m-%d").date() if data.get("planned_pr_date") else None,
        planned_entry_date=datetime.strptime(data["planned_entry_date"], "%Y-%m-%d").date() if data.get("planned_entry_date") else None,
    )

    db.session.add(r)
    db.session.commit()

    return jsonify({
        "message": "created",
        "id": r.id,
        "ntsr_no": r.ntsr_no,
    }), 201


# =========================
# UPDATE request
# =========================
@api_requests_bp.route("/api/requests/<int:request_id>", methods=["PUT"])
def update_request(request_id):
    r = Request.query.get_or_404(request_id)
    data = request.get_json()

    for field in ["product_project", "module"]:
        if field in data:
            setattr(r, field, data[field])

    if "case_status" in data:
        if data["case_status"] == "Closed":
            r.cp3_result = "Passed"
        else:
            r.cp3_result = " -- "

    db.session.commit()
    return jsonify({"message": "updated"})


# =========================
# DELETE request
# =========================
@api_requests_bp.route("/api/requests/<int:request_id>", methods=["DELETE"])
def delete_request(request_id):
    r = Request.query.get_or_404(request_id)
    db.session.delete(r)
    db.session.commit()
    return jsonify({"message": "deleted"})