-- =========================
-- NTSR Approval System
-- SQLite Database Initialization
-- =========================

PRAGMA foreign_keys = OFF;

-- =========================
-- Drop existing objects
-- =========================

DROP TRIGGER IF EXISTS trg_set_ntsr_no_after_insert;
DROP TRIGGER IF EXISTS trg_update_safety_risk_after_insert;
DROP TRIGGER IF EXISTS trg_update_safety_risk_after_update;
DROP TRIGGER IF EXISTS trg_create_custom_fields_after_request_insert;

DROP INDEX IF EXISTS idx_requests_applicant;
DROP INDEX IF EXISTS idx_requests_ntsr_no;
DROP INDEX IF EXISTS idx_requests_created_at;
DROP INDEX IF EXISTS idx_requests_pgp_type;
DROP INDEX IF EXISTS idx_requests_product_project;
DROP INDEX IF EXISTS idx_requests_module;
DROP INDEX IF EXISTS idx_requests_tool_user;
DROP INDEX IF EXISTS idx_requests_cp_minus1_result;
DROP INDEX IF EXISTS idx_requests_cp0_result;
DROP INDEX IF EXISTS idx_requests_cp1_result;
DROP INDEX IF EXISTS idx_requests_cp2_result;
DROP INDEX IF EXISTS idx_requests_cp3_result;
DROP INDEX IF EXISTS idx_custom_fields_request_id;

DROP TABLE IF EXISTS custom_fields;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS ntsr_monthly_seq;

DROP TABLE IF EXISTS pgp_types;
DROP TABLE IF EXISTS product_projects;
DROP TABLE IF EXISTS modules;

DROP TABLE IF EXISTS users;

PRAGMA foreign_keys = ON;

-- =========================
-- 1. Users
-- =========================

CREATE TABLE users (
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

-- =========================
-- 2. Master Data: PGP Types
-- =========================

CREATE TABLE pgp_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- 3. Master Data: Product / Project
-- =========================

CREATE TABLE product_projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- 4. Master Data: Modules
-- =========================

CREATE TABLE modules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL UNIQUE,

    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- 5. Monthly sequence table
-- =========================

CREATE TABLE ntsr_monthly_seq (
    year_month TEXT PRIMARY KEY,
    seq INTEGER NOT NULL
);

-- =========================
-- 6. Requests table
-- =========================

CREATE TABLE requests (

    -- =====================
    -- Basic Information
    -- =====================

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    ntsr_no TEXT UNIQUE,
    applicant_id INTEGER NOT NULL,

    pgp_type TEXT NOT NULL
        CHECK (pgp_type IN ('PGP', 'N-PGP')),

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
        CHECK (electrical IN ('Y', 'N')),

    ionizing_radiation TEXT NOT NULL DEFAULT 'N'
        CHECK (ionizing_radiation IN ('Y', 'N')),

    laser TEXT NOT NULL DEFAULT 'N'
        CHECK (laser IN ('Y', 'N')),

    lifting TEXT NOT NULL DEFAULT 'N'
        CHECK (lifting IN ('Y', 'N')),

    chemical_gas TEXT NOT NULL DEFAULT 'N'
        CHECK (chemical_gas IN ('Y', 'N')),

    thermal TEXT NOT NULL DEFAULT 'N'
        CHECK (thermal IN ('Y', 'N')),

    ergonomics TEXT NOT NULL DEFAULT 'N'
        CHECK (ergonomics IN ('Y', 'N')),

    mechanical TEXT NOT NULL DEFAULT 'N'
        CHECK (mechanical IN ('Y', 'N')),

    work_high_tool TEXT NOT NULL DEFAULT 'N'
        CHECK (work_high_tool IN ('Y', 'N')),

    safety_risk TEXT NOT NULL DEFAULT 'N'
        CHECK (safety_risk IN ('Y', 'N')),

    -- =====================
    -- Safety Information
    -- =====================

    safety_certified TEXT NOT NULL DEFAULT 'N'
        CHECK (safety_certified IN ('Y', 'N')),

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
        CHECK (pr_status IN ('未開PR', '已開PR')),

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
                'Cancel'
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
                'Cancel'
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
                'Cancel'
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
                'Cancel'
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
                'Cancel'
            )
            OR cp3_result IS NULL
        ),

    cp3_date TEXT,
    cp3_notes TEXT,

    -- =====================
    -- System
    -- =====================

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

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

-- =========================
-- 7. Custom Fields
-- Admin reserve fields
-- One row per request
-- =========================

CREATE TABLE custom_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    request_id INTEGER NOT NULL UNIQUE,

    addition0 TEXT,
    addition1 TEXT,
    addition2 TEXT,
    addition3 TEXT,
    addition4 TEXT,
    addition5 TEXT,
    addition6 TEXT,
    addition7 TEXT,
    addition8 TEXT,
    addition9 TEXT,
    addition10 TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT,

    FOREIGN KEY (request_id) REFERENCES requests(id)
);

-- =========================
-- 8. Trigger: Auto generate NTSR number
-- =========================

CREATE TRIGGER trg_set_ntsr_no_after_insert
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

-- =========================
-- 9. Trigger: Auto calculate safety_risk after insert
-- =========================

CREATE TRIGGER trg_update_safety_risk_after_insert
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

-- =========================
-- 10. Trigger: Auto calculate safety_risk after update
-- =========================

CREATE TRIGGER trg_update_safety_risk_after_update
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

-- =========================
-- 11. Trigger: Auto create custom_fields row
-- =========================

CREATE TRIGGER trg_create_custom_fields_after_request_insert
AFTER INSERT ON requests
FOR EACH ROW
BEGIN

    INSERT INTO custom_fields (
        request_id
    )
    VALUES (
        NEW.id
    );

END;

-- =========================
-- 12. Indexes
-- =========================

CREATE INDEX idx_requests_applicant
ON requests(applicant_id);

CREATE INDEX idx_requests_ntsr_no
ON requests(ntsr_no);

CREATE INDEX idx_requests_created_at
ON requests(created_at);

CREATE INDEX idx_requests_pgp_type
ON requests(pgp_type);

CREATE INDEX idx_requests_product_project
ON requests(product_project);

CREATE INDEX idx_requests_module
ON requests(module);

CREATE INDEX idx_requests_tool_user
ON requests(tool_user);

CREATE INDEX idx_requests_cp_minus1_result
ON requests(cp_minus1_result);

CREATE INDEX idx_requests_cp0_result
ON requests(cp0_result);

CREATE INDEX idx_requests_cp1_result
ON requests(cp1_result);

CREATE INDEX idx_requests_cp2_result
ON requests(cp2_result);

CREATE INDEX idx_requests_cp3_result
ON requests(cp3_result);

CREATE INDEX idx_custom_fields_request_id
ON custom_fields(request_id);

-- =========================
-- 13. Seed users
-- =========================

INSERT OR IGNORE INTO users (
    username,
    password_hash,
    full_name,
    role,
    email,
    is_active
)
VALUES
(
    'user',
    'scrypt:32768:8:1$dc7pO5uJmyQqQx2b$e292c45cfab41dafbba69ff95a96b744e8943cf4b911b0a02d26761aaf3fb6114f17ae1479d1835c26d8ad10a13c330935e0dd7c7e97c76e2de0e1829ddcedb1',
    'Normal User',
    'user',
    NULL,
    1
),
(
    'ehs',
    'scrypt:32768:8:1$iD8hp095toSN3AOs$24adee3fdf6b06cf52f6d2abc7b16ec0fd64ffd9095f4250f21e4f359506b78ece108f9574ddfec0731baf6b2d06b1a06d6771648da44e2c5792d0ecd4ca9bdf',
    'EHS User',
    'ehs',
    NULL,
    1
),
(
    'tc',
    'scrypt:32768:8:1$4jRSClPLg7uoC8qj$32c62c64f2b778493d2312a90fcf3b08274d9c67211c069b7dfe1e467241328d2c7c75bcbaf05913a0973dcf39c4bcd75da5a27cdcea1dff15bd8e803883776f',
    'TC User',
    'tc',
    NULL,
    1
),
(
    'admin',
    'scrypt:32768:8:1$LXqM91rqDejC8TJ5$1c4e74ca0ac389947390e49439984b6cee57703b9318b1f4f9e62d55ad774279a2816528eadfedecc72240c4fb90c30b355acb740cf25718419f16816e4a7034',
    'Admin User',
    'admin',
    NULL,
    1
);

-- =========================
-- 14. Seed master data
-- =========================

INSERT OR IGNORE INTO pgp_types (
    name,
    is_active
)
VALUES
('PGP', 1),
('N-PGP', 1);

INSERT OR IGNORE INTO product_projects (
    name,
    is_active
)
VALUES
('N-PGP', 1),
('eP6 XLE', 1),
('waze2.0', 1),
('CP', 1),
('e-Src', 1),
('eScan2200', 1),
('eScan1100', 1);

INSERT OR IGNORE INTO modules (
    name,
    is_active
)
VALUES
('N-PGP', 1),
('Column', 1),
('System', 1),
('stage', 1),
('CP', 1),
('G20', 1),
('OLnD', 1),
('EO', 1),
('e-Soruce', 1),
('Top System', 1);

-- =========================
-- 15. Verification queries
-- Optional
-- =========================

-- SELECT * FROM users;
-- SELECT * FROM pgp_types;
-- SELECT * FROM product_projects;
-- SELECT * FROM modules;
-- SELECT * FROM requests;
-- SELECT * FROM custom_fields;
-- SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'requests';
