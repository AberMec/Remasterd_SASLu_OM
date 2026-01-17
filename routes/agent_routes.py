from flask import Blueprint, render_template, request
from price_estimator import predict_price
from models.property_model import Property

agent_bp = Blueprint('agent', __name__)

@agent_bp.route('/agent/dashboard')
def agent_dashboard():
    # list agent’s properties
    pass

@agent_bp.route('/agent/add-property', methods=['GET', 'POST'])
def add_property():
    if request.method == 'POST':
        area = float(request.form['area'])
        bedrooms = int(request.form['bedrooms'])
        bathrooms = int(request.form['bathrooms'])
        location = request.form['location']
        type_ = request.form['type']
        
        # AI price estimate
        ai_price = predict_price(location, area, bedrooms, bathrooms, type_)
        return render_template('add_property.html', ai_price=ai_price)
    return render_template('add_property.html')
