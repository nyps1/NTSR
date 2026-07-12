import os

macro_code = """
{% macro render_dynamic_detail_section(section_name) %}
{% for f in dynamic_fields if f.section == section_name %}
<div class="row border-bottom py-2">
    <div class="col-md-4 text-muted">{{ f.label }}</div>
    <div class="col-md-8">
        {% set val = r.dynamic_data.get(f.field_key) if r and r.dynamic_data else None %}
        {% if val %}
            {% if val is iterable and val is not string %}
                {{ val | join(', ') }}
            {% else %}
                {{ val }}
            {% endif %}
        {% else %}
            --
        {% endif %}
    </div>
</div>
{% endfor %}
{% endmacro %}
"""

def patch_template(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        html = f.read()

    # Add macro at the top of content block
    if '{% macro render_dynamic_detail_section' not in html:
        html = html.replace('{% block content %}', '{% block content %}\n' + macro_code)
    
    # Insert for Basic Information
    if 'render_dynamic_detail_section(\'Basic Information\')' not in html:
        html = html.replace(
            '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Risk Type -->',
            '            {{ render_dynamic_detail_section(\'Basic Information\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Risk Type -->'
        )
                            
    # Insert for Risk Type
    if 'render_dynamic_detail_section(\'Risk Type\')' not in html:
        html = html.replace(
            '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Safety Information -->',
            '            {{ render_dynamic_detail_section(\'Risk Type\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Safety Information -->'
        )
                            
    # Insert for Safety Information
    if 'render_dynamic_detail_section(\'Safety Information\')' not in html:
        html = html.replace(
            '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Planned Date -->',
            '            {{ render_dynamic_detail_section(\'Safety Information\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Planned Date -->'
        )

    # Insert for Planned Date (This one is tricky because what comes next varies)
    if 'render_dynamic_detail_section(\'Planned Date\')' not in html:
        if '<!-- CP Review Flow -->' in html:
            html = html.replace(
                '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- CP Review Flow -->',
                '            {{ render_dynamic_detail_section(\'Planned Date\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- CP Review Flow -->'
            )
        elif '<!-- Review Notes -->' in html:
            html = html.replace(
                '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Review Notes -->',
                '            {{ render_dynamic_detail_section(\'Planned Date\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- Review Notes -->'
            )
        elif '<!-- TC History -->' in html:
            html = html.replace(
                '        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- TC History -->',
                '            {{ render_dynamic_detail_section(\'Planned Date\') }}\n        </div>\n    </div>\n\n\n    <!-- ========================= -->\n    <!-- TC History -->'
            )

    # Remove old dynamic data block from user/request_detail.html
    old_block_start = html.find('    <!-- ========================= -->\n    <!-- Additional Request Details (Dynamic) -->')
    if old_block_start != -1:
        old_block_end = html.find('    <!-- ========================= -->', old_block_start + 10)
        if old_block_end != -1:
            html = html[:old_block_start] + html[old_block_end:]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)

patch_template('app/templates/user/request_detail.html')
patch_template('app/templates/ehs/review_detail.html')
patch_template('app/templates/tc/review_detail.html')
print('Templates patched.')
