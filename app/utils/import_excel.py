import os
import argparse
import logging
import traceback
from collections import Counter
from datetime import datetime
from io import BytesIO
from time import perf_counter

import pandas as pd
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Request, User, UploadBuffer
from app.models.custom_field_definition import CustomFieldDefinition
import json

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

def shorten_text(value, max_length=1000):
    """
    避免資料庫錯誤或欄位內容太長，造成 log 難以閱讀。
    """
    if value is None:
        return ""

    text_value = str(value).replace("\n", " ").replace("\r", " ").strip()

    if len(text_value) > max_length:
        return text_value[:max_length] + "...[truncated]"

    return text_value


def get_exception_message(exception):
    """
    取得較完整、適合記錄到報表及後端 log 的錯誤訊息。
    """
    error_type = type(exception).__name__

    if isinstance(exception, IntegrityError):
        original_error = getattr(exception, "orig", None)
        original_message = str(original_error or exception)

        statement = getattr(exception, "statement", None)
        params = getattr(exception, "params", None)

        details = [
            f"Error Type: {error_type}",
            f"Database Error: {shorten_text(original_message)}",
        ]

        if statement:
            details.append(f"SQL: {shorten_text(statement)}")

        if params:
            details.append(f"Parameters: {shorten_text(params)}")

        return " | ".join(details)

    return f"Error Type: {error_type} | Message: {shorten_text(exception)}"


def build_row_context(row, col_map):
    """
    建立失敗列的關鍵資料，方便從後端 log 判斷是哪筆資料發生問題。
    """
    important_keys = [
        "ntsr_no",
        "pgp_type",
        "product_project",
        "module",
        "part_no",
        "coordinator",
        "pr_issuer",
        "pr_issuer_dept",
        "ntsr_register_date",
        "pr_status",
        "cp_minus1_result",
        "cp1_result",
        "cp2_result",
        "cp3_result",
    ]

    context = {}

    for key in important_keys:
        value = clean(get_by_key(row, col_map, key))

        if value is not None:
            context[key] = shorten_text(value, max_length=200)

    return context

# =========================
# Sequence Sync
# =========================

def sync_ntsr_sequence():
    """
    Sync SQLite ntsr_monthly_seq table to the maximum sequence
    currently found in the requests table.
    """
    try:
        sql = """
        INSERT OR REPLACE INTO ntsr_monthly_seq (year_month, seq)
        SELECT
            '20' || substr(ntsr_no, 5, 4) AS ym,
            MAX(CAST(substr(ntsr_no, 9, 3) AS INTEGER)) AS max_seq
        FROM requests
        WHERE ntsr_no LIKE 'NTSR_______'
        GROUP BY substr(ntsr_no, 5, 4);
        """

        db.session.execute(text(sql))
        db.session.commit()

        logger.info(
            "NTSR sequence synchronization completed successfully."
        )

        return {
            "success": True,
            "message": "Sequence synchronized successfully",
        }

    except Exception as e:
        db.session.rollback()

        logger.exception(
            "NTSR sequence synchronization failed. Error=%s",
            get_exception_message(e),
        )

        return {
            "success": False,
            "message": get_exception_message(e),
        }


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
        "SRA": "sra",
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
    
    req.pgp_type = clean(get_by_key(row, col_map, "pgp_type")) or ""
    req.product_project = clean(get_by_key(row, col_map, "product_project")) or ""
    req.module = clean(get_by_key(row, col_map, "module")) or ""
    req.part_no = clean(get_by_key(row, col_map, "part_no")) or ""
    req.part_description = clean(get_by_key(row, col_map, "part_description")) or ""
    req.coordinator = clean(get_by_key(row, col_map, "coordinator")) or ""
    req.pr_issuer = clean(get_by_key(row, col_map, "pr_issuer")) or ""
    req.pr_issuer_dept = clean(get_by_key(row, col_map, "pr_issuer_dept")) or ""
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
    req.sra = clean(get_by_key(row, col_map, "sra")) or "N"
    req.safety_certification = clean(get_by_key(row, col_map, "safety_certification")) or ""
    req.function_description = clean(get_by_key(row, col_map, "function_description")) or ""
    
    req.r_status = clean(get_by_key(row, col_map, "r_status")) or ""
    req.work_center = clean(get_by_key(row, col_map, "work_center")) or ""
    req.area_owner = clean(get_by_key(row, col_map, "area_owner")) or ""
    req.tool_user = clean(get_by_key(row, col_map, "tool_user")) or ""
    
    req.pr_status = clean(get_by_key(row, col_map, "pr_status")) or "未開PR"
    req.planned_pr_date = parse_date(get_by_key(row, col_map, "planned_pr_date")) or datetime.today().date()
    req.planned_entry_date = parse_date(get_by_key(row, col_map, "planned_entry_date")) or datetime.today().date()
    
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

def import_excel_file(
    excel_file,
    sheet_name=DEFAULT_SHEET_NAME,
    update_existing=True,
    dry_run=False,
    overwrite_all=False,
):
    started_at = datetime.now()
    start_timer = perf_counter()

    report_rows = []
    failure_details = []
    skipped_details = []
    success_details = []
    failure_reason_counter = Counter()

    source_name = getattr(excel_file, "filename", None)

    if not source_name:
        source_name = str(excel_file)

    logger.info("=" * 80)
    logger.info("IMPORT STARTED")
    logger.info(
        "Source=%s | Sheet=%s | UpdateExisting=%s | DryRun=%s | RunID=%s",
        source_name,
        sheet_name,
        update_existing,
        dry_run,
        RUN_ID,
    )

    try:
        # -------------------------------------------------
        # Read Excel
        # -------------------------------------------------
        if hasattr(excel_file, "read"):
            file_bytes = BytesIO(excel_file.read())

            try:
                excel_file.seek(0)
            except Exception:
                pass

            df = pd.read_excel(
                file_bytes,
                sheet_name=sheet_name if sheet_name else 0,
                engine="openpyxl",
            )
        else:
            if not os.path.exists(excel_file):
                raise FileNotFoundError(
                    f"Excel file not found: {excel_file}"
                )

            df = pd.read_excel(
                excel_file,
                sheet_name=sheet_name if sheet_name else 0,
                engine="openpyxl",
            )

        logger.info(
            "Excel loaded successfully. Rows=%s | Columns=%s",
            len(df.index),
            len(df.columns),
        )

        logger.info(
            "Original Excel columns=%s",
            [normalize_header(col) for col in df.columns],
        )

        # -------------------------------------------------
        # Remove sequence column
        # -------------------------------------------------
        first_col = normalize_header(df.columns[0]) if len(df.columns) else ""

        if first_col.lower() in ["項目", "item", "no", "no."]:
            logger.info(
                "Removed first sequence column. Column=%s",
                first_col,
            )
            df = df.iloc[:, 1:].copy()

        # -------------------------------------------------
        # Build column map
        # -------------------------------------------------
        col_map = build_column_map(df.columns)

        logger.info("Column map=%s", col_map)

        required_columns = {
            "ntsr_no": "NTSR No",
        }

        missing_columns = [
            excel_name
            for key, excel_name in required_columns.items()
            if key not in col_map
        ]

        if missing_columns:
            raise ValueError(
                "Required Excel columns are missing: "
                + ", ".join(missing_columns)
            )

        mapped_keys = sorted(col_map.keys())

        logger.info(
            "Mapped columns count=%s | Mapped keys=%s",
            len(mapped_keys),
            mapped_keys,
        )

        # -------------------------------------------------
        # Find default applicant
        # -------------------------------------------------
        default_user = (
            User.query.filter_by(username="user").first()
            or User.query.first()
        )

        if not default_user:
            raise RuntimeError(
                "DB has no user, cannot assign applicant_id"
            )

        logger.info(
            "Default user selected. ID=%s | Username=%s",
            default_user.id,
            getattr(default_user, "username", None),
        )

        if overwrite_all and not dry_run:
            logger.info("overwrite_all is True. Clearing all existing requests and upload buffers...")
            UploadBuffer.query.delete()
            Request.query.delete()
            db.session.commit()
            logger.info("Existing records cleared.")

        success = 0
        skipped = 0
        updated = 0
        failed = 0

        total_rows = len(df.index)

        # -------------------------------------------------
        # Process rows
        # -------------------------------------------------
        for row_number, (idx, row) in enumerate(
            df.iterrows(),
            start=1,
        ):
            row_start_timer = perf_counter()
            excel_row = idx + 2
            ntsr_no = clean(
                get_by_key(row, col_map, "ntsr_no")
            )

            report = {
                "Excel Row": excel_row,
                "NTSR No.": ntsr_no,
                "Import Status": "",
                "Reason": "",
                "Error Type": "",
                "Action Needed": "",
                "Duration Seconds": "",
            }

            logger.info(
                "[%s/%s] Processing ExcelRow=%s | NTSR=%s",
                row_number,
                total_rows,
                excel_row,
                ntsr_no or "(blank)",
            )

            # ---------------------------------------------
            # Skip blank NTSR number
            # ---------------------------------------------
            if not ntsr_no:
                skipped += 1

                duration = round(
                    perf_counter() - row_start_timer,
                    4,
                )

                skip_detail = {
                    "excel_row": excel_row,
                    "ntsr_no": None,
                    "reason": "NTSR No. 空白",
                }

                skipped_details.append(skip_detail)

                report.update({
                    "Import Status": "SKIPPED",
                    "Reason": "NTSR No. 空白",
                    "Error Type": "",
                    "Action Needed": "請補 NTSR No.",
                    "Duration Seconds": duration,
                })

                report_rows.append(report)

                logger.warning(
                    "[%s/%s] SKIPPED | ExcelRow=%s | "
                    "Reason=NTSR No. is blank | Duration=%ss",
                    row_number,
                    total_rows,
                    excel_row,
                    duration,
                )

                continue

            try:
                existing = Request.query.filter_by(
                    ntsr_no=ntsr_no
                ).first()

                # -----------------------------------------
                # Existing record but update disabled
                # -----------------------------------------
                if existing and not update_existing:
                    skipped += 1

                    duration = round(
                        perf_counter() - row_start_timer,
                        4,
                    )

                    skip_detail = {
                        "excel_row": excel_row,
                        "ntsr_no": ntsr_no,
                        "reason": "系統已有此 NTSR",
                    }

                    skipped_details.append(skip_detail)

                    report.update({
                        "Import Status": "SKIPPED",
                        "Reason": "系統已有此 NTSR",
                        "Error Type": "",
                        "Action Needed":
                            "如需覆蓋請啟用 update_existing",
                        "Duration Seconds": duration,
                    })

                    report_rows.append(report)

                    logger.warning(
                        "[%s/%s] SKIPPED | ExcelRow=%s | "
                        "NTSR=%s | Reason=Existing record and "
                        "update_existing is disabled | Duration=%ss",
                        row_number,
                        total_rows,
                        excel_row,
                        ntsr_no,
                        duration,
                    )

                    continue

                # -----------------------------------------
                # Decide insert or update
                # -----------------------------------------
                if existing:
                    req = existing
                    action = "UPDATED"

                    logger.debug(
                        "Existing request found. "
                        "RequestID=%s | NTSR=%s",
                        req.id,
                        ntsr_no,
                    )
                else:
                    req = Request(
                        ntsr_no=ntsr_no,
                        applicant_id=default_user.id,
                    )
                    action = "SUCCESS"

                    db.session.add(req)

                    logger.debug(
                        "Creating new request. NTSR=%s",
                        ntsr_no,
                    )

                # -----------------------------------------
                # Apply Excel data
                # -----------------------------------------
                apply_row_to_request(
                    req=req,
                    row=row,
                    col_map=col_map,
                    default_user=default_user,
                )

                db.session.flush()

                apply_custom_fields(
                    req=req,
                    row=row,
                    col_map=col_map,
                )

                request_id = getattr(req, "id", None)

                # -----------------------------------------
                # Commit or dry-run rollback
                # -----------------------------------------
                if dry_run:
                    db.session.rollback()
                else:
                    db.session.commit()

                if action == "UPDATED":
                    updated += 1
                else:
                    success += 1

                duration = round(
                    perf_counter() - row_start_timer,
                    4,
                )

                final_status = (
                    f"DRY-RUN {action}"
                    if dry_run
                    else action
                )

                success_detail = {
                    "excel_row": excel_row,
                    "request_id": request_id,
                    "ntsr_no": ntsr_no,
                    "status": final_status,
                    "duration_seconds": duration,
                }

                success_details.append(success_detail)

                report.update({
                    "Import Status": final_status,
                    "Reason": "成功",
                    "Error Type": "",
                    "Action Needed": "-",
                    "Duration Seconds": duration,
                })

                report_rows.append(report)

                logger.info(
                    "[%s/%s] %s | ExcelRow=%s | "
                    "RequestID=%s | NTSR=%s | Duration=%ss",
                    row_number,
                    total_rows,
                    final_status,
                    excel_row,
                    request_id,
                    ntsr_no,
                    duration,
                )

            except IntegrityError as e:
                db.session.rollback()
                failed += 1

                # Save to UploadBuffer (Skip if dry_run)
                if not dry_run:
                    try:
                        error_msg = get_exception_message(e)
                        raw_json = json.dumps(row.to_dict(), default=str)
                        buf = UploadBuffer(
                            ntsr_no=ntsr_no or "UNKNOWN",
                            raw_data=raw_json,
                            error_message=error_msg
                        )
                        db.session.add(buf)
                        db.session.commit()
                    except Exception as buffer_err:
                        logger.error(f"Failed to save to UploadBuffer: {buffer_err}")
                        db.session.rollback()

                duration = round(
                    perf_counter() - row_start_timer,
                    4,
                )

                error_type = type(e).__name__
                error_message = get_exception_message(e)
                row_context = build_row_context(row, col_map)

                failure_reason_counter[error_type] += 1

                failure_detail = {
                    "excel_row": excel_row,
                    "ntsr_no": ntsr_no,
                    "error_type": error_type,
                    "reason": error_message,
                    "row_context": row_context,
                    "duration_seconds": duration,
                }

                failure_details.append(failure_detail)

                report.update({
                    "Import Status": "FAILED",
                    "Reason": error_message,
                    "Error Type": error_type,
                    "Action Needed":
                        "檢查資料庫欄位長度、必填欄位、唯一值及外鍵",
                    "Duration Seconds": duration,
                })

                report_rows.append(report)

                logger.exception(
                    "[%s/%s] FAILED | ExcelRow=%s | "
                    "NTSR=%s | ErrorType=%s | Error=%s | "
                    "RowContext=%s | Duration=%ss",
                    row_number,
                    total_rows,
                    excel_row,
                    ntsr_no,
                    error_type,
                    error_message,
                    row_context,
                    duration,
                )

            except Exception as e:
                db.session.rollback()
                failed += 1

                # Save to UploadBuffer (Skip if dry_run)
                if not dry_run:
                    try:
                        error_msg = get_exception_message(e)
                        raw_json = json.dumps(row.to_dict(), default=str)
                        buf = UploadBuffer(
                            ntsr_no=ntsr_no or "UNKNOWN",
                            raw_data=raw_json,
                            error_message=error_msg
                        )
                        db.session.add(buf)
                        db.session.commit()
                    except Exception as buffer_err:
                        logger.error(f"Failed to save to UploadBuffer: {buffer_err}")
                        db.session.rollback()

                duration = round(
                    perf_counter() - row_start_timer,
                    4,
                )

                error_type = type(e).__name__
                error_message = get_exception_message(e)
                row_context = build_row_context(row, col_map)

                failure_reason_counter[error_type] += 1

                failure_detail = {
                    "excel_row": excel_row,
                    "ntsr_no": ntsr_no,
                    "error_type": error_type,
                    "reason": error_message,
                    "row_context": row_context,
                    "duration_seconds": duration,
                }

                failure_details.append(failure_detail)

                report.update({
                    "Import Status": "FAILED",
                    "Reason": error_message,
                    "Error Type": error_type,
                    "Action Needed": "檢查後端 log traceback",
                    "Duration Seconds": duration,
                })

                report_rows.append(report)

                # logger.exception automatically prints traceback
                logger.exception(
                    "[%s/%s] FAILED | ExcelRow=%s | "
                    "NTSR=%s | ErrorType=%s | Error=%s | "
                    "RowContext=%s | Duration=%ss",
                    row_number,
                    total_rows,
                    excel_row,
                    ntsr_no,
                    error_type,
                    error_message,
                    row_context,
                    duration,
                )

        # -------------------------------------------------
        # Sequence synchronization
        # -------------------------------------------------
        sequence_sync_result = None

        if not dry_run:
            sequence_sync_result = sync_ntsr_sequence()
        else:
            sequence_sync_result = {
                "success": True,
                "message": "Skipped because this is a dry run",
            }

        # -------------------------------------------------
        # Write report
        # -------------------------------------------------
        report_df = pd.DataFrame(report_rows)

        report_df.to_excel(
            REPORT_FILE,
            index=False,
            engine="openpyxl",
        )

        finished_at = datetime.now()
        total_duration = round(
            perf_counter() - start_timer,
            3,
        )

        processed = success + updated + skipped + failed

        result = {
            "success": success,
            "updated": updated,
            "skipped": skipped,
            "failed": failed,
            "total_rows": total_rows,
            "processed_rows": processed,
            "dry_run": dry_run,
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "duration_seconds": total_duration,
            "source_file": source_name,
            "sheet_name": sheet_name,
            "report_file": os.path.abspath(REPORT_FILE),
            "log_file": os.path.abspath(LOG_FILE),
            "sequence_sync": sequence_sync_result,
            "failure_summary": dict(failure_reason_counter),
            "failures": failure_details,
            "skipped_details": skipped_details,
            "processed_details": success_details,
        }

        # -------------------------------------------------
        # Detailed backend summary
        # -------------------------------------------------
        logger.info("-" * 80)
        logger.info(
            "Import completed. "
            "Total=%s Processed=%s Success=%s Updated=%s "
            "Skipped=%s Failed=%s DryRun=%s Duration=%ss",
            total_rows,
            processed,
            success,
            updated,
            skipped,
            failed,
            dry_run,
            total_duration,
        )

        logger.info(
            "Failure summary=%s",
            dict(failure_reason_counter),
        )

        if failure_details:
            logger.error(
                "Import contains %s failed rows.",
                len(failure_details),
            )

            for failure in failure_details:
                logger.error(
                    "Failure detail | ExcelRow=%s | NTSR=%s | "
                    "ErrorType=%s | Reason=%s | Context=%s",
                    failure["excel_row"],
                    failure["ntsr_no"],
                    failure["error_type"],
                    failure["reason"],
                    failure["row_context"],
                )

        logger.info(
            "Report file=%s",
            os.path.abspath(REPORT_FILE),
        )
        logger.info(
            "Log file=%s",
            os.path.abspath(LOG_FILE),
        )
        logger.info("IMPORT FINISHED")
        logger.info("=" * 80)

        return result

    except Exception as e:
        db.session.rollback()

        total_duration = round(
            perf_counter() - start_timer,
            3,
        )

        logger.exception(
            "IMPORT ABORTED | Source=%s | Sheet=%s | "
            "ErrorType=%s | Error=%s | Duration=%ss",
            source_name,
            sheet_name,
            type(e).__name__,
            get_exception_message(e),
            total_duration,
        )

        raise
    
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
        print("=" * 80)
        print("Import completed")
        print(f"Total      : {res['total_rows']}")
        print(f"Processed  : {res['processed_rows']}")
        print(f"Success    : {res['success']}")
        print(f"Updated    : {res['updated']}")
        print(f"Skipped    : {res['skipped']}")
        print(f"Failed     : {res['failed']}")
        print(f"Dry Run    : {res['dry_run']}")
        print(f"Duration   : {res['duration_seconds']} seconds")
        print(f"Report File: {res['report_file']}")
        print(f"Log File   : {res['log_file']}")

        if res["failure_summary"]:
            print("-" * 80)
            print("Failure Summary:")

            for error_type, count in res["failure_summary"].items():
                print(f"  {error_type}: {count}")

        if res["failures"]:
            print("-" * 80)
            print("Failed Rows:")

            for failure in res["failures"]:
                print(
                    f"  Excel Row={failure['excel_row']} | "
                    f"NTSR={failure['ntsr_no']} | "
                    f"Type={failure['error_type']} | "
                    f"Reason={failure['reason']}"
                )

        print("=" * 80)

if __name__ == "__main__":
    main()