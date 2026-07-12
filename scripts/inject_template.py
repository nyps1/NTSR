import re

with open('app/templates/user/create_request.html', 'r', encoding='utf-8') as f:
    content = f.read()

start_idx = content.find('    <!-- ========================= -->\n    <!-- Basic Information -->')
end_idx = content.find('    <!-- ========================= -->\n    <!-- Dynamic Fields (from DB) -->')

if end_idx == -1:
    end_idx = content.find('    <!-- ========================= -->\n    <!-- Actions -->')

extracted = content[start_idx:end_idx]

modified = re.sub(r'(form\.[a-zA-Z0-9_]+\([^)]+)(\))', r'\1, disabled=True\2', extracted)
modified = re.sub(r'(form\.[a-zA-Z0-9_]+\()(\))', r'\1disabled=True\2', modified)

with open('app/templates/admin/dynamic_form.html', 'r', encoding='utf-8') as f:
    admin_html = f.read()

replacement_html = f'''    <div class="col-md-9">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <h4 class="mb-0 text-primary"><i class="bi bi-ui-checks me-2"></i>Form Builder Preview</h4>
            <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#addFieldModal">
                <i class="bi bi-plus-lg"></i> Add Custom Field
            </button>
        </div>
        
        <div class="alert alert-info py-2 small">
            <i class="bi bi-info-circle me-1"></i> System Core Fields are locked and cannot be modified or deleted. You can only manage Custom Fields.
        </div>

        <div class="card shadow-sm mb-4 border-secondary border-opacity-25" style="background-color: #fcfcfc;">
            <div class="card-header bg-secondary bg-opacity-10">
                <strong><i class="bi bi-lock-fill text-muted me-1"></i> System Core Fields (Read-Only)</strong>
            </div>
            <div class="card-body opacity-75 pe-none">
                <form>
{modified}
                </form>
            </div>
        </div>

        <!-- DYNAMIC FIELDS SECTION -->
        <div class="card shadow-sm mb-4 border-primary border-opacity-25">
            <div class="card-header bg-primary bg-opacity-10 d-flex justify-content-between align-items-center">
                <strong class="text-primary"><i class="bi bi-pencil-square me-1"></i> Custom Dynamic Fields</strong>
            </div>
            <div class="card-body p-0">
'''

start_replace = admin_html.find('    <div class="col-md-9">')
end_replace = admin_html.find('                <table class="table table-hover align-middle mb-0">')

if start_replace != -1 and end_replace != -1:
    new_admin_html = admin_html[:start_replace] + replacement_html + '                <table class="table table-hover align-middle mb-0">' + admin_html[end_replace + len('                <table class="table table-hover align-middle mb-0">'):]
    with open('app/templates/admin/dynamic_form.html', 'w', encoding='utf-8') as f:
        f.write(new_admin_html)
    print("Successfully updated dynamic_form.html")
else:
    print("Failed to find injection points!")
