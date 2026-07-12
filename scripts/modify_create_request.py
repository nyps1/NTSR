import re
import sys

with open('app/templates/user/create_request.html', 'r', encoding='utf-8') as f:
    html = f.read()

macro = """
{% macro render_dynamic_section(section_name) %}
    {% if dynamic_fields %}
        {% for f in dynamic_fields if f.section == section_name %}
        <div class="col-md-6 mb-3 p-3 bg-light rounded border border-primary border-opacity-10">
            <label class="form-label fw-bold text-primary">
                {{ f.label }}
                {% if f.is_required %}<span class="text-danger">*</span>{% endif %}
            </label>
            
            {% if f.field_type == 'text' %}
                <input type="text" class="form-control border-primary border-opacity-25" name="dynamic_{{ f.field_key }}" {% if f.is_required %}required{% endif %}>
            {% elif f.field_type == 'textarea' %}
                <textarea class="form-control border-primary border-opacity-25" name="dynamic_{{ f.field_key }}" rows="3" {% if f.is_required %}required{% endif %}></textarea>
            {% elif f.field_type == 'select' %}
                <select class="form-select border-primary border-opacity-25" name="dynamic_{{ f.field_key }}" {% if f.is_required %}required{% endif %}>
                    <option value="">-- Please Select --</option>
                    {% for opt in f.options %}
                        <option value="{{ opt }}">{{ opt }}</option>
                    {% endfor %}
                </select>
            {% elif f.field_type == 'radio' %}
                <div class="mt-2">
                {% for opt in f.options %}
                    <div class="form-check form-check-inline">
                        <input class="form-check-input" type="radio" name="dynamic_{{ f.field_key }}" id="radio_{{ f.field_key }}_{{ loop.index }}" value="{{ opt }}" {% if f.is_required %}required{% endif %}>
                        <label class="form-check-label" for="radio_{{ f.field_key }}_{{ loop.index }}">{{ opt }}</label>
                    </div>
                {% endfor %}
                </div>
            {% elif f.field_type == 'checkbox' %}
                <div class="mt-2">
                {% for opt in f.options %}
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" name="dynamic_{{ f.field_key }}" id="chk_{{ f.field_key }}_{{ loop.index }}" value="{{ opt }}">
                        <label class="form-check-label" for="chk_{{ f.field_key }}_{{ loop.index }}">{{ opt }}</label>
                    </div>
                {% endfor %}
                </div>
            {% endif %}
        </div>
        {% endfor %}
    {% endif %}
{% endmacro %}
"""

if "render_dynamic_section" not in html:
    html = html.replace("<form method=\"POST\" novalidate>", macro + "\n<form method=\"POST\" novalidate>")

def inject_after_section(html, section_name, identifier):
    pattern = identifier + r'([\s\S]*?)<div class="row g-3">([\s\S]*?)</div>\s*</div>\s*</div>'
    match = re.search(pattern, html)
    if match:
        old_block = match.group(0)
        # We want to inject right before the `</div>\s*</div>\s*</div>` which closes row g-3, card-body, card
        # Actually it's easier to find the exact closing `</div>` of the `row g-3`.
        row_match = re.search(r'<div class="row g-3">([\s\S]*?)</div>\s*</div>\s*</div>', old_block)
        if row_match:
            new_block = old_block.replace("</div>\n        </div>\n    </div>", f"    {{{{ render_dynamic_section('{section_name}') }}}}\n            </div>\n        </div>\n    </div>")
            html = html.replace(old_block, new_block)
    return html

html = inject_after_section(html, 'Basic Information', '<!-- Basic Information -->')
html = inject_after_section(html, 'Risk Type', '<!-- Risk Type -->')
html = inject_after_section(html, 'Safety Information', '<!-- Safety Information -->')
html = inject_after_section(html, 'Planned Date', '<!-- Planned Date -->')

# Remove the old dynamic fields block entirely
old_dyn_block_start = html.find('<!-- ========================= -->\n    <!-- Dynamic User Request Form -->')
if old_dyn_block_start != -1:
    old_dyn_block_end = html.find('<!-- ========================= -->\n    <!-- Actions -->')
    if old_dyn_block_end != -1:
        html = html[:old_dyn_block_start] + html[old_dyn_block_end:]

with open('app/templates/user/create_request.html', 'w', encoding='utf-8') as f:
    f.write(html)
    
print("Updated create_request.html")
