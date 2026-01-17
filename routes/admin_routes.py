from flask import Blueprint, render_template
import app
from models.property_model import Property
from routes.admin_routes import admin_bp

app.register_blueprint(admin_bp, url_prefix='/admin')


admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/dashboard')
def admin_dashboard():
    # view all properties + approve/reject
    pass

@admin_bp.route('/admin/approve/<int:property_id>')
def approve_property(property_id):
    # update property status
    pass





