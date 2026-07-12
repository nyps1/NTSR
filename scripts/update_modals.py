import re

def update_admin_modal():
    with open('app/templates/admin/dynamic_form.html', 'r', encoding='utf-8') as f:
        html = f.read()

    # ADD MODAL REPLACEMENT
    add_modal_old = """                <div class="mb-3">
                    <label class="form-label text-muted small mb-1">內部識別碼 (僅限英文，例：vendor_name)</label>
                    <input type="text" class="form-control" name="field_key" placeholder="e.g., project_reason" required>
                    <div class="form-text">這是系統在背後辨認這個欄位的英文代號，不能與其他欄位重複。</div>
                </div>
                <div class="mb-3">
                    <label class="form-label text-muted small mb-1">題目標題 (使用者會看到的名稱)</label>
                    <input type="text" class="form-control" name="label" placeholder="例：請輸入您的廠商名稱" required>
                </div>"""
                
    add_modal_new = """                <div class="mb-3">
                    <label class="form-label text-muted small mb-1">插入區塊 (Section)</label>
                    <select class="form-select" name="section" required>
                        <option value="Basic Information">Basic Information</option>
                        <option value="Risk Type">Risk Type</option>
                        <option value="Safety Information">Safety Information</option>
                        <option value="Planned Date">Planned Date</option>
                    </select>
                </div>
                <div class="mb-3">
                    <label class="form-label text-muted small mb-1">題目標題 (僅限英文與數字)</label>
                    <input type="text" class="form-control" name="label" placeholder="e.g. Extra Hazard Notes" pattern="^[A-Za-z0-9 ]+$" title="Only English letters and numbers are allowed" required>
                </div>"""
                
    html = html.replace(add_modal_old, add_modal_new)

    # EDIT MODAL REPLACEMENT
    edit_modal_old = """                                        <div class="mb-3">
                                            <label class="form-label text-muted small mb-1">內部識別碼 (僅限英文，例：vendor_name)</label>
                                            <input type="text" class="form-control" name="field_key" value="{{ f.field_key }}" required>
                                        </div>
                                        <div class="mb-3">
                                            <label class="form-label text-muted small mb-1">題目標題 (使用者會看到的名稱)</label>
                                            <input type="text" class="form-control" name="label" value="{{ f.label }}" required>
                                        </div>"""
                                        
    edit_modal_new = """                                        <div class="mb-3">
                                            <label class="form-label text-muted small mb-1">插入區塊 (Section)</label>
                                            <select class="form-select" name="section" required>
                                                <option value="Basic Information" {% if f.section == 'Basic Information' %}selected{% endif %}>Basic Information</option>
                                                <option value="Risk Type" {% if f.section == 'Risk Type' %}selected{% endif %}>Risk Type</option>
                                                <option value="Safety Information" {% if f.section == 'Safety Information' %}selected{% endif %}>Safety Information</option>
                                                <option value="Planned Date" {% if f.section == 'Planned Date' %}selected{% endif %}>Planned Date</option>
                                            </select>
                                        </div>
                                        <div class="mb-3">
                                            <label class="form-label text-muted small mb-1">題目標題 (僅限英文與數字)</label>
                                            <input type="text" class="form-control" name="label" value="{{ f.label }}" pattern="^[A-Za-z0-9 ]+$" title="Only English letters and numbers are allowed" required>
                                        </div>"""
                                        
    html = html.replace(edit_modal_old, edit_modal_new)
    
    with open('app/templates/admin/dynamic_form.html', 'w', encoding='utf-8') as f:
        f.write(html)

update_admin_modal()
print("Updated admin modals.")
