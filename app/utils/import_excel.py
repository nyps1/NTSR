import os
import argparse
import logging
from datetime import datetime
from io import BytesIO

import pandas as pd
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func

from app.extensions import db
from app.models import Request, User
from app.models.custom_field_definition import CustomFieldDefinition

# =========================
# Default Settings
# =========================

DEFAULT_EXCEL_PATH = "data/import_ntsr.xlsx"
DEFAULT_SHEET_NAME = "EHS History"

LOG_DIR = "logs"
REPORT_DIR = "reports"

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

LOG_FILE = os.path.join(LOG_DIR, f"import_excel_{RUN_ID}.log")
REPORT_FILE = os.path.join(REPORT_DIR, f"import_result_{RUN_ID}.xlsx")

# =========================
# Logging
# =========================

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

# =========================
# Basic Utility
# =========================

def clean(val):
    if pd.isna(val):
        return None
    val = str(val).strip()
    if val in ["", "nan", "NaN", "None", "NULL", "null"]:
        return None
    return val

def parse_date(val):
    try:
        if pd.isna(val):
            return None
        v = clean(val)
        if not v:
            return None
        return pd.to_datetime(v, errors="raise").date()
    except Exception:
        return None

def normalize_header(col):
    if col is None:
        return ""
    s = str(col).replace("\n", " ").replace("\r", " ").strip()
    import re
    return re.sub(r"\s+", " ", s)

def get_by_key(row, col_map, key):
    col = col_map.get(key)
    if not col:
        return None
    return row.get(col)

# =========================
# Sequence Sync
# =========================

def sync_ntsr_sequence():
    """
    Syncs the SQLite ntsr_monthly_seq table to the max NTSR number currently in the requests table
    so that auto-generation doesn't conflict with manually imported NTSR numbers.
    """
    try:
        # NTSR format is NTSRYYMMXXX (length 11)
        # e.g. NTSR2607004 -> YYMM is 2607, XXX is 004
        sql = """
        INSERT OR REPLACE INTO ntsr_monthly_seq (year_month, seq)
        SELECT 
            '20' || substr(ntsr_no, 5, 4) as ym,
            MAX(CAST(substr(ntsr_no, 9, 3) AS INTEGER)) as max_seq
        FROM requests
        WHERE ntsr_no LIKE 'NTSR_______'
        GROUP BY substr(ntsr_no, 5, 4);
        """
        db.session.execute(sql)
        db.session.commit()
        logger.info("Successfully synced ntsr_monthly_seq to max imported sequences.")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to sync NTSR sequence: {e}")

# =========================
# Column Mapping
# =========================

def build_column_map(columns):
    """
    Strict column mapping based exactly on export_service.py headers.
    """
    col_map = {}
    
    mapping = {
        "ID": "id",
        "NTSR No": "ntsr_no",
        "Applicant": "applicant",
        "Applicant ID": "applicant_id",
        "PGP Type": "pgp_type",
        "Product / Project": "product_project",
        "Module": "module",
        "Part No": "part_no",
        "Part Description": "part_description",
        "Coordinator": "coordinator",
        "PR Issuer": "pr_issuer",
        "PR Issuer Dept": "pr_issuer_dept",
        "NTSR Register Date": "ntsr_register_date",
        
        "Electrical": "electrical",
        "Ionizing Radiation": "ionizing_radiation",
        "Laser": "laser",
        "Lifting": "lifting",
        "Chemical Gas": "chemical_gas",
        "Thermal": "thermal",
        "Ergonomics": "ergonomics",
        "Mechanical": "mechanical",
        "Work High Tool": "work_high_tool",
        "Safety Risk": "safety_risk",
        
        "Safety Certified": "safety_certified",
        "Safety Certification": "safety_certification",
        "Function Description": "function_description",
        
        "R Status": "r_status",
        "Work Center": "work_center",
        "Area Owner": "area_owner",
        "Tool User": "tool_user",
        
        "PR Status": "pr_status",
        "Planned PR Date": "planned_pr_date",
        "Planned Entry Date": "planned_entry_date",
        
        "CP-1 Reviewer": "cp_minus1_reviewer",
        "CP-1 Result": "cp_minus1_result",
        "CP-1 Date": "cp_minus1_date",
        "CP-1 Notes": "cp_minus1_notes",
        
        "CP1 Reviewer": "cp1_reviewer",
        "CP1 Result": "cp1_result",
        "CP1 Date": "cp1_date",
        "CP1 Notes": "cp1_notes",
        
        "CP2 Reviewer": "cp2_reviewer",
        "CP2 Result": "cp2_result",
        "CP2 Date": "cp2_date",
        "CP2 Notes": "cp2_notes",
        
        "CP3 Reviewer": "cp3_reviewer",
        "CP3 Result": "cp3_result",
        "CP3 Date": "cp3_date",
        "CP3 Notes": "cp3_notes",
    }

    for col in columns:
        col_str = normalize_header(col)
        
        if col_str in mapping:
            col_map[mapping[col_str]] = col
        elif col_str.lower().startswith("addition"):
            key = col_str.lower()
            col_map[key] = col
            
    return col_map

# =========================
# Apply Row Data
# =========================

def apply_row_to_request(req, row, col_map, default_user):
    """
    Direct mapping without fuzzy logic. Expects Export format.
    """
    req.applicant_id = getattr(req, "applicant_id", None) or default_user.id
    
    req.pgp_type = clean(get_by_key(row, col_map, "pgp_type"))
    req.product_project = clean(get_by_key(row, col_map, "product_project"))
    req.module = clean(get_by_key(row, col_map, "module"))
    req.part_no = clean(get_by_key(row, col_map, "part_no"))
    req.part_description = clean(get_by_key(row, col_map, "part_description"))
    req.coordinator = clean(get_by_key(row, col_map, "coordinator"))
    req.pr_issuer = clean(get_by_key(row, col_map, "pr_issuer"))
    req.pr_issuer_dept = clean(get_by_key(row, col_map, "pr_issuer_dept"))
    req.ntsr_register_date = parse_date(get_by_key(row, col_map, "ntsr_register_date")) or datetime.today().date()
    
    req.electrical = clean(get_by_key(row, col_map, "electrical")) or "N"
    req.ionizing_radiation = clean(get_by_key(row, col_map, "ionizing_radiation")) or "N"
    req.laser = clean(get_by_key(row, col_map, "laser")) or "N"
    req.lifting = clean(get_by_key(row, col_map, "lifting")) or "N"
    req.chemical_gas = clean(get_by_key(row, col_map, "chemical_gas")) or "N"
    req.thermal = clean(get_by_key(row, col_map, "thermal")) or "N"
    req.ergonomics = clean(get_by_key(row, col_map, "ergonomics")) or "N"
    req.mechanical = clean(get_by_key(row, col_map, "mechanical")) or "N"
    req.work_high_tool = clean(get_by_key(row, col_map, "work_high_tool")) or "N"
    req.safety_risk = clean(get_by_key(row, col_map, "safety_risk")) or "N"
    
    req.safety_certified = clean(get_by_key(row, col_map, "safety_certified")) or "N"
    req.safety_certification = clean(get_by_key(row, col_map, "safety_certification")) or ""
    req.function_description = clean(get_by_key(row, col_map, "function_description")) or ""
    
    req.r_status = clean(get_by_key(row, col_map, "r_status")) or ""
    req.work_center = clean(get_by_key(row, col_map, "work_center")) or ""
    req.area_owner = clean(get_by_key(row, col_map, "area_owner")) or ""
    req.tool_user = clean(get_by_key(row, col_map, "tool_user")) or ""
    
    req.pr_status = clean(get_by_key(row, col_map, "pr_status")) or "未開PR"
    req.planned_pr_date = parse_date(get_by_key(row, col_map, "planned_pr_date"))
    req.planned_entry_date = parse_date(get_by_key(row, col_map, "planned_entry_date"))
    
    def _fix_cp_result(val):
        if val == "--" or val == "-":
            return " -- "
        return val
        
    req.cp_minus1_reviewer = clean(get_by_key(row, col_map, "cp_minus1_reviewer"))
    req.cp_minus1_result = _fix_cp_result(clean(get_by_key(row, col_map, "cp_minus1_result")))
    req.cp_minus1_date = parse_date(get_by_key(row, col_map, "cp_minus1_date"))
    req.cp_minus1_notes = clean(get_by_key(row, col_map, "cp_minus1_notes"))
    
    req.cp1_reviewer = clean(get_by_key(row, col_map, "cp1_reviewer"))
    req.cp1_result = _fix_cp_result(clean(get_by_key(row, col_map, "cp1_result")))
    req.cp1_date = parse_date(get_by_key(row, col_map, "cp1_date"))
    req.cp1_notes = clean(get_by_key(row, col_map, "cp1_notes"))
    
    req.cp2_reviewer = clean(get_by_key(row, col_map, "cp2_reviewer"))
    req.cp2_result = _fix_cp_result(clean(get_by_key(row, col_map, "cp2_result")))
    req.cp2_date = parse_date(get_by_key(row, col_map, "cp2_date"))
    req.cp2_notes = clean(get_by_key(row, col_map, "cp2_notes"))
    
    req.cp3_reviewer = clean(get_by_key(row, col_map, "cp3_reviewer"))
    req.cp3_result = _fix_cp_result(clean(get_by_key(row, col_map, "cp3_result")))
    req.cp3_date = parse_date(get_by_key(row, col_map, "cp3_date"))
    req.cp3_notes = clean(get_by_key(row, col_map, "cp3_notes"))
    
    return req

def apply_custom_fields(req, row, col_map):
    """
    Applies custom fields Addition0 through Addition10 directly to dynamic_data JSON.
    """
    if req.dynamic_data is None:
        req.dynamic_data = {}
        
    for i in range(11):
        key = f"addition{i}"
        val = clean(get_by_key(row, col_map, key))
        if val is not None:
            # Update the dynamic_data dictionary
            req.dynamic_data[key] = str(val)
            
    # SQLAlchemy JSON column needs to be flagged as modified if mutated in place
    from sqlalchemy.orm.attributes import flag_modified
    flag_modified(req, "dynamic_data")

# =========================
# Web API & CLI
# =========================

def import_excel_file(excel_file, sheet_name=DEFAULT_SHEET_NAME, update_existing=True, dry_run=False):
    report_rows = []

    if hasattr(excel_file, "read"):
        file_bytes = BytesIO(excel_file.read())
        try:
            excel_file.seek(0)
        except Exception:
            pass
        df = pd.read_excel(file_bytes, sheet_name=sheet_name if sheet_name else 0, engine="openpyxl")
    else:
        if not os.path.exists(excel_file):
            raise FileNotFoundError(f"Excel file not found: {excel_file}")
        df = pd.read_excel(excel_file, sheet_name=sheet_name if sheet_name else 0, engine="openpyxl")

    first_col = normalize_header(df.columns[0]) if len(df.columns) else ""
    if first_col.lower() in ["項目", "item", "no", "no."]:
        df = df.iloc[:, 1:].copy()

    col_map = build_column_map(df.columns)

    logger.info("===== START IMPORT =====")
    logger.info(f"Update existing: {update_existing}")
    logger.info(f"Column map: {col_map}")

    default_user = User.query.filter_by(username="user").first() or User.query.first()
    if not default_user:
        raise RuntimeError("DB has no user, cannot assign applicant_id")

    success = 0
    skipped = 0
    updated = 0
    failed = 0

    for idx, row in df.iterrows():
        excel_row = idx + 2
        ntsr_no = clean(get_by_key(row, col_map, "ntsr_no"))

        report = {
            "Excel Row": excel_row,
            "NTSR No.": ntsr_no,
            "Import Status": "",
            "Reason": "",
            "Action Needed": "",
        }

        if not ntsr_no:
            skipped += 1
            report.update({
                "Import Status": "SKIPPED",
                "Reason": "NTSR No. 空白",
                "Action Needed": "請補 NTSR No.",
            })
            report_rows.append(report)
            continue

        try:
            existing = Request.query.filter_by(ntsr_no=ntsr_no).first()

            if existing and not update_existing:
                skipped += 1
                report.update({
                    "Import Status": "SKIPPED",
                    "Reason": "系統已有此 NTSR",
                    "Action Needed": "如需覆蓋請啟用 update_existing",
                })
                report_rows.append(report)
                continue

            if existing:
                req = existing
                action = "UPDATED"
            else:
                req = Request(ntsr_no=ntsr_no, applicant_id=default_user.id)
                action = "SUCCESS"
                db.session.add(req)

            apply_row_to_request(req=req, row=row, col_map=col_map, default_user=default_user)
            db.session.flush()
            apply_custom_fields(req, row, col_map)

            if dry_run:
                db.session.rollback()
            else:
                db.session.commit()

            if action == "UPDATED":
                updated += 1
            else:
                success += 1

            report.update({
                "Import Status": action if not dry_run else f"DRY-RUN {action}",
                "Reason": "成功",
                "Action Needed": "-",
            })
            report_rows.append(report)

        except IntegrityError as e:
            db.session.rollback()
            failed += 1
            err_msg = str(e.orig) if hasattr(e, 'orig') else str(e)
            logger.error(f"IntegrityError: {err_msg}")
            report.update({
                "Import Status": "FAILED",
                "Reason": f"Constraint error: {err_msg}",
                "Action Needed": "Check fields",
            })
            report_rows.append(report)
        except Exception as e:
            db.session.rollback()
            failed += 1
            report.update({
                "Import Status": "FAILED",
                "Reason": str(e),
                "Action Needed": "Check logs",
            })
            report_rows.append(report)

    if not dry_run:
        sync_ntsr_sequence()

    report_df = pd.DataFrame(report_rows)
    report_df.to_excel(REPORT_FILE, index=False, engine="openpyxl")

    logger.info("===== IMPORT FINISHED =====")
    
    return {
        "success": success,
        "updated": updated,
        "skipped": skipped,
        "failed": failed,
        "report_file": REPORT_FILE,
    }

def main():
    from app import create_app
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--file", default=DEFAULT_EXCEL_PATH)
    parser.add_argument("-s", "--sheet", default=DEFAULT_SHEET_NAME)
    parser.add_argument("--update-existing", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        res = import_excel_file(
            excel_file=args.file,
            sheet_name=args.sheet,
            update_existing=args.update_existing,
            dry_run=args.dry_run
        )
        print(f"Finished: {res}")

if __name__ == "__main__":
    main()