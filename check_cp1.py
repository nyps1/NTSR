import sqlite3

conn = sqlite3.connect("instance/ntsr.db")
c = conn.cursor()

print("Total requests:", c.execute("SELECT COUNT(*) FROM requests").fetchone()[0])
print("Safety Risk = Y:", c.execute("SELECT COUNT(*) FROM requests WHERE safety_risk = 'Y'").fetchone()[0])

print("\n=== CP1 Result Breakdown (All requests) ===")
for r in c.execute("SELECT cp1_result, COUNT(*) as cnt FROM requests GROUP BY cp1_result ORDER BY cnt DESC").fetchall():
    print(f"  cp1_result={repr(r[0])}: {r[1]}")

print("\n=== CP1 Result Breakdown (Safety Risk = Y only) ===")
for r in c.execute("SELECT cp1_result, COUNT(*) as cnt FROM requests WHERE safety_risk = 'Y' GROUP BY cp1_result ORDER BY cnt DESC").fetchall():
    print(f"  cp1_result={repr(r[0])}: {r[1]}")

# Dashboard CP1 Pass Rate calculation
total_reviewed = c.execute("SELECT COUNT(*) FROM requests WHERE safety_risk = 'Y' AND cp1_result IS NOT NULL AND cp1_result != '' AND cp1_result != ' -- '").fetchone()[0]
passed = c.execute("SELECT COUNT(*) FROM requests WHERE safety_risk = 'Y' AND cp1_result = 'Passed'").fetchone()[0]
rate = round(passed / total_reviewed * 100, 1) if total_reviewed else 0

print(f"\n=== Dashboard CP1 Pass Rate Calculation ===")
print(f"  Denominator (cp1 has result, not empty, not ' -- '): {total_reviewed}")
print(f"  Numerator (cp1 = 'Passed'): {passed}")
print(f"  Rate: {rate}%")

# Check if any cancelled cases are included
cancelled = c.execute("""
    SELECT COUNT(*) FROM requests 
    WHERE safety_risk = 'Y' 
    AND cp1_result = 'Passed'
    AND (cp_minus1_result = 'Cancel' OR cp0_result = 'Cancel' OR cp1_result = 'Cancel' OR cp2_result = 'Cancel' OR cp3_result = 'Cancel')
""").fetchone()[0]
print(f"\n  Of those Passed, cancelled in any stage: {cancelled}")

# Dashboard also filters by is_not_cancelled_request
not_cancelled_total = c.execute("""
    SELECT COUNT(*) FROM requests 
    WHERE safety_risk = 'Y' 
    AND cp1_result IS NOT NULL AND cp1_result != '' AND cp1_result != ' -- '
    AND (cp_minus1_result != 'Cancel' OR cp_minus1_result IS NULL)
    AND (cp0_result != 'Cancel' OR cp0_result IS NULL)
    AND (cp1_result != 'Cancel' OR cp1_result IS NULL)
    AND (cp2_result != 'Cancel' OR cp2_result IS NULL)
    AND (cp3_result != 'Cancel' OR cp3_result IS NULL)
""").fetchone()[0]

not_cancelled_passed = c.execute("""
    SELECT COUNT(*) FROM requests 
    WHERE safety_risk = 'Y' 
    AND cp1_result = 'Passed'
    AND (cp_minus1_result != 'Cancel' OR cp_minus1_result IS NULL)
    AND (cp0_result != 'Cancel' OR cp0_result IS NULL)
    AND (cp1_result != 'Cancel' OR cp1_result IS NULL)
    AND (cp2_result != 'Cancel' OR cp2_result IS NULL)
    AND (cp3_result != 'Cancel' OR cp3_result IS NULL)
""").fetchone()[0]

rate2 = round(not_cancelled_passed / not_cancelled_total * 100, 1) if not_cancelled_total else 0
print(f"\n=== With Cancel filter (actual dashboard) ===")
print(f"  Denominator: {not_cancelled_total}")
print(f"  Numerator (Passed): {not_cancelled_passed}")
print(f"  Rate: {rate2}%")

# List each case with cp1 result
print(f"\n=== Individual cases with CP1 result (risk=Y, not cancelled) ===")
for r in c.execute("""
    SELECT id, ntsr_no, cp1_result, cp_minus1_result, cp0_result, cp2_result, cp3_result
    FROM requests 
    WHERE safety_risk = 'Y' 
    AND cp1_result IS NOT NULL AND cp1_result != '' AND cp1_result != ' -- '
    AND (cp_minus1_result != 'Cancel' OR cp_minus1_result IS NULL)
    AND (cp0_result != 'Cancel' OR cp0_result IS NULL)
    AND (cp1_result != 'Cancel' OR cp1_result IS NULL)
    AND (cp2_result != 'Cancel' OR cp2_result IS NULL)
    AND (cp3_result != 'Cancel' OR cp3_result IS NULL)
    ORDER BY id
""").fetchall():
    print(f"  ID={r[0]} NTSR={r[1]} cp1={r[2]} (cp-1={r[3]} cp0={r[4]} cp2={r[5]} cp3={r[6]})")

conn.close()
