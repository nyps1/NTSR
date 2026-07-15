import sqlite3
import os

DB_PATH = os.path.join('instance', 'ntsr.db')
SQL_PATH = os.path.join('sql', 'init_sqlite_db.py')

def migrate():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Extract the schema from init_sqlite_db.py
    with open(SQL_PATH, 'r', encoding='utf-8') as f:
        sql_content = f.read()
    
    start = sql_content.find("CREATE TABLE IF NOT EXISTS requests")
    end = sql_content.find(");", start) + 2
    create_sql = sql_content[start:end]

    upload_buffer_start = sql_content.find("CREATE TABLE IF NOT EXISTS upload_buffer")
    upload_buffer_end = sql_content.find(");", upload_buffer_start) + 2
    create_upload_buffer_sql = sql_content[upload_buffer_start:upload_buffer_end]
    
    # 1. Disable foreign keys
    cursor.execute("PRAGMA foreign_keys=off;")
    
    # 2. Rename existing table
    print("Renaming requests to requests_old...")
    cursor.execute("ALTER TABLE requests RENAME TO requests_old;")
    
    # 3. Create new table
    print("Creating new requests table...")
    cursor.execute(create_sql)
    
    # 4. Copy data with explicit column mapping
    print("Copying data...")
    # Get old columns
    cursor.execute("PRAGMA table_info(requests_old)")
    old_columns = [row[1] for row in cursor.fetchall()]
    cols_str = ', '.join(old_columns)
    cursor.execute(f"INSERT INTO requests ({cols_str}) SELECT {cols_str} FROM requests_old;")
    
    # 5. Drop old table
    print("Dropping requests_old...")
    cursor.execute("DROP TABLE requests_old;")
    
    # 6. Create upload_buffer table
    print("Creating upload_buffer table...")
    cursor.execute(create_upload_buffer_sql)

    # 7. Enable foreign keys
    cursor.execute("PRAGMA foreign_keys=on;")
    
    conn.commit()
    conn.close()
    print("Migration complete!")

if __name__ == '__main__':
    migrate()
