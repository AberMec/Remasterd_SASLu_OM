from flask import Blueprint, render_template
from models.property_model import Property

user_bp = Blueprint('user', __name__)

@user_bp.route('/')
def home():
    # list featured properties
    pass

@user_bp.route('/properties')
def property_list():
    # search and browse properties
    pass

@user_bp.route('/property/<int:property_id>')
def property_detail(property_id):
    # show property details
    pass
