import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash


# =========================
# Default DB Path
# =========================

BASE_DIR = Path(__file__).resolve().parent.parent

INSTANCE_DIR = BASE_DIR / "instance"
INSTANCE_DIR.mkdir(exist_ok=True)

DB_PATH = INSTANCE_DIR / "ntsr.db"


# =========================
# Safety Setting
# =========================
# 預設一定要 False，避免誤刪正式資料。
RESET_DB = False

# =========================
# Public Init Function
# =========================
def init_sqlite_db(db_path=None, reset_db=False):
    """
    初始化 SQLite DB。

    reset_db=False:
        安全模式。
        只建立不存在的 table / trigger / index。
        不會刪除正式資料。

    reset_db=True:
        危險模式。
        會 drop table 重建。
        只建議開發手動使用。
    """

    db_path = Path(db_path or DB_PATH)

    conn = get_connection(db_path)

    try:
        if reset_db:
            print("WARNING: reset_db=True, existing database objects will be dropped.")
            drop_objects(conn)

        create_tables(conn)
        create_triggers(conn)
        create_indexes(conn)
        seed_users(conn)
        seed_master_data(conn)
        verify_seed_data(conn)

        print("\nSQLite database initialized successfully.")
        print("DB:", db_path)

    finally:
        conn.close()

# =========================
# Common
# =========================
def get_connection(db_path=None):
    db_path = Path(db_path or DB_PATH)

    db_path.parent.mkdir(exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    return conn


def drop_objects(conn):
    cursor = conn.cursor()

    cursor.execute("PRAGMA foreign_keys = OFF;")

    # Triggers
    cursor.execute("DROP TRIGGER IF EXISTS trg_set_ntsr_no_after_insert;")
    cursor.execute("DROP TRIGGER IF EXISTS trg_update_safety_risk_after_insert;")
    cursor.execute("DROP TRIGGER IF EXISTS trg_update_safety_risk_after_update;")


    # Indexes
    cursor.execute("DROP INDEX IF EXISTS idx_requests_applicant;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_ntsr_no;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_created_at;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_pgp_type;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_product_project;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_module;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_tool_user;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_cp_minus1_result;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_cp0_result;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_cp1_result;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_cp2_result;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_cp3_result;")
    cursor.execute("DROP INDEX IF EXISTS idx_requests_intake_result;")


    # Tables
    cursor.execute("DROP TABLE IF EXISTS custom_field_definitions;")

    cursor.execute("DROP TABLE IF EXISTS requests;")
    cursor.execute("DROP TABLE IF EXISTS ntsr_monthly_seq;")

    cursor.execute("DROP TABLE IF EXISTS pgp_types;")
    cursor.execute("DROP TABLE IF EXISTS product_projects;")
    cursor.execute("DROP TABLE IF EXISTS modules;")

    cursor.execute("DROP TABLE IF EXISTS users;")

    cursor.execute("DROP TABLE IF EXISTS dynamic_form_fields;")

    cursor.execute("PRAGMA foreign_keys = ON;")

    conn.commit()


# =========================
# Create Tables
# =========================
def create_tables(conn):
    cursor = conn.cursor()

    # =========================
    # 1. Users
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,

        role TEXT NOT NULL
            CHECK (role IN ('user', 'ehs', 'tc', 'admin')),

        email TEXT,

        is_active INTEGER NOT NULL DEFAULT 1
            CHECK (is_active IN (0, 1))
    );
    """)

    # =========================
    # 2. PGP Types
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS pgp_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT NOT NULL UNIQUE,

        is_active INTEGER NOT NULL DEFAULT 1
            CHECK (is_active IN (0, 1)),

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # =========================
    # 3. Product / Project
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS product_projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT NOT NULL UNIQUE,

        is_active INTEGER NOT NULL DEFAULT 1
            CHECK (is_active IN (0, 1)),

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # =========================
    # 4. Modules
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS modules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        name TEXT NOT NULL UNIQUE,

        is_active INTEGER NOT NULL DEFAULT 1
            CHECK (is_active IN (0, 1)),

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # =========================
    # 5. Monthly sequence
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ntsr_monthly_seq (
        year_month TEXT PRIMARY KEY,
        seq INTEGER NOT NULL
    );
    """)

    # ========================================================
    # 5. Create Upload Buffer Table
    # ========================================================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS upload_buffer (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ntsr_no TEXT,
        raw_data TEXT NOT NULL,
        error_message TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # ========================================================
    # 6. Insert Default Data (Users & Custom Fields)
    # ========================================================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dynamic_form_fields (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        field_key TEXT NOT NULL UNIQUE,
        label TEXT NOT NULL,
        section TEXT NOT NULL DEFAULT 'Basic Information',
        field_type TEXT NOT NULL DEFAULT 'text',
        options TEXT,
        is_required INTEGER NOT NULL DEFAULT 0,
        display_order INTEGER NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # =========================
    # 6. Requests
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS requests (

        -- =====================
        -- Basic Information
        -- =====================

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        ntsr_no TEXT UNIQUE,
        applicant_id INTEGER NOT NULL,

        pgp_type TEXT NOT NULL
            CHECK (pgp_type IN ('PGP', 'N-PGP', 'NA')),

        product_project TEXT NOT NULL,
        module TEXT NOT NULL,

        part_no TEXT NOT NULL,
        part_description TEXT NOT NULL,

        coordinator TEXT NOT NULL,
        pr_issuer TEXT NOT NULL,
        pr_issuer_dept TEXT NOT NULL,

        ntsr_register_date TEXT NOT NULL,

        -- =====================
        -- Risk Type
        -- =====================

        electrical TEXT NOT NULL DEFAULT 'N'
            CHECK (electrical IN ('Y', 'N', 'NA')),

        ionizing_radiation TEXT NOT NULL DEFAULT 'N'
            CHECK (ionizing_radiation IN ('Y', 'N', 'NA')),

        laser TEXT NOT NULL DEFAULT 'N'
            CHECK (laser IN ('Y', 'N', 'NA')),

        lifting TEXT NOT NULL DEFAULT 'N'
            CHECK (lifting IN ('Y', 'N', 'NA')),

        chemical_gas TEXT NOT NULL DEFAULT 'N'
            CHECK (chemical_gas IN ('Y', 'N', 'NA')),

        thermal TEXT NOT NULL DEFAULT 'N'
            CHECK (thermal IN ('Y', 'N', 'NA')),

        ergonomics TEXT NOT NULL DEFAULT 'N'
            CHECK (ergonomics IN ('Y', 'N', 'NA')),

        mechanical TEXT NOT NULL DEFAULT 'N'
            CHECK (mechanical IN ('Y', 'N', 'NA')),

        work_high_tool TEXT NOT NULL DEFAULT 'N'
            CHECK (work_high_tool IN ('Y', 'N', 'NA')),

        safety_risk TEXT NOT NULL DEFAULT 'N'
            CHECK (safety_risk IN ('Y', 'N', 'NA')),

        -- =====================
        -- Safety Information
        -- =====================

        sra TEXT NOT NULL DEFAULT 'N'
            CHECK (sra IN ('Y', 'N', 'NA')),

        safety_certified TEXT NOT NULL DEFAULT 'N'
            CHECK (safety_certified IN ('Y', 'N', 'NA')),

        safety_certification TEXT NOT NULL,
        function_description TEXT NOT NULL,

        r_status TEXT NOT NULL,
        work_center TEXT NOT NULL,

        area_owner TEXT NOT NULL,

        -- Tool user is independent from users table.
        -- It is stored as text, not a foreign key.
        tool_user TEXT NOT NULL,

        -- =====================
        -- Planned Date
        -- =====================

        pr_status TEXT NOT NULL
            CHECK (pr_status IN ('未開PR', '已開PR', 'NA')),

        planned_pr_date TEXT NOT NULL,
        planned_entry_date TEXT NOT NULL,

        -- =====================
        -- CP-1 Pre-screen
        -- =====================

        cp_minus1_reviewer TEXT,

        cp_minus1_result TEXT DEFAULT ' -- '
            CHECK (
                cp_minus1_result IN (
                    ' -- ',
                    'Requires action',
                    'Passed',
                    'Cancel',
                    'NA'
                )
                OR cp_minus1_result IS NULL
            ),

        cp_minus1_date TEXT,
        cp_minus1_notes TEXT,

        -- =====================
        -- CP0
        -- =====================

        cp0_reviewer TEXT,

        cp0_result TEXT DEFAULT ' -- '
            CHECK (
                cp0_result IN (
                    ' -- ',
                    'Requires action',
                    'Passed',
                    'Cancel',
                    'NA'
                )
                OR cp0_result IS NULL
            ),

        cp0_date TEXT,
        cp0_notes TEXT,

        -- =====================
        -- CP1
        -- =====================

        cp1_reviewer TEXT,

        cp1_result TEXT DEFAULT ' -- '
            CHECK (
                cp1_result IN (
                    ' -- ',
                    'Requires action',
                    'Passed',
                    'Cancel',
                    'NA'
                )
                OR cp1_result IS NULL
            ),

        cp1_date TEXT,
        cp1_notes TEXT,

        -- =====================
        -- CP2
        -- =====================

        cp2_reviewer TEXT,

        cp2_result TEXT DEFAULT ' -- '
            CHECK (
                cp2_result IN (
                    ' -- ',
                    'Requires action',
                    'Passed',
                    'Cancel',
                    'NA'
                )
                OR cp2_result IS NULL
            ),

        cp2_date TEXT,
        cp2_notes TEXT,

        -- =====================
        -- CP3
        -- =====================

        cp3_reviewer TEXT,

        cp3_result TEXT DEFAULT ' -- '
            CHECK (
                cp3_result IN (
                    ' -- ',
                    'Requires action',
                    'Passed',
                    'Cancel',
                    'NA'
                )
                OR cp3_result IS NULL
            ),

        cp3_date TEXT,
        cp3_notes TEXT,

        -- =====================
        -- TC Case Intake
        -- =====================
        intake_result TEXT DEFAULT ' -- '
            CHECK (
                intake_result IN (' -- ', 'Y', 'N')
                OR intake_result IS NULL
            ),

        intake_date TEXT,

        intake_reviewer_id INTEGER
            REFERENCES users(id),

        intake_notes TEXT,

        -- =====================
        -- System
        -- =====================

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        dynamic_data TEXT,

        -- =====================
        -- Foreign Keys
        -- =====================

        FOREIGN KEY (applicant_id) REFERENCES users(id),

        -- =====================
        -- PGP Rule Check
        -- =====================

        CHECK (
            (
                pgp_type = 'N-PGP'
                AND product_project = 'N-PGP'
                AND module = 'N-PGP'
            )
            OR
            (
                pgp_type = 'PGP'
                AND product_project <> 'N-PGP'
                AND module <> 'N-PGP'
            )
        )
    );
    """)


    # =========================
    # 8. Custom Field Definitions
    # =========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS custom_field_definitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        field_key TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        field_type TEXT NOT NULL DEFAULT 'text',
        select_options TEXT,
        is_required INTEGER NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """)

    conn.commit()


# =========================
# Create Triggers
# =========================
def create_triggers(conn):
    cursor = conn.cursor()

    # =========================
    # Auto generate NTSR No.
    # =========================
    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS trg_set_ntsr_no_after_insert
    AFTER INSERT ON requests
    FOR EACH ROW
    WHEN NEW.ntsr_no IS NULL
    BEGIN

        INSERT OR IGNORE INTO ntsr_monthly_seq (
            year_month,
            seq
        )
        VALUES (
            strftime('%Y%m', 'now', 'localtime'),
            0
        );

        UPDATE ntsr_monthly_seq
        SET seq = seq + 1
        WHERE year_month = strftime('%Y%m', 'now', 'localtime');

        UPDATE requests
        SET ntsr_no =
            'NTSR'
            || substr(strftime('%Y', 'now', 'localtime'), 3, 2)
            || strftime('%m', 'now', 'localtime')
            || (
                SELECT printf('%03d', seq)
                FROM ntsr_monthly_seq
                WHERE year_month = strftime('%Y%m', 'now', 'localtime')
            )
        WHERE id = NEW.id;

    END;
    """)

    # =========================
    # Auto calculate safety_risk after insert
    # =========================
    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS trg_update_safety_risk_after_insert
    AFTER INSERT ON requests
    FOR EACH ROW
    BEGIN

        UPDATE requests
        SET safety_risk =
            CASE
                WHEN electrical = 'Y'
                  OR ionizing_radiation = 'Y'
                  OR laser = 'Y'
                  OR lifting = 'Y'
                  OR chemical_gas = 'Y'
                  OR thermal = 'Y'
                  OR ergonomics = 'Y'
                  OR mechanical = 'Y'
                  OR work_high_tool = 'Y'
                THEN 'Y'
                ELSE 'N'
            END
        WHERE id = NEW.id;

    END;
    """)

    # =========================
    # Auto calculate safety_risk after update
    # =========================
    cursor.execute("""
    CREATE TRIGGER IF NOT EXISTS trg_update_safety_risk_after_update
    AFTER UPDATE OF
        electrical,
        ionizing_radiation,
        laser,
        lifting,
        chemical_gas,
        thermal,
        ergonomics,
        mechanical,
        work_high_tool
    ON requests
    FOR EACH ROW
    BEGIN

        UPDATE requests
        SET safety_risk =
            CASE
                WHEN electrical = 'Y'
                  OR ionizing_radiation = 'Y'
                  OR laser = 'Y'
                  OR lifting = 'Y'
                  OR chemical_gas = 'Y'
                  OR thermal = 'Y'
                  OR ergonomics = 'Y'
                  OR mechanical = 'Y'
                  OR work_high_tool = 'Y'
                THEN 'Y'
                ELSE 'N'
            END
        WHERE id = NEW.id;

    END;
    """)


    conn.commit()


# =========================
# Create Indexes
# =========================
def create_indexes(conn):
    cursor = conn.cursor()

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_applicant
    ON requests(applicant_id);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_ntsr_no
    ON requests(ntsr_no);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_created_at
    ON requests(created_at);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_pgp_type
    ON requests(pgp_type);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_product_project
    ON requests(product_project);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_module
    ON requests(module);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_tool_user
    ON requests(tool_user);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_cp_minus1_result
    ON requests(cp_minus1_result);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_cp0_result
    ON requests(cp0_result);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_cp1_result
    ON requests(cp1_result);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_cp2_result
    ON requests(cp2_result);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_cp3_result
    ON requests(cp3_result);
    """)

    cursor.execute("""
    CREATE INDEX IF NOT EXISTS idx_requests_intake_result
    ON requests(intake_result);
    """)


    conn.commit()


# =========================
# Seed Users
# =========================
def seed_users(conn):
    cursor = conn.cursor()

    users = [
        ("user", "user", "Normal User", "user"),
        ("ehs", "ehs", "EHS User", "ehs"),
        ("tc", "tc", "TC User", "tc"),
        ("admin", "admin123", "Admin User", "admin"),
    ]

    for username, raw_password, full_name, role in users:
        exists = cursor.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        if not exists:
            cursor.execute("""
                INSERT INTO users (
                    username,
                    password_hash,
                    full_name,
                    role,
                    email,
                    is_active
                )
                VALUES (?, ?, ?, ?, NULL, 1)
            """, (
                username,
                generate_password_hash(raw_password),
                full_name,
                role
            ))

    conn.commit()


# =========================
# Seed Master Data
# =========================
def seed_master_data(conn):
    cursor = conn.cursor()

    pgp_types = [
        "PGP",
        "N-PGP",
    ]

    product_projects = [
        "N-PGP",
        "eP6 XLE",
        "waze2.0",
        "CP",
        "e-Src",
        "eScan2200",
        "eScan1100",
    ]

    modules = [
        "N-PGP",
        "Column",
        "System",
        "stage",
        "CP",
        "G20",
        "OLnD",
        "EO",
        "e-Soruce",
        "Top System",
    ]

    for name in pgp_types:
        cursor.execute("""
            INSERT OR IGNORE INTO pgp_types (
                name,
                is_active
            )
            VALUES (?, 1)
        """, (name,))

    for name in product_projects:
        cursor.execute("""
            INSERT OR IGNORE INTO product_projects (
                name,
                is_active
            )
            VALUES (?, 1)
        """, (name,))

    for name in modules:
        cursor.execute("""
            INSERT OR IGNORE INTO modules (
                name,
                is_active
            )
            VALUES (?, 1)
        """, (name,))

    conn.commit()


# =========================
# Verify Seed Data
# =========================
def verify_seed_data(conn):
    cursor = conn.cursor()

    pgp_count = cursor.execute(
        "SELECT COUNT(*) AS cnt FROM pgp_types"
    ).fetchone()["cnt"]

    product_count = cursor.execute(
        "SELECT COUNT(*) AS cnt FROM product_projects"
    ).fetchone()["cnt"]

    module_count = cursor.execute(
        "SELECT COUNT(*) AS cnt FROM modules"
    ).fetchone()["cnt"]

    user_count = cursor.execute(
        "SELECT COUNT(*) AS cnt FROM users"
    ).fetchone()["cnt"]

    print("\nSeed verification:")
    print(f" users: {user_count}")
    print(f" pgp_types: {pgp_count}")
    print(f" product_projects: {product_count}")
    print(f" modules: {module_count}")


# =========================
# Main
# =========================
def main():
    conn = get_connection()

    try:
        if RESET_DB:
            print("WARNING: RESET_DB=True, existing tables will be dropped.")
            print("Please make sure instance/ntsr.db has been backed up if needed.")
            drop_objects(conn)

        create_tables(conn)
        create_triggers(conn)
        create_indexes(conn)
        seed_users(conn)
        seed_master_data(conn)
        verify_seed_data(conn)

        print("\nSQLite database initialized successfully.")
        print("DB:", DB_PATH)

        print("\nDefault users:")
        print(" user  / user")
        print(" ehs   / ehs")
        print(" tc    / tc")
        print(" admin / admin123")

        print("\nMaster data seeded:")
        print(" pgp_types")
        print(" product_projects")
        print(" modules")

        print("\nCurrent schema:")
        print(" tool_user is TEXT and independent from users table.")

        print(" CP flow: CP-1, CP0, CP1, CP2, CP3.")
        print(" NTSR No. is generated by SQLite trigger.")

    finally:
        conn.close()



if __name__ == "__main__":
    main()