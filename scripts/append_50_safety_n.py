import random
from datetime import datetime, date, timedelta
from app import create_app
from app.extensions import db
from app.models.request import Request
from app.models.user import User

def get_days_in_month(year, month):
    if month in [1, 3, 5, 7, 8, 10, 12]:
        return 31
    elif month in [4, 6, 9, 11]:
        return 30
    elif month == 2:
        return 28
    return 30

def append_50_safety_n():
    app = create_app()
    with app.app_context():
        users = User.query.filter_by(role='user').all()
        if not users:
            print("No users found.")
            return
        
        applicant_ids = [u.id for u in users]
        pgp_products = ["eP6 XLE", "waze2.0", "CP", "e-Src", "eScan2200", "eScan1100"]
        pgp_modules = ["Column", "System", "stage", "CP", "G20", "OLnD", "EO", "e-Soruce", "Top System"]
        coordinators = ["Alice Chen", "Bob Wang", "Charlie Lin", "David Wu", "Emily Huang"]
        pr_issuers = ["Issuer A", "Issuer B", "Issuer C"]
        pr_depts = ["Dept 1", "Dept 2", "Dept 3"]
        work_centers = ["WC-01", "WC-02", "WC-03", "WC-04"]
        area_owners = ["Owner Jack", "Owner Mary", "Owner Tony"]
        tool_users = ["User Leo", "User Sam", "User Lisa"]
        
        print("Analyzing existing NTSR numbers to prevent conflicts...")
        existing_requests = Request.query.all()
        max_seqs = {} 
        for req in existing_requests:
            no = req.ntsr_no
            if no and no.startswith("NTSR") and len(no) >= 11:
                yy_mm = no[4:8]
                try:
                    seq_val = int(no[8:])
                    max_seqs[yy_mm] = max(max_seqs.get(yy_mm, 0), seq_val)
                except ValueError:
                    pass
        
        print("Starting to append 50 Safety Risk = N requests...")
        
        # 50 = 12 * 4.16 -> 10 months of 4, 2 months of 5
        request_count_per_month = [4]*10 + [5]*2
        random.shuffle(request_count_per_month)
        
        total_inserted = 0
        
        for month_idx, num_requests in enumerate(request_count_per_month, start=1):
            max_days = get_days_in_month(2026, month_idx)
            yy_mm = f"26{month_idx:02d}"
            start_seq = max_seqs.get(yy_mm, 0) + 1
            
            for offset in range(num_requests):
                seq = start_seq + offset
                applicant_id = random.choice(applicant_ids)
                
                is_pgp = random.random() > 0.3
                if is_pgp:
                    pgp_type = "PGP"
                    product_project = random.choice(pgp_products)
                    module = random.choice(pgp_modules)
                else:
                    pgp_type = "N-PGP"
                    product_project = "N-PGP"
                    module = "N-PGP"
                
                part_no = f"PN-SAFE-{month_idx:02d}-{seq:03d}"
                part_description = f"Safe description for month {month_idx} seq {seq}"
                coordinator = random.choice(coordinators)
                pr_issuer = random.choice(pr_issuers)
                pr_issuer_dept = random.choice(pr_depts)
                
                reg_day = random.randint(1, max_days - 2)
                ntsr_register_date = date(2026, month_idx, reg_day)
                
                pr_day = random.randint(reg_day + 1, max_days - 1)
                planned_pr_date = date(2026, month_idx, pr_day)
                
                entry_day = random.randint(pr_day + 1, max_days)
                planned_entry_date = date(2026, month_idx, entry_day)
                
                # IMPORTANT: SAFETY RISK = N implies ALL 9 RISKS = N
                electrical = "N"
                ionizing_radiation = "N"
                laser = "N"
                lifting = "N"
                chemical_gas = "N"
                thermal = "N"
                ergonomics = "N"
                mechanical = "N"
                work_high_tool = "N"
                safety_risk = "N"
                
                safety_certified = random.choice(["Y", "N"])
                safety_certification = "SEMI S2 Report" if safety_certified == "Y" else "N/A"
                function_description = f"Safe function description for month {month_idx} seq {seq}."
                
                work_center = random.choice(work_centers)
                area_owner = random.choice(area_owners)
                tool_user = random.choice(tool_users)
                pr_status = random.choice(["未開PR", "已開PR"])
                
                ntsr_no = f"NTSR26{month_idx:02d}{seq:03d}"
                
                # When Safety Risk is N, CP0 is auto-passed usually, but we randomly place them in stages 1 to 6
                stage = random.randint(1, 6)
                
                cp_minus1_reviewer = None
                cp_minus1_result = " -- "
                cp_minus1_date = None
                cp_minus1_notes = None
                
                cp0_reviewer = None
                cp0_result = " -- "
                cp0_date = None
                cp0_notes = None
                
                cp1_reviewer = None
                cp1_result = " -- "
                cp1_date = None
                cp1_notes = None
                
                cp2_reviewer = None
                cp2_result = " -- "
                cp2_date = None
                cp2_notes = None
                
                cp3_reviewer = None
                cp3_result = " -- "
                cp3_date = None
                cp3_notes = None
                
                r_status = "R0"
                
                if stage >= 2:
                    cp_minus1_reviewer = "ehs"
                    cp_minus1_result = random.choice(["Passed", "Requires action", "Cancel"])
                    cp_minus1_date = ntsr_register_date
                    cp_minus1_notes = f"CP-1 notes"
                    if cp_minus1_result == "Cancel":
                        r_status = "Cancelled"
                    
                if stage >= 3 and r_status != "Cancelled":
                    cp0_reviewer = "Auto"
                    cp0_result = "Passed" # Because Safety Risk = N, it's auto-passed
                    cp0_date = ntsr_register_date
                    cp0_notes = f"Auto passed because Safety Risk is N."
                    
                if stage >= 4 and r_status != "Cancelled":
                    cp1_reviewer = "ehs"
                    cp1_result = random.choice(["Passed", "Requires action"])
                    cp1_date = ntsr_register_date
                    cp1_notes = f"CP1 notes"
                    
                if stage >= 5 and r_status != "Cancelled":
                    cp2_reviewer = "ehs"
                    cp2_result = random.choice(["Passed", "Requires action"])
                    cp2_date = ntsr_register_date
                    cp2_notes = f"CP2 notes"
                    
                if stage >= 6 and r_status != "Cancelled":
                    cp3_reviewer = "tc"
                    cp3_result = random.choice(["Passed", "Requires action"])
                    cp3_date = ntsr_register_date
                    cp3_notes = f"CP3 notes"
                    if cp3_result == "Passed":
                        r_status = "Approved"
                
                dynamic_data_dict = {
                    "mock_field_text": f"Mock safe text {month_idx}-{seq}",
                    "mock_field_select": random.choice(["Option X", "Option Y"])
                }
                
                req = Request(
                    applicant_id=applicant_id,
                    pgp_type=pgp_type,
                    product_project=product_project,
                    module=module,
                    part_no=part_no,
                    part_description=part_description,
                    coordinator=coordinator,
                    pr_issuer=pr_issuer,
                    pr_issuer_dept=pr_issuer_dept,
                    ntsr_register_date=ntsr_register_date,
                    planned_pr_date=planned_pr_date,
                    planned_entry_date=planned_entry_date,
                    electrical=electrical,
                    ionizing_radiation=ionizing_radiation,
                    laser=laser,
                    lifting=lifting,
                    chemical_gas=chemical_gas,
                    thermal=thermal,
                    ergonomics=ergonomics,
                    mechanical=mechanical,
                    work_high_tool=work_high_tool,
                    safety_risk=safety_risk,
                    safety_certified=safety_certified,
                    safety_certification=safety_certification,
                    function_description=function_description,
                    r_status=r_status,
                    work_center=work_center,
                    area_owner=area_owner,
                    tool_user=tool_user,
                    pr_status=pr_status,
                    ntsr_no=ntsr_no,
                    cp_minus1_reviewer=cp_minus1_reviewer,
                    cp_minus1_result=cp_minus1_result,
                    cp_minus1_date=cp_minus1_date,
                    cp_minus1_notes=cp_minus1_notes,
                    cp0_reviewer=cp0_reviewer,
                    cp0_result=cp0_result,
                    cp0_date=cp0_date,
                    cp0_notes=cp0_notes,
                    cp1_reviewer=cp1_reviewer,
                    cp1_result=cp1_result,
                    cp1_date=cp1_date,
                    cp1_notes=cp1_notes,
                    cp2_reviewer=cp2_reviewer,
                    cp2_result=cp2_result,
                    cp2_date=cp2_date,
                    cp2_notes=cp2_notes,
                    cp3_reviewer=cp3_reviewer,
                    cp3_result=cp3_result,
                    cp3_date=cp3_date,
                    cp3_notes=cp3_notes,
                    dynamic_data=dynamic_data_dict
                )
                
                req.created_at = datetime(2026, month_idx, reg_day, 10, 0, 0)
                
                db.session.add(req)
                total_inserted += 1
                
        db.session.commit()
        print(f"Successfully appended {total_inserted} new requests with Safety Risk = N!")

if __name__ == "__main__":
    append_50_safety_n()
