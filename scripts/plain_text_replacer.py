import os

def translate_file(path, replacements):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    for old, new in replacements.items():
        content = content.replace(old, new)
        
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

dynamic_form_replacements = {
    'title="編輯自訂欄位"': 'title="Edit Custom Field"',
    '<!-- 編輯自訂欄位 Modal -->': '<!-- Edit Custom Field Modal -->',
    '<h5 class="modal-title">編輯自訂欄位</h5>': '<h5 class="modal-title">Edit Custom Field</h5>',
    '插入區塊 (Section)': 'Target Section',
    '題目標題 (僅限英文與數字)': 'Field Label (English and numbers only)',
    '欄位類型 (例如：文字或下拉選單)': 'Field Type',
    '文字框 (適用於簡短回覆)': 'Text Box (Short Answer)',
    '多行文字框 (適用於長篇敘述)': 'Text Area (Paragraph)',
    '下拉選單 (單選)': 'Dropdown (Single Choice)',
    '單選 (Radio)': 'Radio Buttons',
    '多選 (Checkbox)': 'Checkboxes',
    '選項內容 (若為選擇題，請每行輸入一個選項)': 'Options (One per line for multiple choice)',
    '顯示順序 (數字越小排序越前面)': 'Display Order (Smaller numbers appear first)',
    '設定為「必填」': 'Set as Required',
    '儲存設定': 'Save Changes',
    'Click "新增自訂欄位" to start building your user request form.': 'Click "Add Custom Field" to start building your user request form.',
    '<!-- 新增自訂欄位 Modal -->': '<!-- Add Custom Field Modal -->',
    '新增自訂欄位': 'Add Custom Field',
    '確認新增': 'Confirm Add',
    'System Core Fields are locked and cannot be modified or deleted.': 'System Core Fields are locked and cannot be modified or deleted.',
}

create_request_replacements = {
    '尚未指派': 'Unassigned',
    '請以英文或數字填寫': 'Please fill in using English or numbers',
}

request_form_replacements = {
    '請選擇 PGP / N-PGP': 'Please select PGP / N-PGP',
    '請選擇 Product / Project': 'Please select Product / Project',
    '請選擇 Module': 'Please select Module',
    '請填寫 Part No.': 'Please enter Part No.',
    '請填寫 Part Description': 'Please enter Part Description',
    '請填寫 Coordinator': 'Please enter Coordinator',
    '請填寫 PR Issuer': 'Please enter PR Issuer',
    '請填寫 PR Issuer Dept': 'Please enter PR Issuer Dept',
    '請選擇 Electrical': 'Please select Electrical',
    '請選擇 Ionizing Radiation': 'Please select Ionizing Radiation',
    '請選擇 Laser': 'Please select Laser',
    '請選擇 Lifting': 'Please select Lifting',
    '請選擇 Chemical / Gas': 'Please select Chemical / Gas',
    '請選擇 Thermal': 'Please select Thermal',
    '請選擇 Ergonomics': 'Please select Ergonomics',
    '請選擇 Mechanical': 'Please select Mechanical',
    '請選擇 Work @ High Tool': 'Please select Work @ High Tool',
    '請選擇 Safety Certified': 'Please select Safety Certified',
    '請填寫 Safety Certification': 'Please enter Safety Certification',
    '請填寫 Function Description': 'Please enter Function Description',
    '請填寫 R Status': 'Please enter R Status',
    '請填寫 Work Center': 'Please enter Work Center',
    '請填寫 Area Owner': 'Please enter Area Owner',
    '請填寫 Tool User': 'Please enter Tool User',
    '請選擇 PR Status': 'Please select PR Status',
    '請填寫 Planned PR Date': 'Please enter Planned PR Date',
    '請填寫 Planned Entry Date': 'Please enter Planned Entry Date',
    'PGP Type 為 N-PGP 時，Product / Project 必須為 N-PGP': 'When PGP Type is N-PGP, Product / Project must be N-PGP',
    'PGP Type 為 N-PGP 時，Module 必須為 N-PGP': 'When PGP Type is N-PGP, Module must be N-PGP',
    'PGP Type 為 PGP 時，Product / Project 不能為 N-PGP': 'When PGP Type is PGP, Product / Project cannot be N-PGP',
    'PGP Type 為 PGP 時，Module 不能為 N-PGP': 'When PGP Type is PGP, Module cannot be N-PGP',
    '未開PR': 'No PR Issued',
    '已開PR': 'PR Issued',
}

translate_file('app/templates/admin/dynamic_form.html', dynamic_form_replacements)
translate_file('app/templates/user/create_request.html', create_request_replacements)
translate_file('app/forms/request_form.py', request_form_replacements)
print("Translation applied!")
