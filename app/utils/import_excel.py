import os
import re
import argparse
import logging
from datetime import datetime
from io import BytesIO

import pandas as pd
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Request, User, CustomField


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

LOG_FILE = os.path.join(
    LOG_DIR,
    f"import_excel_{RUN_ID}.log"
)

REPORT_FILE = os.path.join(
    REPORT_DIR,
    f"import_result_{RUN_ID}.xlsx"
)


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
    """
    清理 Excel cell:
    - NaN -> None
    - 去除前後空白
    - 空字串 -> None
    """
    if pd.isna(val):
        return None

    val = str(val).strip()

    if val in ["", "nan", "NaN", "None", "NULL", "null"]:
        return None

    return val


def safe_text(val, default="NA"):
    """
    一般文字欄位 fallback。
    """
    return clean(val) or default


def yesno(val, default="N"):
    """
    將 Excel 的 Y/N 欄位轉成 DB 使用的 Y / N。
    """
    v = clean(val)

    if not v:
        return default

    v_upper = v.upper().strip()

    if v_upper in ["Y", "YES", "TRUE", "1", "是", "有", "√"]:
        return "Y"

    if v_upper in ["N", "NO", "FALSE", "0", "否", "無"]:
        return "N"

    return default


def parse_date(val):
    """
    將 Excel 日期轉成 Python date。
    若無法解析，回傳 None。
    """
    try:
        if pd.isna(val):
            return None

        v = clean(val)

        if not v:
            return None

        if str(v).upper().strip() in [
            "NA",
            "N/A",
            "TBD",
            "NOT RELEASED",
            "-",
            "NONE",
            "NULL",
            "已開PR",
            "未開PR",
        ]:
            return None

        return pd.to_datetime(v, errors="raise").date()

    except Exception:
        return None


def parse_planned_pr_date(val):
    """
    專門處理 planned_pr_date。

    若 Excel 值是已開PR，轉成 2025-12-31。
    若正常日期，轉成 date。
    """
    v = clean(val)

    if not v:
        return None

    normalized = (
        v.replace("\r", "")
         .replace("\n", "")
         .replace("\t", "")
         .strip()
    )

    if "已開PR" in normalized:
        return datetime(2025, 12, 31).date()

    return parse_date(v)


def normalize_header(col):
    """
    將 Excel header 統一格式。
    """
    if col is None:
        return ""

    s = str(col)
    s = s.replace("\n", " ")
    s = s.replace("\r", " ")
    s = re.sub(r"\s+", " ", s).strip()

    return s


def normalize_key(col):
    """
    轉成較容易比對的 key。
    """
    s = normalize_header(col).lower()
    s = s.replace(" ", "")
    s = s.replace("_", "")
    s = s.replace("-", "")
    s = s.replace("/", "")
    s = s.replace(".", "")
    s = s.replace("(", "")
    s = s.replace(")", "")
    s = s.replace("[", "")
    s = s.replace("]", "")
    return s


def get_by_key(row, col_map, key):
    """
    用標準 key 從 row 取值。
    找不到欄位就回傳 None。
    """
    col = col_map.get(key)

    if not col:
        return None

    return row.get(col)


def set_if_has(obj, attr_name, value):
    """
    若 model 有此欄位才設定，避免欄位尚未建立時直接 AttributeError。
    """
    if hasattr(obj, attr_name):
        setattr(obj, attr_name, value)


# =========================
# Normalize Values
# =========================

def normalize_pgp(val):
    """
    將 Excel 的 PGP / N-PGP 轉成 DB 可接受值。
    """
    v = clean(val)

    if not v:
        return None

    v = (
        v.upper()
         .replace(" ", "")
         .replace("–", "-")
         .replace("—", "-")
         .replace("－", "-")
         .replace("‐", "-")
    )

    if v == "PGP":
        return "PGP"

    if v in [
        "N-PGP",
        "NPGP",
        "NON-PGP",
        "NONPGP",
    ]:
        return "N-PGP"

    return None


def normalize_pgp_product_module(pgp_val, product_val, module_val):
    """
    PGP / N-PGP 對應 Product Project / Module 的邏輯。

    N-PGP:
        product_project = N-PGP
        module = N-PGP

    PGP:
        product_project / module 讀 Excel 原值，空白給 NA
    """
    pgp_type_value = normalize_pgp(pgp_val)

    if pgp_type_value == "N-PGP":
        return "N-PGP", "N-PGP", "N-PGP"

    if pgp_type_value == "PGP":
        return (
            "PGP",
            safe_text(product_val, default="NA"),
            safe_text(module_val, default="NA"),
        )

    return (
        "PGP",
        safe_text(product_val, default="NA"),
        safe_text(module_val, default="NA"),
    )


def normalize_cp_result(val):
    """
    轉成新版 DB 接受的 CP result:

    - " -- "
    - "Requires action"
    - "Passed"
    - "Cancel"
    """
    v = clean(val)

    if not v:
        return " -- "

    v_upper = v.upper().strip()

    if v_upper in [
        "NA",
        "N/A",
        "-",
        "TBD",
        "NONE",
        "NULL",
        "NOT RELEASED",
        "PENDING",
        "--",
        " -- ",
    ]:
        return " -- "

    if "已開PR" in v:
        return "Passed"

    if "未開PR" in v:
        return " -- "

    if v_upper in [
        "PASS",
        "PASSED",
        "APPROVE",
        "APPROVED",
        "YES",
        "Y",
        "通過",
    ]:
        return "Passed"

    if v_upper in [
        "REQUIRES ACTION",
        "REQUIRE ACTION",
        "ACTION REQUIRED",
        "ACTION_REQUIRED",
        "ACTION-REQUIRED",
        "REQUIRED ACTION",
        "FAIL",
        "FAILED",
        "NG",
        "不通過",
    ]:
        return "Requires action"

    if v_upper in [
        "CANCEL",
        "CANCELLED",
        "CANCELED",
        "取消",
    ]:
        return "Cancel"

    return " -- "


def normalize_pr_status(val):
    """
    PR status 統一成 未開PR / 已開PR。
    """
    v = clean(val)

    if not v:
        return "未開PR"

    if "未開PR" in v:
        return "未開PR"

    if "已開PR" in v:
        return "已開PR"

    return "未開PR"


def calculate_safety_risk(values):
    """
    只要任一 safety option 為 Y，safety_risk 就是 Y。
    """
    return "Y" if any(v == "Y" for v in values) else "N"


# =========================
# Column Mapping
# =========================

def build_column_map(columns):
    """
    支援系統 export 的 EHS History 格式，以及舊 Excel 欄位。
    """
    col_map = {}

    for col in columns:
        header = normalize_header(col)
        header_upper = header.strip().upper()
        key = header.lower()
        compact = normalize_key(col)

        # =========================
        # Basic / Export Format
        # =========================
        if compact == "id":
            col_map["id"] = col

        elif compact in ["ntsrno", "ntsrno案號"]:
            col_map["ntsr_no"] = col

        elif compact in ["applicant", "申請人"]:
            col_map["applicant"] = col

        elif compact == "applicantid":
            col_map["applicant_id"] = col

        elif compact in ["pgptype", "pgpnpgp", "pgpnpgptype"]:
            col_map["pgp_type"] = col

        elif compact in ["productproject", "productproject專案"]:
            col_map["product_project"] = col

        elif compact == "module":
            col_map["module"] = col

        elif compact in ["partno", "partno12nc"]:
            col_map["part_no"] = col

        elif compact in [
            "partdescription",
            "partdescriptionpartname",
            "partname",
        ]:
            col_map["part_description"] = col

        elif compact == "coordinator":
            col_map["coordinator"] = col

        elif compact in ["prissuer", "prissuername"]:
            col_map["pr_issuer"] = col

        elif compact in [
            "deptofprissuer",
            "deptprissuer",
            "prissuerdept",
        ]:
            col_map["pr_issuer_dept"] = col

        elif compact in ["ntsrregisterdate", "registerdate"]:
            col_map["ntsr_register_date"] = col

        elif compact == "createdat":
            col_map["created_at"] = col

        # =========================
        # Safety Risk
        # =========================
        elif compact == "electrical":
            col_map["electrical"] = col

        elif compact == "ionizingradiation":
            col_map["ionizing_radiation"] = col

        elif compact == "laser":
            col_map["laser"] = col

        elif compact == "lifting":
            col_map["lifting"] = col

        elif compact == "chemicalgas":
            col_map["chemical_gas"] = col

        elif compact == "thermal":
            col_map["thermal"] = col

        elif compact == "ergonomics":
            col_map["ergonomics"] = col

        elif compact == "mechanical":
            col_map["mechanical"] = col

        elif compact in ["workhightool", "workathightool"]:
            col_map["work_high_tool"] = col

        elif compact == "safetyrisk":
            col_map["safety_risk"] = col

        # =========================
        # Safety Information
        # =========================
        elif compact == "safetycertified":
            col_map["safety_certified"] = col

        elif compact == "safetycertification":
            col_map["safety_certification"] = col

        elif compact in [
            "functiondescription",
            "功能運作說明",
        ]:
            col_map["function_description"] = col

        # =========================
        # Status / Owner
        # =========================
        elif compact == "rstatus":
            col_map["r_status"] = col

        elif compact in ["workcenter", "location", "locationworkcenter"]:
            col_map["work_center"] = col

        elif compact == "areaowner":
            col_map["area_owner"] = col

        elif compact == "tooluser":
            col_map["tool_user"] = col

        elif compact == "prstatus":
            col_map["pr_status"] = col

        # =========================
        # Planned Dates
        # =========================
        elif compact in ["plannedprdate", "預計開立pr日期"]:
            col_map["planned_pr_date"] = col

        elif compact in ["plannedentrydate", "預計入廠日期"]:
            col_map["planned_entry_date"] = col

        # =========================
        # CP-1 / CP Minus 1
        # CP-1 一定要在 CP1 前面判斷
        # =========================
        elif header_upper in [
            "CP-1",
            "CP-1 RESULT",
            "CP-1 PRE-SCREEN",
            "CP-1 PRE-SCREEN RESULT",
        ]:
            col_map["cp_minus1_result"] = col

        elif header_upper in [
            "CP-1 REVIEWER",
            "CP-1 REVIEWER ID",
            "CP-1 PRE-SCREEN REVIEWER",
        ]:
            col_map["cp_minus1_reviewer"] = col

        elif header_upper in [
            "CP-1 DATE",
            "CP-1 RESULT DATE",
            "CP-1 PRE-SCREEN DATE",
        ]:
            col_map["cp_minus1_date"] = col

        elif header_upper in [
            "CP-1 NOTES",
            "CP-1 REVIEW NOTES",
            "CP-1 PRE-SCREEN NOTES",
        ]:
            col_map["cp_minus1_notes"] = col

        # =========================
        # CP0
        # =========================
        elif header_upper in ["CP0", "CP0 RESULT"]:
            col_map["cp0_result"] = col

        elif header_upper in ["CP0 REVIEWER", "CP0 REVIEWER ID"]:
            col_map["cp0_reviewer"] = col

        elif header_upper in ["CP0 DATE", "CP0 RESULT DATE"]:
            col_map["cp0_date"] = col

        elif header_upper in ["CP0 NOTES", "CP0 REVIEW NOTES"]:
            col_map["cp0_notes"] = col

        # =========================
        # CP1
        # =========================
        elif header_upper in ["CP1", "CP1 RESULT"]:
            col_map["cp1_result"] = col

        elif header_upper in ["CP1 REVIEWER", "CP1 REVIEWER ID"]:
            col_map["cp1_reviewer"] = col

        elif header_upper in ["CP1 DATE", "CP1 RESULT DATE"]:
            col_map["cp1_date"] = col

        elif header_upper in ["CP1 NOTES", "CP1 REVIEW NOTES"]:
            col_map["cp1_notes"] = col

        # =========================
        # CP2
        # =========================
        elif header_upper in ["CP2", "CP2 RESULT"]:
            col_map["cp2_result"] = col

        elif header_upper in ["CP2 REVIEWER", "CP2 REVIEWER ID"]:
            col_map["cp2_reviewer"] = col

        elif header_upper in ["CP2 DATE", "CP2 RESULT DATE"]:
            col_map["cp2_date"] = col

        elif header_upper in ["CP2 NOTES", "CP2 REVIEW NOTES"]:
            col_map["cp2_notes"] = col

        # =========================
        # CP3
        # =========================
        elif header_upper in ["CP3", "CP3 RESULT"]:
            col_map["cp3_result"] = col

        elif header_upper in ["CP3 REVIEWER", "CP3 REVIEWER ID"]:
            col_map["cp3_reviewer"] = col

        elif header_upper in ["CP3 DATE", "CP3 RESULT DATE"]:
            col_map["cp3_date"] = col

        elif header_upper in ["CP3 NOTES", "CP3 REVIEW NOTES"]:
            col_map["cp3_notes"] = col

        # =========================
        # Addition Fields
        # =========================
        elif compact.startswith("addition"):
            for i in range(11):
                if compact == f"addition{i}":
                    col_map[f"addition{i}"] = col

        # =========================
        # Old Excel compatible CP headers
        # =========================
        elif key.startswith("cp1_ehs reviewer"):
            col_map["cp1_reviewer"] = col

        elif key.startswith("cp1_[result]"):
            col_map["cp1_result"] = col

        elif key.startswith("cp1_[result date]"):
            col_map["cp1_date"] = col

        elif key.startswith("cp1_[review history]"):
            col_map["cp1_notes"] = col

        elif key.startswith("cp2_ehs review host"):
            col_map["cp2_reviewer"] = col

        elif key.startswith("cp2_[result]"):
            col_map["cp2_result"] = col

        elif key.startswith("cp2_[result date]"):
            col_map["cp2_date"] = col

        elif key.startswith("cp2_[review history]"):
            col_map["cp2_notes"] = col

        elif (
            key.startswith("cp3_registered")
            or key.startswith("cp3 registered")
            or compact == "cp3registereddate"
        ):
            col_map["cp3_registered_date"] = col

    return col_map


# =========================
# Custom Field Helper
# =========================

def get_or_create_custom_fields(req):
    """
    取得或建立 custom_fields row。
    這個 function 應該在 req 已經 flush、有 req.id 之後呼叫。
    """
    if not req.id:
        raise RuntimeError("Request must be flushed before creating custom fields.")

    custom = CustomField.query.filter_by(request_id=req.id).first()

    if custom:
        return custom

    custom = CustomField(request_id=req.id)
    db.session.add(custom)

    return custom


def apply_custom_fields(req, row, col_map):
    """
    寫入 Addition0 ~ Addition10。
    """
    has_any_addition = any(
        f"addition{i}" in col_map
        for i in range(11)
    )

    if not has_any_addition:
        return

    custom = get_or_create_custom_fields(req)

    for i in range(11):
        key = f"addition{i}"
        value = clean(get_by_key(row, col_map, key))

        if hasattr(custom, key):
            setattr(custom, key, value)


# =========================
# Apply Row Data
# =========================

def apply_row_to_request(req, row, col_map, default_user):
    """
    將一列 Excel row 寫入 Request instance。
    注意：Custom Fields 不在這裡寫入，避免與 DB trigger 衝突。
    """

    # =========================
    # Safety values
    # =========================
    electrical_value = yesno(get_by_key(row, col_map, "electrical"), default="N")
    ionizing_radiation_value = yesno(get_by_key(row, col_map, "ionizing_radiation"), default="N")
    laser_value = yesno(get_by_key(row, col_map, "laser"), default="N")
    lifting_value = yesno(get_by_key(row, col_map, "lifting"), default="N")
    chemical_gas_value = yesno(get_by_key(row, col_map, "chemical_gas"), default="N")
    thermal_value = yesno(get_by_key(row, col_map, "thermal"), default="N")
    ergonomics_value = yesno(get_by_key(row, col_map, "ergonomics"), default="N")
    mechanical_value = yesno(get_by_key(row, col_map, "mechanical"), default="N")
    work_high_tool_value = yesno(get_by_key(row, col_map, "work_high_tool"), default="N")

    safety_values = [
        electrical_value,
        ionizing_radiation_value,
        laser_value,
        lifting_value,
        chemical_gas_value,
        thermal_value,
        ergonomics_value,
        mechanical_value,
        work_high_tool_value,
    ]

    safety_risk_from_items = calculate_safety_risk(safety_values)
    safety_risk_from_excel = yesno(
        get_by_key(row, col_map, "safety_risk"),
        default=None
    )

    safety_risk_value = safety_risk_from_excel or safety_risk_from_items

    # =========================
    # PGP / Product / Module
    # =========================
    raw_pgp_type = get_by_key(row, col_map, "pgp_type")
    raw_product_project = get_by_key(row, col_map, "product_project")
    raw_module = get_by_key(row, col_map, "module")

    pgp_type_value, product_project_value, module_value = normalize_pgp_product_module(
        raw_pgp_type,
        raw_product_project,
        raw_module
    )

    # =========================
    # Basic Info
    # =========================
    req.applicant_id = getattr(req, "applicant_id", None) or default_user.id

    req.pgp_type = pgp_type_value
    req.product_project = product_project_value
    req.module = module_value

    req.part_no = safe_text(get_by_key(row, col_map, "part_no"), default="NA")
    req.part_description = safe_text(get_by_key(row, col_map, "part_description"), default="NA")

    req.coordinator = safe_text(get_by_key(row, col_map, "coordinator"), default="NA")
    req.pr_issuer = safe_text(get_by_key(row, col_map, "pr_issuer"), default="NA")
    req.pr_issuer_dept = safe_text(get_by_key(row, col_map, "pr_issuer_dept"), default="NA")

    req.ntsr_register_date = (
        parse_date(get_by_key(row, col_map, "ntsr_register_date"))
        or datetime.today().date()
    )

    # =========================
    # Safety Risk
    # =========================
    req.electrical = electrical_value
    req.ionizing_radiation = ionizing_radiation_value
    req.laser = laser_value
    req.lifting = lifting_value
    req.chemical_gas = chemical_gas_value
    req.thermal = thermal_value
    req.ergonomics = ergonomics_value
    req.mechanical = mechanical_value
    req.work_high_tool = work_high_tool_value
    req.safety_risk = safety_risk_value

    # =========================
    # Safety Info
    # =========================
    req.safety_certified = yesno(
        get_by_key(row, col_map, "safety_certified"),
        default="N"
    )

    req.safety_certification = safe_text(
        get_by_key(row, col_map, "safety_certification"),
        default="NA"
    )

    req.function_description = safe_text(
        get_by_key(row, col_map, "function_description"),
        default="NA"
    )

    # =========================
    # Status / Owner
    # =========================
    req.r_status = safe_text(
        get_by_key(row, col_map, "r_status"),
        default="NA"
    )

    req.work_center = safe_text(
        get_by_key(row, col_map, "work_center"),
        default="NA"
    )

    req.area_owner = safe_text(
        get_by_key(row, col_map, "area_owner"),
        default="NA"
    )

    req.tool_user = safe_text(
        get_by_key(row, col_map, "tool_user"),
        default="NA"
    )

    req.pr_status = normalize_pr_status(
        get_by_key(row, col_map, "pr_status")
    )

    req.planned_pr_date = (
        parse_planned_pr_date(get_by_key(row, col_map, "planned_pr_date"))
        or datetime(2099, 12, 31).date()
    )

    req.planned_entry_date = (
        parse_date(get_by_key(row, col_map, "planned_entry_date"))
        or datetime(2099, 12, 31).date()
    )

    # =========================
    # CP-1
    # =========================
    set_if_has(
        req,
        "cp_minus1_reviewer",
        safe_text(get_by_key(row, col_map, "cp_minus1_reviewer"), default=None)
    )

    req.cp_minus1_result = normalize_cp_result(
        get_by_key(row, col_map, "cp_minus1_result")
    )

    req.cp_minus1_date = parse_date(
        get_by_key(row, col_map, "cp_minus1_date")
    )

    req.cp_minus1_notes = clean(
        get_by_key(row, col_map, "cp_minus1_notes")
    )

    # =========================
    # CP0
    # =========================
    set_if_has(
        req,
        "cp0_reviewer",
        safe_text(get_by_key(row, col_map, "cp0_reviewer"), default=None)
    )

    req.cp0_result = normalize_cp_result(
        get_by_key(row, col_map, "cp0_result")
    )

    req.cp0_date = parse_date(
        get_by_key(row, col_map, "cp0_date")
    )

    req.cp0_notes = clean(
        get_by_key(row, col_map, "cp0_notes")
    )

    # =========================
    # CP1
    # =========================
    set_if_has(
        req,
        "cp1_reviewer",
        safe_text(get_by_key(row, col_map, "cp1_reviewer"), default=None)
    )

    req.cp1_result = normalize_cp_result(
        get_by_key(row, col_map, "cp1_result")
    )

    req.cp1_date = parse_date(
        get_by_key(row, col_map, "cp1_date")
    )

    req.cp1_notes = clean(
        get_by_key(row, col_map, "cp1_notes")
    )

    # =========================
    # CP2
    # =========================
    set_if_has(
        req,
        "cp2_reviewer",
        safe_text(get_by_key(row, col_map, "cp2_reviewer"), default=None)
    )

    req.cp2_result = normalize_cp_result(
        get_by_key(row, col_map, "cp2_result")
    )

    req.cp2_date = parse_date(
        get_by_key(row, col_map, "cp2_date")
    )

    req.cp2_notes = clean(
        get_by_key(row, col_map, "cp2_notes")
    )

    # =========================
    # CP3
    # =========================
    set_if_has(
        req,
        "cp3_reviewer",
        safe_text(get_by_key(row, col_map, "cp3_reviewer"), default=None)
    )

    cp3_registered_date = get_by_key(row, col_map, "cp3_registered_date")

    if cp3_registered_date:
        req.cp3_result = "Passed"
        req.cp3_date = parse_date(cp3_registered_date)
    else:
        req.cp3_result = normalize_cp_result(
            get_by_key(row, col_map, "cp3_result")
        )

        req.cp3_date = parse_date(
            get_by_key(row, col_map, "cp3_date")
        )

    req.cp3_notes = clean(
        get_by_key(row, col_map, "cp3_notes")
    )

    return req


# =========================
# CLI
# =========================

def parse_args():
    parser = argparse.ArgumentParser(
        description="Import NTSR Excel into database."
    )

    parser.add_argument(
        "-f",
        "--file",
        default=DEFAULT_EXCEL_PATH,
        help="Excel file path."
    )

    parser.add_argument(
        "-s",
        "--sheet",
        default=DEFAULT_SHEET_NAME,
        help="Excel sheet name. Default: EHS History."
    )

    parser.add_argument(
        "--update-existing",
        action="store_true",
        help="Update existing requests by NTSR No."
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview import without writing database."
    )

    return parser.parse_args()

def import_excel_file(
    excel_file,
    sheet_name=DEFAULT_SHEET_NAME,
    update_existing=True,
    dry_run=False,
):
    """
    給 Flask route 呼叫的 Excel import function。

    ehs_routes.py 會呼叫：
        import_excel_file(
            excel_file=file,
            sheet_name="EHS History",
            update_existing=True
        )

    回傳：
        {
            "success": int,
            "updated": int,
            "skipped": int,
            "failed": int,
            "report_file": str
        }
    """

    report_rows = []

    # =========================
    # Read Excel
    # =========================
    if hasattr(excel_file, "read"):
        file_bytes = BytesIO(excel_file.read())

        try:
            excel_file.seek(0)
        except Exception:
            pass

        df = pd.read_excel(
            file_bytes,
            sheet_name=sheet_name if sheet_name else 0,
            engine="openpyxl"
        )
    else:
        if not os.path.exists(excel_file):
            raise FileNotFoundError(f"Excel file not found: {excel_file}")

        df = pd.read_excel(
            excel_file,
            sheet_name=sheet_name if sheet_name else 0,
            engine="openpyxl"
        )

    first_col = normalize_header(df.columns[0]) if len(df.columns) else ""

    if first_col.lower() in ["項目", "item", "no", "no."]:
        df = df.iloc[:, 1:].copy()

    col_map = build_column_map(df.columns)

    logger.info("===== START WEB IMPORT =====")
    logger.info(f"Sheet name: {sheet_name or '[first sheet]'}")
    logger.info(f"Update existing: {update_existing}")
    logger.info(f"Dry run: {dry_run}")
    logger.info(
        f"Excel columns normalized: "
        f"{[normalize_header(c) for c in df.columns]}"
    )
    logger.info(f"Column map: {col_map}")

    default_user = (
        User.query.filter_by(username="user").first()
        or User.query.first()
    )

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
            logger.warning(f"Row {excel_row} | SKIPPED | Empty NTSR No.")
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
                logger.warning(
                    f"Row {excel_row} | SKIPPED | Duplicate {ntsr_no}"
                )
                continue

            if existing:
                req = existing
                action = "UPDATED"
            else:
                req = Request(
                    ntsr_no=ntsr_no,
                    applicant_id=default_user.id,
                )
                action = "SUCCESS"
                db.session.add(req)

            apply_row_to_request(
                req=req,
                row=row,
                col_map=col_map,
                default_user=default_user,
            )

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
                "Reason": "成功處理",
                "Action Needed": "不需處理",
            })

            report_rows.append(report)

            logger.info(
                f"Row {excel_row} | {action} | {ntsr_no}"
            )

        except IntegrityError as e:
            db.session.rollback()
            failed += 1

            report.update({
                "Import Status": "FAILED",
                "Reason": f"資料庫限制錯誤 ({e.orig})",
                "Action Needed": "請補齊必要欄位或聯絡 IT",
            })
            report_rows.append(report)

            logger.error(
                f"Row {excel_row} | FAILED | {ntsr_no} | "
                f"IntegrityError: {e.orig}"
            )

        except Exception as e:
            db.session.rollback()
            failed += 1

            report.update({
                "Import Status": "FAILED",
                "Reason": str(e),
                "Action Needed": "請聯絡 IT",
            })
            report_rows.append(report)

            logger.error(
                f"Row {excel_row} | FAILED | {ntsr_no} | Error: {e}"
            )

    report_df = pd.DataFrame(report_rows)

    report_df.to_excel(
        REPORT_FILE,
        index=False,
        engine="openpyxl"
    )

    logger.info("===== WEB IMPORT FINISHED =====")
    logger.info(f"SUCCESS: {success}")
    logger.info(f"UPDATED: {updated}")
    logger.info(f"SKIPPED: {skipped}")
    logger.info(f"FAILED : {failed}")
    logger.info(f"Report file: {REPORT_FILE}")

    return {
        "success": success,
        "updated": updated,
        "skipped": skipped,
        "failed": failed,
        "report_file": REPORT_FILE,
    }
# =========================
# Main
# =========================

def main():
    from app import create_app
    args = parse_args()

    excel_path = args.file
    sheet_name = args.sheet

    app = create_app()

    report_rows = []

    with app.app_context():
        logger.info("===== START IMPORT =====")
        logger.info(f"Excel file: {excel_path}")
        logger.info(f"Sheet name: {sheet_name or '[first sheet]'}")
        logger.info(f"Update existing: {args.update_existing}")
        logger.info(f"Dry run: {args.dry_run}")

        if not os.path.exists(excel_path):
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        df = pd.read_excel(
            excel_path,
            sheet_name=sheet_name if sheet_name else 0,
            engine="openpyxl"
        )

        first_col = normalize_header(df.columns[0]) if len(df.columns) else ""

        if first_col.lower() in ["項目", "item", "no", "no."]:
            df = df.iloc[:, 1:].copy()

        col_map = build_column_map(df.columns)

        logger.info(
            f"Excel columns normalized: "
            f"{[normalize_header(c) for c in df.columns]}"
        )
        logger.info(f"Column map: {col_map}")

        default_user = (
            User.query.filter_by(username="user").first()
            or User.query.first()
        )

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
                logger.warning(f"Row {excel_row} | SKIPPED | Empty NTSR No.")
                continue

            try:
                existing = Request.query.filter_by(ntsr_no=ntsr_no).first()

                if existing and not args.update_existing:
                    skipped += 1
                    report.update({
                        "Import Status": "SKIPPED",
                        "Reason": "系統已有此 NTSR",
                        "Action Needed": "如需覆蓋請加 --update-existing",
                    })
                    report_rows.append(report)
                    logger.warning(
                        f"Row {excel_row} | SKIPPED | Duplicate {ntsr_no}"
                    )
                    continue

                if existing:
                    req = existing
                    action = "UPDATED"
                else:
                    req = Request(
                        ntsr_no=ntsr_no,
                        applicant_id=default_user.id,
                    )
                    action = "SUCCESS"
                    db.session.add(req)

                apply_row_to_request(
                    req=req,
                    row=row,
                    col_map=col_map,
                    default_user=default_user,
                )

                # 先 flush，讓新 request 取得 id，也讓 DB trigger 有機會建立 custom_fields
                db.session.flush()

                # 這裡才寫 custom_fields，避免跟 trigger 衝突
                apply_custom_fields(req, row, col_map)

                if args.dry_run:
                    db.session.rollback()
                else:
                    db.session.commit()

                if action == "UPDATED":
                    updated += 1
                else:
                    success += 1

                report.update({
                    "Import Status": action if not args.dry_run else f"DRY-RUN {action}",
                    "Reason": "成功處理",
                    "Action Needed": "不需處理",
                })

                report_rows.append(report)

                logger.info(
                    f"Row {excel_row} | {action} | {ntsr_no}"
                )

            except IntegrityError as e:
                db.session.rollback()
                failed += 1

                report.update({
                    "Import Status": "FAILED",
                    "Reason": f"資料庫限制錯誤 ({e.orig})",
                    "Action Needed": "請補齊必要欄位或聯絡 IT",
                })
                report_rows.append(report)

                logger.error(
                    f"Row {excel_row} | FAILED | {ntsr_no} | "
                    f"IntegrityError: {e.orig}"
                )

            except Exception as e:
                db.session.rollback()
                failed += 1

                report.update({
                    "Import Status": "FAILED",
                    "Reason": str(e),
                    "Action Needed": "請聯絡 IT",
                })
                report_rows.append(report)

                logger.error(
                    f"Row {excel_row} | FAILED | {ntsr_no} | Error: {e}"
                )

        report_df = pd.DataFrame(report_rows)

        report_df.to_excel(
            REPORT_FILE,
            index=False,
            engine="openpyxl"
        )

        logger.info("===== IMPORT FINISHED =====")
        logger.info(f"SUCCESS: {success}")
        logger.info(f"UPDATED: {updated}")
        logger.info(f"SKIPPED: {skipped}")
        logger.info(f"FAILED : {failed}")
        logger.info(f"Report file: {REPORT_FILE}")

        print("✅ Import finished")
        print(f"✅ Success   : {success}")
        print(f"🔁 Updated   : {updated}")
        print(f"⚠️ Skipped   : {skipped}")
        print(f"❌ Failed    : {failed}")
        print(f"📄 Log file  : {LOG_FILE}")
        print(f"📊 Report XLS: {REPORT_FILE}")

        if args.dry_run:
            print("🧪 Dry run mode: database was not changed.")


if __name__ == "__main__":
    main()