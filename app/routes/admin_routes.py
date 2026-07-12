from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required

from app.extensions import db
from app.models import PgpType, ProductProject, ModuleOption, CustomFieldDefinition
from app.utils.decorators import role_required


admin_bp = Blueprint("admin", __name__)


MASTER_CONFIG = {
    "pgp": {
        "title": "PGP Types",
        "model": PgpType,
        "label": "PGP Type",
        "protected_names": ["PGP", "N-PGP"],
    },
    "product": {
        "title": "Product / Project",
        "model": ProductProject,
        "label": "Product / Project",
        "protected_names": ["N-PGP"],
    },
    "module": {
        "title": "Modules",
        "model": ModuleOption,
        "label": "Module",
        "protected_names": ["N-PGP"],
    },
}


@admin_bp.route("/master-data")
@login_required
@role_required("admin")
def master_data_home():
    return redirect(url_for("admin.manage_master_data", data_type="product"))


@admin_bp.route("/master-data/<data_type>", methods=["GET", "POST"])
@login_required
@role_required("admin")
def manage_master_data(data_type):
    if data_type not in MASTER_CONFIG:
        flash("Invalid master data type.", "danger")
        return redirect(url_for("admin.manage_master_data", data_type="product"))

    config = MASTER_CONFIG[data_type]
    model = config["model"]
    protected_names = config.get("protected_names", [])

    if request.method == "POST":
        action = request.form.get("action")
        item_id = request.form.get("item_id")
        name = (request.form.get("name") or "").strip()

        # =========================
        # Add new item
        # =========================
        if action == "add":
            if not name:
                flash("Name is required.", "warning")
            else:
                existing = model.query.filter(
                    db.func.lower(model.name) == name.lower()
                ).first()

                if existing:
                    flash(f"{name} already exists.", "warning")
                else:
                    new_item = model(
                        name=name,
                        is_active=True
                    )

                    db.session.add(new_item)
                    db.session.commit()

                    flash(f"{name} added successfully.", "success")

        # =========================
        # Toggle active / inactive
        # =========================
        elif action == "toggle":
            item = model.query.get(item_id)

            if not item:
                flash("Item not found.", "danger")
            elif item.name in protected_names:
                flash(f"{item.name} is a system required value and cannot be disabled.", "warning")
            else:
                item.is_active = not item.is_active
                db.session.commit()

                status = "activated" if item.is_active else "deactivated"
                flash(f"{item.name} has been {status}.", "success")

        # =========================
        # Rename item
        # =========================
        elif action == "rename":
            item = model.query.get(item_id)

            if not item:
                flash("Item not found.", "danger")
            elif item.name in protected_names:
                flash(f"{item.name} is a system required value and cannot be renamed.", "warning")
            elif not name:
                flash("Name is required.", "warning")
            else:
                duplicate = model.query.filter(
                    db.func.lower(model.name) == name.lower(),
                    model.id != item.id
                ).first()

                if duplicate:
                    flash(f"{name} already exists.", "warning")
                else:
                    old_name = item.name
                    item.name = name
                    db.session.commit()

                    flash(f"{old_name} renamed to {name}.", "success")

        else:
            flash("Invalid action.", "danger")

        return redirect(url_for("admin.manage_master_data", data_type=data_type))

    rows = (
        model.query
        .order_by(model.name.asc())
        .all()
    )

    return render_template(
        "admin/master_data.html",
        data_type=data_type,
        config=config,
        rows=rows,
        tabs=MASTER_CONFIG,
    )


# =========================
# Dynamic Form Builder
# =========================
@admin_bp.route("/dynamic-fields", methods=["GET", "POST"])
@login_required
@role_required("admin")
def manage_dynamic_fields():
    from app.services.dynamic_form_service import DynamicFormService
    service = DynamicFormService()

    if request.method == "POST":
        action = request.form.get("action")
        item_id = request.form.get("item_id")
        
        if action == "add":
            try:
                # Need options as list if present
                options_str = request.form.get("options", "").strip()
                options_list = [o.strip() for o in options_str.split("\n") if o.strip()] if options_str else []

                service.create_field({
                    "label": request.form.get("label", "").strip(),
                    "section": request.form.get("section", "Basic Information").strip(),
                    "field_type": request.form.get("field_type", "text"),
                    "options": options_list,
                    "is_required": request.form.get("is_required") == "on",
                    "display_order": request.form.get("display_order", 0),
                    "is_active": True
                })
                flash("Dynamic field created successfully.", "success")
            except Exception as e:
                flash(f"Error creating field: {str(e)}", "danger")

        elif action == "edit":
            try:
                options_str = request.form.get("options", "").strip()
                options_list = [o.strip() for o in options_str.split("\n") if o.strip()] if options_str else []

                service.update_field(int(item_id), {
                    "label": request.form.get("label", "").strip(),
                    "section": request.form.get("section", "Basic Information").strip(),
                    "field_type": request.form.get("field_type", "text"),
                    "options": options_list,
                    "is_required": request.form.get("is_required") == "on",
                    "display_order": request.form.get("display_order", 0)
                })
                flash("Dynamic field updated successfully.", "success")
            except Exception as e:
                flash(f"Error updating field: {str(e)}", "danger")

        elif action == "toggle":
            try:
                # get current to toggle
                from app.models.dynamic_form_field import DynamicFormField
                field = DynamicFormField.query.get(item_id)
                if field:
                    service.update_field(int(item_id), {
                        "is_active": not field.is_active
                    })
                    status = "activated" if not field.is_active else "deactivated"
                    flash(f"Field has been {status}.", "success")
                else:
                    flash("Field not found.", "danger")
            except Exception as e:
                flash(f"Error toggling field: {str(e)}", "danger")

        elif action == "delete":
            try:
                service.delete_field(int(item_id))
                flash("Field deleted successfully.", "success")
            except Exception as e:
                flash(f"Error deleting field: {str(e)}", "danger")

        else:
            flash("Invalid action.", "danger")

        return redirect(url_for("admin.manage_dynamic_fields"))

    from app.forms import RequestForm
    form = RequestForm()
    
    fields = service.get_all_fields()
    return render_template("admin/dynamic_form.html", fields=fields, dynamic_fields=fields, form=form)