import sqlite3
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sql.init_sqlite_db import DB_PATH

def migrate():
    print(f"Connecting to database at {DB_PATH}...")
    conn = sqlite3.connect(str(DB_PATH))
    cursor = conn.cursor()

    try:
        # Disable foreign keys during migration
        cursor.execute("PRAGMA foreign_keys = OFF;")
        
        # 1. Rename table
        print("Renaming requests table to requests_old...")
        cursor.execute("ALTER TABLE requests RENAME TO requests_old;")
        
        # 2. Create new table (we need the schema from init_sqlite_db)
        print("Creating new requests table...")
        from sql.init_sqlite_db import create_tables, create_indexes, create_triggers
        
        # We only want to create the requests table and its associated indexes/triggers
        # To be safe and simple, we can just run the full create_tables which uses IF NOT EXISTS
        create_tables(conn)
        create_indexes(conn)
        create_triggers(conn)
        
        # 3. Insert data from old table to new table
        print("Migrating data from requests_old to requests...")
        
        # Map old tc_accepted values to intake_result
        # 'Y' -> 'Y'
        # 'N' -> 'N'
        # ' -- ' -> ' -- '
        # 'NA' -> ' -- ' (Since 'NA' is removed from the new schema)
        
        cursor.execute("""
            INSERT INTO requests (
                id, ntsr_no, applicant_id, pgp_type, product_project, module,
                part_no, part_description, coordinator, pr_issuer, pr_issuer_dept,
                ntsr_register_date, electrical, ionizing_radiation, laser, lifting,
                chemical_gas, thermal, ergonomics, mechanical, work_high_tool,
                safety_risk, safety_certified, safety_certification, function_description,
                r_status, work_center, area_owner, tool_user, pr_status,
                planned_pr_date, planned_entry_date, cp_minus1_reviewer, cp_minus1_result,
                cp_minus1_date, cp_minus1_notes, cp0_reviewer, cp0_result, cp0_date,
                cp0_notes, cp1_reviewer, cp1_result, cp1_date, cp1_notes,
                cp2_reviewer, cp2_result, cp2_date, cp2_notes, cp3_reviewer,
                cp3_result, cp3_date, cp3_notes, intake_result, intake_date,
                intake_reviewer_id, intake_notes, created_at, dynamic_data
            )
            SELECT 
                id, ntsr_no, applicant_id, pgp_type, product_project, module,
                part_no, part_description, coordinator, pr_issuer, pr_issuer_dept,
                ntsr_register_date, electrical, ionizing_radiation, laser, lifting,
                chemical_gas, thermal, ergonomics, mechanical, work_high_tool,
                safety_risk, safety_certified, safety_certification, function_description,
                r_status, work_center, area_owner, tool_user, pr_status,
                planned_pr_date, planned_entry_date, cp_minus1_reviewer, cp_minus1_result,
                cp_minus1_date, cp_minus1_notes, cp0_reviewer, cp0_result, cp0_date,
                cp0_notes, cp1_reviewer, cp1_result, cp1_date, cp1_notes,
                cp2_reviewer, cp2_result, cp2_date, cp2_notes, cp3_reviewer,
                cp3_result, cp3_date, cp3_notes, 
                CASE 
                    WHEN tc_accepted IN ('Y', 'N', ' -- ') THEN tc_accepted
                    ELSE ' -- '
                END as intake_result,
                NULL as intake_date,
                NULL as intake_reviewer_id,
                NULL as intake_notes,
                created_at, dynamic_data
            FROM requests_old;
        """)
        
        # 4. Drop old table
        print("Dropping requests_old table...")
        cursor.execute("DROP TABLE requests_old;")
        
        # Re-enable foreign keys
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        conn.commit()
        print("Migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"Migration failed: {e}")
        raise e
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
