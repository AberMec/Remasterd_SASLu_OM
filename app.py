from random import random
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from numpy import double
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from werkzeug.utils import secure_filename
from flask import jsonify, request
from AI.property_chatbot import chatbot_response
import os
from datetime import datetime
import random


# Import AI price estimator (your local module)
from AI.price_estimator import predict_price

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'  # <- change before production

# Database file path (SQLite)
DATABASE = 'database/sasluxury.db'

def allowed_file(filename):
    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

DEFAULT_AGENT_IMAGES = '/static/images/agents_defaults/'
DEFAULT_PROPERTY_IMAGES = '/static/images/properties_defaults/'

def get_random_image(default_folder):
    images = os.listdir(os.path.join(os.getcwd(), 'static', default_folder))
    return default_folder + random.choice(images)



# ========================================
# DATABASE HELPER FUNCTIONS
# ========================================

def get_db():
    """
    Open a connection to the SQLite database and set a Row factory so query
    results behave like dictionaries (keyed access).
    Returns:
        sqlite3.Connection: connected DB object (caller must close)
    """
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def column_exists(cursor, table, column):
    """
    Helper to check whether a column exists in a given table.
    Uses PRAGMA table_info(table) to inspect columns.
    Args:
        cursor (sqlite3.Cursor): DB cursor already connected.
        table (str): table name to inspect.
        column (str): column name to check.
    Returns:
        bool: True if column exists, False otherwise.
    """
    cursor.execute(f"PRAGMA table_info({table})")
    cols = [r['name'] for r in cursor.fetchall()]
    return column in cols


def init_db():
    """
    Initialize the database schema and ensure optional columns exist.
    This function:
      - creates users, properties, inquiries tables if missing
      - ensures an admin user exists
      - adds optional profile columns for users
      - adds sold-related fields to properties (sold_price, sold_description, sold_at, sold_requested_by, sold_status)
    NOTE: Alters tables in-place to add missing columns. SQLite ALTER TABLE only supports adding columns.
    """
    conn = get_db()
    cursor = conn.cursor()

    # ---------------------------
    # users table
    # ---------------------------
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # ---------------------------
    # properties table
    # ---------------------------
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            location TEXT NOT NULL,
            type TEXT NOT NULL,
            area REAL NOT NULL,
            bedrooms INTEGER NOT NULL,
            bathrooms INTEGER NOT NULL,
            price REAL NOT NULL,
            apartment_floors INTEGER,
            apartment_elevators INTEGER,
            apartment_unit_type TEXT,
            apartment_covered_parking TEXT,
            apartment_view TEXT,
            apartment_services_distance REAL,
            apartment_fire_alarm TEXT,
            apartment_cctv TEXT,
            apartment_security TEXT,
            villa_floors INTEGER,
            villa_view TEXT,
            villa_services_distance REAL,
            villa_private_garden TEXT,
            villa_private_swimming_pool TEXT,
            villa_outdoor_majlis TEXT,
            villa_covered_parking TEXT,
            villa_storage_room TEXT,
            villa_cctv_alarm_system TEXT,
            townhouse_floors INTEGER,
            townhouse_view TEXT,
            townhouse_services_distance REAL,
            townhouse_backyard TEXT,
            townhouse_covered_parking TEXT,
            townhouse_storage_room TEXT,
            townhouse_cctv_alarm_system TEXT,
            commercial_floor_number INTEGER,
            commercial_building_view TEXT,
            commercial_elevators INTEGER,
            commercial_reception_area TEXT,
            commercial_internet_speed REAL,
            commercial_staff_parking TEXT,
            commercial_visitor_parking TEXT,
            commercial_fire_alarm TEXT,
            commercial_security TEXT,
            description TEXT,
            image_url TEXT,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES users(id)
        )
    ''')

    # ---------------------------
    # inquiries table
    # ---------------------------
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (property_id) REFERENCES properties(id)
        )
    ''')

    # Ensure an admin account exists (insert default if not)
    cursor.execute("SELECT * FROM users WHERE email = 'admin@sasluxury.om'")
    if not cursor.fetchone():
        admin_password = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO users (name, email, phone, password, role)
            VALUES (?, ?, ?, ?, ?)
        ''', ('Admin', 'admin@sasluxury.om', '+968 1234 5678', admin_password, 'admin'))

    # ---------------------------
    # optional user columns (agent profile enhancements)
    # ---------------------------
    # Add these columns when missing so the app can store agent profile details
    if not column_exists(cursor, 'users', 'languages'):
        cursor.execute("ALTER TABLE users ADD COLUMN languages TEXT")
    if not column_exists(cursor, 'users', 'experience'):
        cursor.execute("ALTER TABLE users ADD COLUMN experience INTEGER")
    if not column_exists(cursor, 'users', 'bio'):
        cursor.execute("ALTER TABLE users ADD COLUMN bio TEXT")
    if not column_exists(cursor, 'users', 'Specialization_at'):
        cursor.execute("ALTER TABLE users ADD COLUMN Specialization_at TEXT")
    if not column_exists(cursor, 'users', 'short_description'):
        cursor.execute("ALTER TABLE users ADD COLUMN short_description TEXT")
    if not column_exists(cursor, 'users', 'star_sas'):
        cursor.execute("ALTER TABLE users ADD COLUMN star_sas INTEGER DEFAULT 0")

    # ---------------------------
    # sold-related property columns
    # ---------------------------
    # These will be used for sale approval flows (agent requests sale -> admin approves)
    if not column_exists(cursor, 'properties', 'sold_price'):
        cursor.execute("ALTER TABLE properties ADD COLUMN sold_price REAL")
    if not column_exists(cursor, 'properties', 'sold_description'):
        cursor.execute("ALTER TABLE properties ADD COLUMN sold_description TEXT")
    if not column_exists(cursor, 'properties', 'sold_at'):
        cursor.execute("ALTER TABLE properties ADD COLUMN sold_at TIMESTAMP")
    if not column_exists(cursor, 'properties', 'sold_requested_by'):
        cursor.execute("ALTER TABLE properties ADD COLUMN sold_requested_by INTEGER")
    if not column_exists(cursor, 'properties', 'sold_status'):
        # sold_status values: 'none' (default), 'sold_pending', 'sold'
        cursor.execute("ALTER TABLE properties ADD COLUMN sold_status TEXT DEFAULT 'none'")

    conn.commit()
    conn.close()


# Ensure database directory exists and initialize DB schema on startup
if not os.path.exists('database'):
    os.makedirs('database')
init_db()


# ========================================
# AUTHENTICATION DECORATORS
# ========================================

def login_required(f):
    """
    Decorator that ensures a user is logged in (session contains user_id).
    If not logged in, redirect to login with a flash message.
    """
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """
    Decorator that ensures the current user is an admin (session user_role == 'admin').
    If not an admin, redirect to home with a flash message.
    """
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('user_role') != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


def agent_required(f):
    """
    Decorator that ensures the current user is an agent (session user_role == 'agent').
    If not an agent, redirect to home with a flash message.
    """
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('user_role') != 'agent':
            flash('Agent access required', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

def yes_no(val):
    return val if val in ('Yes', 'No') else None
# ========================================
# PUBLIC ROUTES
# ========================================

@app.route('/')
def home():
    """
    Home page - show featured/approved properties.
    We only list properties whose status is 'approved' or 'sold'.
    """
    conn = get_db()
    properties = conn.execute('''
        SELECT * FROM properties 
        WHERE status = 'approved'
        UNION ALL
        SELECT * FROM properties WHERE status = 'sold'
        ORDER BY created_at DESC 
        LIMIT 6
    ''').fetchall()
    conn.close()
    return render_template('index.html', properties=properties)

@app.route('/sold')
def sold_properties():
    conn = sqlite3.connect('database/sasluxury.db')
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT * FROM properties WHERE status = 'sold'")
    sold = cur.fetchall()
    conn.close()
    return render_template('sold_properties.html', properties=sold)


@app.route('/properties')
def property_list():
    """
    List approved properties with optional filters:
      - type
      - location (LIKE search)
      - bedrooms (min)
      - price ranges
    Builds a simple parameterized SQL query to filter results.
    """
    conn = get_db()

    # GET parameters from querystring
    prop_type = request.args.get('prop_type', '')
    location = request.args.get('location', '')
    bedrooms = request.args.get('bedrooms', '')
    price_range = request.args.get('price_range', '')

    # Base query: only approved properties
    query = "SELECT * FROM properties WHERE status = 'approved'"
    query += " UNION ALL SELECT * FROM properties WHERE status = 'sold'"
    params = []

    if prop_type:
        query += " AND type = ?"
        params.append(prop_type)

    if location:
        query += " AND location LIKE ?"
        params.append(f'%{location}%')

    if bedrooms:
        # ensure integer conversion
        query += " AND bedrooms >= ?"
        params.append(int(bedrooms))

    if price_range:
        # currently using fixed buckets (adjust as needed)
        if price_range == '100000-300000':
            query += " AND price BETWEEN 100000 AND 300000"
        elif price_range == '300000-500000':
            query += " AND price BETWEEN 300000 AND 500000"
        elif price_range == '500000+':
            query += " AND price >= 500000"

    query += " ORDER BY created_at DESC"

    properties = conn.execute(query, params).fetchall()
    conn.close()

    return render_template('property_list.html', properties=properties)


@app.route('/property/<int:property_id>')
def property_detail(property_id):
    """
    Property detail page.
    If property not found, show error and redirect to property list.
    """
    conn = get_db()
    property = conn.execute('SELECT * FROM properties WHERE id = ?', (property_id,)).fetchone()
    conn.close()

    if not property:
        flash('Property not found', 'danger')
        return redirect(url_for('property_list'))

    return render_template('property_detail.html', property=property)


@app.route('/property/<int:property_id>/inquiry', methods=['POST'])
def send_inquiry(property_id):
    """
    Insert an inquiry into the inquiries table linked to the property.
    After insertion, redirect back to property detail with success flash.
    """
    name = request.form.get('name')
    email = request.form.get('email')
    message = request.form.get('message')

    conn = get_db()
    conn.execute('''
        INSERT INTO inquiries (property_id, name, email, message)
        VALUES (?, ?, ?, ?)
    ''', (property_id, name, email, message))
    conn.commit()
    conn.close()

    flash('Your inquiry has been sent successfully!', 'success')
    return redirect(url_for('property_detail', property_id=property_id))


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """
    Simple contact form page. (Currently only flashes success.)
    TODO: wire this to an email sending implementation (Flask-Mail or SMTP).
    """
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        subject = request.form['subject']
        message = request.form['message']
        # TODO: Send email to "21s20866@mec.edu.om"
        flash('Your message was sent successfully!', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/agent/<int:agent_id>', methods=['GET', 'POST'])
def agent_profile(agent_id):
    """
    Public agent profile page: shows agent details and their properties.
    Also computes total properties and how many are sold (checks both status and sold_status).
    """
    conn = get_db()
    agent = conn.execute("SELECT * FROM users WHERE id=? AND role='agent'", (agent_id,)).fetchone()
    properties = conn.execute("SELECT * FROM properties WHERE agent_id=? ORDER BY created_at DESC", (agent_id,)).fetchall()

    # Totals and sold count: count as sold if either status == 'sold' OR sold_status == 'sold'
    total_props = len(properties)
    sold_props = [p for p in properties if p['status'] == 'sold' or p['sold_status'] == 'sold']
    sold_count = len(sold_props)
    conn.close()
    return render_template('agent.html', agent=agent, properties=properties, total_props=total_props, sold_count=sold_count)


@app.route('/agent/<int:agent_id>/contact', methods=['POST'])
def contact_agent(agent_id):
    """
    Send a contact message to an agent.
    Currently this only flashes success — hook up real messaging/email later if needed.
    """
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    message = request.form['message']
    # TODO: implement email/notification to agent
    flash('Your message was sent to the agent!', 'success')
    return redirect(url_for('agent_profile', agent_id=agent_id))


@app.route('/agents')
def agents():
    """List all agents (users with role 'agent')."""
    conn = get_db()
    agents = conn.execute("SELECT * FROM users WHERE role='agent'").fetchall()
    conn.close()
    return render_template('agents.html', agents=agents)


# ========================================
# AUTHENTICATION ROUTES
# ========================================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """
    Register a new account. Accepts role 'user' or 'agent'.
    Validates required fields and ensures email uniqueness.
    """
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        role = request.form.get('role')

        # Input validation
        if not all([name, email, password, role]):
            flash('All fields are required', 'danger')
            return redirect(url_for('register'))

        if role not in ['user', 'agent']:
            flash('Invalid role selected', 'danger')
            return redirect(url_for('register'))

        # Check email uniqueness
        conn = get_db()
        existing_user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()

        if existing_user:
            flash('Email already registered', 'danger')
            conn.close()
            return redirect(url_for('register'))

        # Insert user with hashed password
        hashed_password = generate_password_hash(password)
        conn.execute('''
            INSERT INTO users (name, email, phone, password, role)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, email, phone, hashed_password, role))
        conn.commit()
        conn.close()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Log in a user by validating credentials (email + password).
    On success store user_id, user_name and user_role in session and redirect based on role.
    """
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']

            flash(f'Welcome back, {user["name"]}!', 'success')

            # Role-based redirect
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'agent':
                return redirect(url_for('agent_dashboard'))
            else:
                return redirect(url_for('home'))
        else:
            flash('Invalid email or password', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Clear session and log out the user."""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('home'))


# ========================================
# ADMIN ROUTES
# ========================================

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    """
    Admin dashboard:
      - core site stats (users, agents, properties, pending, sold)
      - pending properties list (for review)
      - commission/sales analysis per agent

    NOTE on sold logic:
      Properties are considered sold when either status == 'sold' OR sold_status == 'sold'
      (this supports agent-request / admin-approval flow).
      We fetch sold_props using this OR condition and then compute totals and commissions.
    """
    conn = get_db()

    # Core counts
    total_users = conn.execute("SELECT COUNT(*) as count FROM users WHERE role = 'user'").fetchone()['count']
    total_agents = conn.execute("SELECT COUNT(*) as count FROM users WHERE role = 'agent'").fetchone()['count']
    total_properties = conn.execute("SELECT COUNT(*) as count FROM properties").fetchone()['count']
    pending_properties = conn.execute("SELECT COUNT(*) as count FROM properties WHERE status = 'pending'").fetchone()['count']
    total_sold = conn.execute("SELECT COUNT(*) as count FROM properties WHERE status = 'sold' OR sold_status = 'sold'").fetchone()['count']

    # Pending properties with agent info (for admin to review)
    pending_list = conn.execute('''
        SELECT p.*, u.name as agent_name 
        FROM properties p
        JOIN users u ON p.agent_id = u.id
        WHERE p.status = 'pending'
        ORDER BY p.created_at DESC
    ''').fetchall()
    
     # --- Fetch sold property details ---
    sold_properties = conn.execute("""
        SELECT p.id, p.title, p.price, p.sold_price, p.location, p.sold_at, u.name AS agent_name
        FROM properties p
        LEFT JOIN users u ON p.agent_id = u.id
        WHERE p.status = 'sold'
        ORDER BY p.sold_at DESC
    """).fetchall()
    
    
    

    # Commission config (adjustable)
    COMMISSION_RATE = 0.0256  # default commission on sale amount
    AGENT_SPLIT = 0.75      # fraction of commission given to agent
    AGENCY_SPLIT = 0.25     # fraction of commission kept by company

    # Load agents and sold properties (sold if status='sold' OR sold_status='sold')
    agents = conn.execute("SELECT * FROM users WHERE role='agent'").fetchall()
    sold_props = conn.execute("SELECT * FROM properties WHERE status='sold' OR sold_status='sold'").fetchall()

    # Aggregate sales by agent. We treat sold_price if available; otherwise fallback to price.
    agents_analysis = []
    sales_by_agent = {}
    for agent in agents:
        sales_by_agent[agent['id']] = 0.0

    for p in sold_props:
        aid = p['agent_id']
        # prefer sold_price (actual sale amount), fallback to price
        sold_price = p['sold_price'] if p['sold_price'] is not None else p['price']
        if sold_price is None:
            sold_price = 0.0
        sales_by_agent[aid] = sales_by_agent.get(aid, 0.0) + float(sold_price)

    # Compute max_sales (for a normalized rating)
    max_sales = max(sales_by_agent.values()) if sales_by_agent else 0.0

    # Build per-agent analytics structure for the template
    for agent in agents:
        total_sales = sales_by_agent.get(agent['id'], 0.0)
        total_commission = total_sales * COMMISSION_RATE
        agent_commission = total_commission * AGENT_SPLIT
        agency_commission = total_commission * AGENCY_SPLIT
        sold_count = len([p for p in sold_props if p['agent_id'] == agent['id']])

        # Simple 1..10 rating scaled by total sales (guard max_sales == 0)
        if max_sales <= 0:
            rating = 1
        else:
            rating = round((total_sales / max_sales) * 9) + 1  # scaled into 1..10
            if rating < 1:
                rating = 1
            elif rating > 10:
                rating = 10

        agents_analysis.append({
            'name': agent['name'],
            'id': agent['id'],
            'sold_count': sold_count,
            'total_sales': total_sales,
            'total_commission': total_commission,
            'agent_commission': agent_commission,
            'agency_commission': agency_commission,
            'rating': rating,
            'star_specialized': agent['star_specialized'] if 'star_specialized' in agent.keys() else 0
        })

    # Sort by total_sales descending for display
    agents_analysis = sorted(agents_analysis, key=lambda x: x['total_sales'], reverse=True)

    conn.close()

    return render_template(
    'admin_dashboard.html',
    total_users=total_users,
    total_agents=total_agents,
    total_properties=total_properties,
    total_sold=total_sold,
    pending_properties=pending_properties,
    agents_analysis=agents_analysis,
    pending_list=pending_list,
    sold_properties=sold_properties
)


# ========================================
# ADMIN PROPERTIES LIST
# ========================================

@app.route('/admin/properties')
@login_required
@admin_required
def admin_properties():
    """
    Admin listing of all properties with agent names.
    Used for management, approve/reject and sale approval flows.
    """
    conn = get_db()
    properties = conn.execute('''
        SELECT p.*, u.name as agent_name 
        FROM properties p
        JOIN users u ON p.agent_id = u.id
        ORDER BY p.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_properties.html', properties=properties)


# --- ADMIN USERS LIST ---
@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Number of users per page
    
    conn = get_db()
    
    # Get total count of non-admin users
    total_users = conn.execute(
        "SELECT COUNT(*) as count FROM users WHERE role != 'admin'"
    ).fetchone()['count']
    
    # Calculate offset
    offset = (page - 1) * per_page
    
    # Get paginated users
    users = conn.execute("""
        SELECT * FROM users 
        WHERE role != 'admin'
        ORDER BY 
            CASE role 
                WHEN 'user' THEN 1 
                WHEN 'agent' THEN 2 
                ELSE 3 
            END,
            created_at DESC
        LIMIT ? OFFSET ?
    """, (per_page, offset)).fetchall()
    
    # Calculate total pages
    total_pages = (total_users + per_page - 1) // per_page
    
    conn.close()
    return render_template(
        'admin_users.html',
        users=users,
        page=page,
        total_pages=total_pages,
        max=max,
        min=min
    )


# ========================================
# ADMIN User LIST
# ========================================

@app.route('/admin/user/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_user(user_id):
    """Admin can edit user details."""
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ? AND role != 'admin'", (user_id,)).fetchone()
    
    if not user:
        conn.close()
        flash('User not found.', 'danger')
        return redirect(url_for('admin_users'))

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        role = request.form.get('role')
        
        conn.execute("""
            UPDATE users 
            SET name=?, email=?, phone=?, role=?
            WHERE id=?
        """, (name, email, phone, role, user_id))
        
        conn.commit()
        conn.close()
        flash('User updated successfully!', 'success')
        return redirect(url_for('admin_users'))

    conn.close()
    return render_template('admin_edit_user.html', user=user)

@app.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(user_id):
    """Admin can delete a user account."""
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ? AND role != 'admin'", (user_id,)).fetchone()
    
    if not user:
        conn.close()
        flash('User not found.', 'danger')
        return redirect(url_for('admin_users'))
        
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    
    flash('User deleted successfully.', 'success')
    return redirect(url_for('admin_users'))



# ========================================
# ADMIN APPROVE PROPERTIES/REJECT/SOLD ROUTES
# ========================================

@app.route('/admin/property/<int:property_id>/approve', methods=['POST'])
@login_required
@admin_required
def admin_approve_property(property_id):
    """
    Admin approves a property (sets status = 'approved').
    This endpoint expects to be called as a POST from the admin UI.
    """
    conn = get_db()
    conn.execute("UPDATE properties SET status = 'approved' WHERE id = ?", (property_id,))
    conn.commit()
    conn.close()
    flash('Property approved successfully!', 'success')
    return redirect(url_for('admin_dashboard'))


# --- ADMIN REJECT PROPERTY ---
@app.route('/admin/property/<int:property_id>/reject', methods=['POST'])
@login_required
@admin_required
def admin_reject_property(property_id):
    """Admin rejects a property (sets status = 'rejected')."""
    conn = get_db()
    conn.execute("UPDATE properties SET status = 'rejected' WHERE id = ?", (property_id,))
    conn.commit()
    conn.close()
    flash('Property rejected.', 'info')
    return redirect(url_for('admin_dashboard'))


# --- ADMIN APPROVE SALE (when agent requested to mark sold) ---
@app.route('/admin/property/<int:property_id>/approve-sale', methods=['POST'])
@login_required
@admin_required
def admin_approve_sale(property_id):
    """
    Admin approves a sale request submitted by an agent.
    This finalizes the sale by:
      - setting status='sold' and sold_status='sold'
      - optionally saving sold_price and sold_description
      - setting sold_at timestamp (UTC)
    """
    conn = get_db()
    # Admin can optionally override sold_price and add sold_description
    sold_price = request.form.get('sold_price')
    sold_description = request.form.get('sold_description')
    sold_price_val = None
    if sold_price:
        try:
            sold_price_val = float(sold_price)
        except:
            sold_price_val = None

    now = datetime.utcnow().isoformat()
    if sold_price_val is not None:
        conn.execute('''
            UPDATE properties
            SET status='sold', sold_status='sold', sold_price=?, sold_description=?, sold_at=?
            WHERE id = ?
        ''', (sold_price_val, sold_description, now, property_id))
    else:
        # Keep existing sold_price if it exists; otherwise mark sold and save description/time
        conn.execute('''
            UPDATE properties
            SET status='sold', sold_status='sold', sold_description=?, sold_at=?
            WHERE id = ?
        ''', (sold_description, now, property_id))
    conn.commit()
    conn.close()
    flash('Sale approved and property marked as SOLD.', 'success')
    return redirect(url_for('admin_properties'))


# --- ADMIN REJECT SALE REQUEST ---
@app.route('/admin/property/<int:property_id>/reject-sale', methods=['POST'])
@login_required
@admin_required
def admin_reject_sale(property_id):
    """
    Admin rejects a pending sale request.
    Reverts sale-related fields: sold_status -> 'none', clears sold_description, sold_price, and sold_requested_by.
    Keeps property status as-is (typically 'approved').
    """
    conn = get_db()
    conn.execute('''
        UPDATE properties
        SET sold_status='none', sold_description=NULL, sold_price=NULL, sold_requested_by=NULL
        WHERE id = ?
    ''', (property_id,))
    conn.commit()
    conn.close()
    flash('Sale request rejected.', 'info')
    return redirect(url_for('admin_properties'))


# ========================================
# --- ADMIN EDIT PROPERTY ---
# ========================================

@app.route('/admin/property/<int:property_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_property(property_id):
    """
    Admin can edit property fields (title, price, location, type, area, bedrooms, bathrooms, status, description, apartment_floors, apartment_elevators, apartment_unit_type, apartment_covered_parking, apartment_view, apartment_services_distance, apartment_fire_alarm, apartment_cctv, apartment_security, villa_floors, villa_view, villa_services_distance, villa_private_garden, villa_private_swimming_pool, villa_outdoor_majlis, villa_covered_parking, villa_storage_room, villa_cctv_alarm_system, townhouse_floors, townhouse_view, townhouse_services_distance, townhouse_backyard, townhouse_covered_parking, townhouse_storage_room, townhouse_cctv_alarm_system, commercial_floor_number, commercial_building_view, commercial_elevators, commercial_reception_area, commercial_internet_speed, commercial_staff_parking, commercial_visitor_parking, commercial_fire_alarm, commercial_security).
    Uses safe fallbacks when form fields are missing to prevent NOT NULL errors.
    """
    conn = get_db()
    property = conn.execute("SELECT * FROM properties WHERE id = ?", (property_id,)).fetchone()

    if not property:
        conn.close()
        flash('Property not found.', 'danger')
        return redirect(url_for('admin_properties'))

    if request.method == 'POST':
        # Use request.form.get(key, fallback) so missing fields won't overwrite with None
        title = request.form.get('title')
        price = request.form.get('price')
        location = request.form.get('location')
        prop_type = request.form.get('prop_type')  # fallback to stored type
        area = request.form.get('area')
        bedrooms = request.form.get('bedrooms')
        bathrooms = request.form.get('bathrooms')
        status = request.form.get('status')
        description = request.form.get('description')
        apartment_floors = request.form.get('apartment_floors')
        apartment_elevators = request.form.get('apartment_elevators')
        apartment_unit_type = request.form.get('apartment_unit_type')
        apartment_covered_parking = request.form.get('apartment_covered_parking')
        apartment_view = request.form.get('apartment_view')
        apartment_services_distance = request.form.get('apartment_services_distance')
        apartment_fire_alarm = request.form.get('apartment_fire_alarm')
        apartment_cctv = request.form.get('apartment_cctv')
        apartment_security = request.form.get('apartment_security')
        villa_floors = request.form.get('villa_floors')
        villa_view = request.form.get('villa_view')
        villa_services_distance = request.form.get('villa_services_distance')
        villa_private_garden = request.form.get('villa_private_garden')
        villa_private_swimming_pool = request.form.get('villa_private_swimming_pool')
        villa_outdoor_majlis = request.form.get('villa_outdoor_majlis')
        villa_covered_parking = request.form.get('villa_covered_parking')
        villa_storage_room = request.form.get('villa_storage_room')
        villa_cctv_alarm_system = request.form.get('villa_cctv_alarm_system')
        townhouse_floors = request.form.get('townhouse_floors')
        townhouse_view = request.form.get('townhouse_view')
        townhouse_services_distance = request.form.get('townhouse_services_distance')
        townhouse_backyard = request.form.get('townhouse_backyard')
        townhouse_covered_parking = request.form.get('townhouse_covered_parking')
        townhouse_storage_room = request.form.get('townhouse_storage_room')
        townhouse_cctv_alarm_system = request.form.get('townhouse_cctv_alarm_system')
        commercial_floor_number = request.form.get('commercial_floor_number')
        commercial_building_view = request.form.get('commercial_building_view')
        commercial_elevators = request.form.get('commercial_elevators')
        commercial_reception_area = request.form.get('commercial_reception_area')
        commercial_internet_speed = request.form.get('commercial_internet_speed')
        commercial_staff_parking = request.form.get('commercial_staff_parking')
        commercial_visitor_parking = request.form.get('commercial_visitor_parking')
        commercial_fire_alarm = request.form.get('commercial_fire_alarm')
        commercial_security = request.form.get('commercial_security')
            

        # Normalize numeric types safely
        try:
            price_val = float(price)
        except (ValueError, TypeError):
            price_val = property['price']

        # Update the record (fields matched to table definition)
        conn.execute("""
            UPDATE properties
            SET title=?, price=?, location=?, type=?, area=?, bedrooms=?, bathrooms=?, status=?, description=?, apartment_floors=?, apartment_elevators=?, apartment_unit_type=?, apartment_covered_parking=?, apartment_view=?, apartment_services_distance=?, apartment_fire_alarm=?, apartment_cctv=?, apartment_security=?, villa_floors=?, villa_view=?, villa_services_distance=?, villa_private_garden=?, villa_private_swimming_pool=?, villa_outdoor_majlis=?, villa_covered_parking=?, villa_storage_room=?, villa_cctv_alarm_system=?, townhouse_floors=?, townhouse_view=?, townhouse_services_distance=?, townhouse_backyard=?, townhouse_covered_parking=?, townhouse_storage_room=?, townhouse_cctv_alarm_system=?,
            commercial_floor_number=?,
            commercial_building_view=?,
            commercial_elevators=?,
            commercial_reception_area=?,
            commercial_internet_speed=?,
            commercial_staff_parking=?,
            commercial_visitor_parking=?,
            commercial_fire_alarm=?,
            commercial_security=?
            WHERE id=?
        """, (title, price_val, location, prop_type, area, bedrooms, bathrooms, status, description, apartment_floors, apartment_elevators, apartment_unit_type, apartment_covered_parking, apartment_view, apartment_services_distance, apartment_fire_alarm, apartment_cctv, apartment_security, villa_floors, villa_view, villa_services_distance, villa_private_garden, villa_private_swimming_pool, villa_outdoor_majlis, villa_covered_parking, villa_storage_room, villa_cctv_alarm_system, townhouse_floors, townhouse_view, townhouse_services_distance, townhouse_backyard, townhouse_covered_parking, townhouse_storage_room, townhouse_cctv_alarm_system, commercial_floor_number, commercial_building_view, commercial_elevators,
              commercial_reception_area,
              commercial_internet_speed,
              commercial_staff_parking,
              commercial_visitor_parking,
              commercial_fire_alarm,
              commercial_security,
              property_id))

        conn.commit()
        conn.close()
        flash('Property updated successfully!', 'success')
        return redirect(url_for('admin_properties'))

    conn.close()
    return render_template('admin_edit_property.html', property=property)


# --- ADMIN DELETE PROPERTY ---
@app.route('/admin/property/<int:property_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_property(property_id):
    """Admin may delete a property from the database."""
    conn = get_db()
    conn.execute("DELETE FROM properties WHERE id=?", (property_id,))
    conn.commit()
    conn.close()
    flash('Property deleted.', 'info')
    return redirect(url_for('admin_properties'))


# --- ADMIN AGENTS PAGE ---
@app.route('/admin/agents')
@login_required
@admin_required
def admin_agents():
    """List agents for admin management (toggle star, edit, delete)."""
    conn = get_db()
    agents = conn.execute("SELECT * FROM users WHERE role='agent' ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template('admin_agents.html', agents=agents)


# --- ADMIN EDIT AGENT ---
@app.route('/admin/agent/<int:agent_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_edit_agent(agent_id):
    """
    Admin can edit agent profile fields:
      - name, phone, Specialization_at, languages, experience, bio, short_description, star_sas
    """
    conn = get_db()
    agent = conn.execute("SELECT * FROM users WHERE id = ?", (agent_id,)).fetchone()
    if request.method == 'POST':
        name = request.form.get('name')
        phone = request.form.get('phone')
        Specialization_at = request.form.get('Specialization_at')
        languages = request.form.get('languages')
        experience = request.form.get('experience')
        bio = request.form.get('bio')
        short_description = request.form.get('short_description')
        star_sas = request.form.get('star_sas')
        try:
            experience_val = int(experience) if experience else None
        except:
            experience_val = None

        conn.execute("UPDATE users SET name=?, phone=?, Specialization_at=?, languages=?, experience=?, bio=?, short_description=?, star_sas=? WHERE id=?",
                     (name, phone, Specialization_at, languages, experience_val, bio, short_description, star_sas, agent_id))
        conn.commit()
        conn.close()
        flash('Agent updated!', 'success')
        return redirect(url_for('admin_agents'))
    conn.close()
    return render_template('admin_edit_agent.html', agent=agent)


# --- ADMIN DELETE AGENT ---
@app.route('/admin/agent/<int:agent_id>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_agent(agent_id):
    """Remove an agent account (admin only)."""
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id=?", (agent_id,))
    conn.commit()
    conn.close()
    flash('Agent deleted.', 'info')
    return redirect(url_for('admin_agents'))


# --- ADMIN ADD USER/AGENT/PROPERTY ---
@app.route('/admin/add-user', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_user():
    """
    Admin endpoint to add a user or agent.
    Accepts agent profile fields and stores hashed password.
    """
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        role = request.form.get('role')
        Specialization_at = request.form.get('Specialization_at')
        languages = request.form.get('languages')
        experience = request.form.get('experience')
        bio = request.form.get('bio')
        short_description = request.form.get('short_description')
        star_sas = request.form.get('star_sas')
        try:
            exp_val = int(experience) if experience else None
        except:
            exp_val = None
        hashed = generate_password_hash(password)

        conn = get_db()
        conn.execute('''
            INSERT INTO users (name, email, phone, password, role, Specialization_at, languages, experience, bio, short_description, star_sas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (name, email, phone, hashed, role, languages, exp_val, bio, short_description, star_sas))
        conn.commit()
        conn.close()
        flash('User/Agent added!', 'success')
        return redirect(url_for('admin_users'))
    return render_template('admin_add_user.html')


@app.route('/admin/add-property', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_add_property():
    """
    Admin can add a property and assign it to an agent directly.
    New properties added by admin are approved immediately (status = 'approved').
    """
    if request.method == 'POST':
        agent_id = request.form.get('agent_id')
        title = request.form.get('title')
        location = request.form.get('location')
        prop_type = request.form.get('prop_type')
        area = request.form.get('area')
        bedrooms = request.form.get('bedrooms')
        bathrooms = request.form.get('bathrooms')
        status = request.form.get('status')
        price = request.form.get('price')
        description = request.form.get('description')
        apartment_floors = request.form.get('apartment_floors')
        apartment_elevators = request.form.get('apartment_elevators')
        apartment_unit_type = request.form.get('apartment_unit_type')
        apartment_covered_parking = request.form.get('apartment_covered_parking')
        apartment_view = request.form.get('apartment_view')
        apartment_services_distance = request.form.get('apartment_services_distance')
        apartment_fire_alarm = request.form.get('apartment_fire_alarm')
        apartment_cctv = request.form.get('apartment_cctv')
        apartment_security = request.form.get('apartment_security')
        villa_floors = request.form.get('villa_floors')
        villa_view = request.form.get('villa_view')
        villa_services_distance = request.form.get('villa_services_distance')
        villa_private_garden = request.form.get('villa_private_garden')
        villa_private_swimming_pool = request.form.get('villa_private_swimming_pool')
        villa_outdoor_majlis = request.form.get('villa_outdoor_majlis')
        villa_covered_parking = request.form.get('villa_covered_parking')
        villa_storage_room = request.form.get('villa_storage_room')
        villa_cctv_alarm_system = request.form.get('villa_cctv_alarm_system')
        townhouse_floors = request.form.get('townhouse_floors')
        townhouse_view = request.form.get('townhouse_view')
        townhouse_services_distance = request.form.get('townhouse_services_distance')
        townhouse_backyard = request.form.get('townhouse_backyard')
        townhouse_covered_parking = request.form.get('townhouse_covered_parking')
        townhouse_storage_room = request.form.get('townhouse_storage_room')
        townhouse_cctv_alarm_system = request.form.get('townhouse_cctv_alarm_system')
        commercial_floor_number = request.form.get('commercial_floor_number')
        commercial_building_view = request.form.get('commercial_building_view')
        commercial_elevators = request.form.get('commercial_elevators')
        commercial_reception_area = request.form.get('commercial_reception_area')
        commercial_internet_speed = request.form.get('commercial_internet_speed')
        commercial_staff_parking = request.form.get('commercial_staff_parking')
        commercial_visitor_parking = request.form.get('commercial_visitor_parking')
        commercial_fire_alarm = request.form.get('commercial_fire_alarm')
        commercial_security = request.form.get('commercial_security')




        conn = get_db()
        conn.execute('''
            INSERT INTO properties (agent_id, title, location, type, area, bedrooms, bathrooms, price, status, description, apartment_floors,
                                    apartment_elevators, apartment_unit_type, apartment_covered_parking,
                                    apartment_view, apartment_services_distance, apartment_fire_alarm,
                                    apartment_cctv, apartment_security,
                                    villa_floors, villa_view, villa_services_distance,
                                    villa_private_garden, villa_private_swimming_pool,
                                    villa_outdoor_majlis, villa_covered_parking,
                                    villa_storage_room, villa_cctv_alarm_system,
                                    townhouse_floors, townhouse_view,
                                    townhouse_services_distance,
                                    townhouse_backyard,
                                    townhouse_covered_parking,
                                    townhouse_storage_room,
                                    townhouse_cctv_alarm_system,
                                    commercial_floor_number, commercial_building_view,
                                    commercial_elevators, commercial_reception_area,
                                    commercial_internet_speed, commercial_staff_parking,
                                    commercial_visitor_parking, commercial_fire_alarm, commercial_security)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (agent_id, title, location, prop_type, area, bedrooms, bathrooms, price, status, description,
              apartment_floors, apartment_elevators, apartment_unit_type, apartment_covered_parking, apartment_view,
              apartment_services_distance, apartment_fire_alarm, apartment_cctv, apartment_security,
              villa_floors, villa_view, villa_services_distance,
              villa_private_garden, villa_private_swimming_pool,
              villa_outdoor_majlis, villa_covered_parking,
              villa_storage_room, villa_cctv_alarm_system,
              townhouse_floors, townhouse_view,
              townhouse_services_distance,
              townhouse_backyard,
              townhouse_covered_parking,
              townhouse_storage_room,
              townhouse_cctv_alarm_system,
              commercial_floor_number, commercial_building_view,
              commercial_elevators, commercial_reception_area,
              commercial_internet_speed, commercial_staff_parking,
              commercial_visitor_parking, commercial_fire_alarm, commercial_security))
        conn.commit()
        conn.close()
        flash('Property added by admin!', 'success')
        return redirect(url_for('admin_properties'))

    # Provide list of agents for assignment in the add-property form
    conn = get_db()
    agents = conn.execute("SELECT id, name FROM users WHERE role='agent'").fetchall()
    conn.close()
    return render_template('admin_add_property.html', agents=agents)


# --- ADMIN toggle star specialized (luxury) ---
@app.route('/admin/agent/<int:agent_id>/toggle-star', methods=['POST'])
@login_required
@admin_required
def admin_toggle_star(agent_id):
    """
    Simple toggle endpoint to flip the agent's star_specialized flag.
    Useful to mark highlighted/luxury agents.
    """
    conn = get_db()
    agent = conn.execute("SELECT * FROM users WHERE id = ?", (agent_id,)).fetchone()
    if not agent:
        conn.close()
        flash('Agent not found', 'danger')
        return redirect(url_for('admin_agents'))
    current = agent.get('star_specialized') or 0
    new_val = 0 if current == 1 else 1
    conn.execute("UPDATE users SET star_specialized = ? WHERE id = ?", (new_val, agent_id))
    conn.commit()
    conn.close()
    flash('Agent specialization star updated', 'success')
    return redirect(url_for('admin_agents'))


# ========================================
# AGENT ROUTES
# ========================================

@app.route('/agent/dashboard')
@login_required
@agent_required
def agent_dashboard():
    """
    Dashboard for logged-in agent showing:
      - counts (total, approved, pending)
      - inquiries count
      - sold properties count and totals (sold_price or price fallback)
      - simple commission math
    """
    conn = get_db()

    total_properties = conn.execute(
        "SELECT COUNT(*) as count FROM properties WHERE agent_id = ?",
        (session['user_id'],)
    ).fetchone()['count']

    approved_properties = conn.execute(
        "SELECT COUNT(*) as count FROM properties WHERE agent_id = ? AND status = 'approved'",
        (session['user_id'],)
    ).fetchone()['count']

    pending_properties = conn.execute(
        "SELECT COUNT(*) as count FROM properties WHERE agent_id = ? AND status = 'pending'",
        (session['user_id'],)
    ).fetchone()['count']

    total_inquiries = conn.execute('''
        SELECT COUNT(*) as count FROM inquiries 
        WHERE property_id IN (SELECT id FROM properties WHERE agent_id = ?)
    ''', (session['user_id'],)).fetchone()['count']

    # Sold properties for this agent - considers both status='sold' and sold_status='sold'
    sold_props = conn.execute('''
        SELECT * FROM properties WHERE agent_id = ? AND (status = 'sold' OR sold_status = 'sold')
    ''', (session['user_id'],)).fetchall()
    sold_count = len(sold_props)

    # Sum sold values; prefer sold_price if present, otherwise fallback to listing price
    total_sales_value = sum([p['sold_price'] if p['sold_price'] is not None else p['price'] or 0 for p in sold_props])

    # Commission calculation (same constants as admin)
    COMMISSION_RATE = 0.02
    AGENT_SPLIT = 0.75
    AGENCY_SPLIT = 0.25
    total_commission = total_sales_value * COMMISSION_RATE
    agent_commission = total_commission * AGENT_SPLIT
    agency_commission = total_commission * AGENCY_SPLIT

    properties = conn.execute(
        "SELECT * FROM properties WHERE agent_id = ? ORDER BY created_at DESC LIMIT 10",
        (session['user_id'],)
    ).fetchall()

    # agent profile fields (languages, experience, etc are available if present)
    agent = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()

    conn.close()

    return render_template('agent_dashboard.html',
                         total_properties=total_properties,
                         approved_properties=approved_properties,
                         pending_properties=pending_properties,
                         total_inquiries=total_inquiries,
                         sold_count=sold_count,
                         total_sales_value=total_sales_value,
                         total_commission=total_commission,
                         agent_commission=agent_commission,
                         agency_commission=agency_commission,
                         properties=properties,
                         agent=agent)

# =======================================
#  AGENT ROUTES – SQLite Compatible
# =======================================

# --------------------------
# Agent – My Properties Page
# --------------------------
@app.route('/agent/properties')
@login_required
@agent_required
def agent_properties():
    """Display all properties for the logged-in agent."""
    conn = get_db()
    try:
        properties = conn.execute(
            "SELECT * FROM properties WHERE agent_id = ? ORDER BY created_at DESC",
            (session['user_id'],)
        ).fetchall()
    finally:
        conn.close()

    return render_template('agent_properties.html', properties=properties)


# --------------------------
# Add Property
# --------------------------
@app.route('/agent/add-property', methods=['GET', 'POST'])
@login_required
@agent_required
def add_property():
    ai_estimate = None

    if request.method == 'POST':
        action = request.form.get('action')

        # ---- COMMON FIELDS ----
        title = request.form.get('title')
        location = request.form.get('location')
        prop_type = request.form.get('prop_type')
        description = request.form.get('description')
        image_url = request.form.get('image_url')

        area = float(request.form.get('area', 0) or 0)
        bedrooms = int(request.form.get('bedrooms', 0) or 0)
        bathrooms = int(request.form.get('bathrooms', 0) or 0)
        price = float(request.form.get('price', 0) or 0)

        # ---- APARTMENT ----
        apartment_floors = request.form.get('apartment_floors')
        apartment_elevators = request.form.get('apartment_elevators')
        apartment_unit_type = request.form.get('apartment_unit_type')
        apartment_covered_parking = yes_no(request.form.get('apartment_covered_parking'))
        apartment_view = request.form.get('apartment_view')
        apartment_services_distance = request.form.get('apartment_services_distance')
        apartment_fire_alarm = yes_no(request.form.get('apartment_fire_alarm'))
        apartment_cctv = yes_no(request.form.get('apartment_cctv'))
        apartment_security = yes_no(request.form.get('apartment_security'))

        # ---- VILLA ----
        villa_floors = request.form.get('villa_floors')
        villa_view = request.form.get('villa_view')
        villa_services_distance = request.form.get('villa_services_distance')
        villa_private_garden = yes_no(request.form.get('villa_private_garden'))
        villa_private_swimming_pool = yes_no(request.form.get('villa_private_swimming_pool'))
        villa_outdoor_majlis = yes_no(request.form.get('villa_outdoor_majlis'))
        villa_covered_parking = yes_no(request.form.get('villa_covered_parking'))
        villa_storage_room = yes_no(request.form.get('villa_storage_room'))
        villa_cctv_alarm_system = yes_no(request.form.get('villa_cctv_alarm_system'))

        # ---- TOWNHOUSE ----
        townhouse_floors = request.form.get('townhouse_floors')
        townhouse_view = request.form.get('townhouse_view')
        townhouse_services_distance = request.form.get('townhouse_services_distance')
        townhouse_backyard = yes_no(request.form.get('townhouse_backyard'))
        townhouse_covered_parking = yes_no(request.form.get('townhouse_covered_parking'))
        townhouse_storage_room = yes_no(request.form.get('townhouse_storage_room'))
        townhouse_cctv_alarm_system = yes_no(request.form.get('townhouse_cctv_alarm_system'))

        # ---- COMMERCIAL ----
        commercial_floor_number = request.form.get('commercial_floor_number')
        commercial_building_view = request.form.get('commercial_building_view')
        commercial_elevators = request.form.get('commercial_elevators')
        commercial_reception_area = yes_no(request.form.get('commercial_reception_area'))
        commercial_internet_speed = request.form.get('commercial_internet_speed')
        commercial_staff_parking = yes_no(request.form.get('commercial_staff_parking'))
        commercial_visitor_parking = yes_no(request.form.get('commercial_visitor_parking'))
        commercial_fire_alarm = yes_no(request.form.get('commercial_fire_alarm'))
        commercial_security = yes_no(request.form.get('commercial_security'))

        # ---- AI ESTIMATE ----
        if action == 'estimate':
            from AI.price_estimator import predict_price
            ai_estimate = predict_price(area, bedrooms, bathrooms, location, prop_type)
            return render_template(
                'add_property.html',
                ai_estimate=ai_estimate,
                title=title,
                location=location,
                prop_type=prop_type,
                area=area,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                description=description,
                price=price
            )

        # ---- SAVE PROPERTY ----
        if action == 'save':
            conn = get_db()

            # Use a dictionary to simplify insertion
            property_data = {
                "agent_id": session['user_id'],
                "title": title,
                "location": location,
                "type": prop_type,
                "area": area,
                "bedrooms": bedrooms,
                "bathrooms": bathrooms,
                "price": price,
                "description": description,
                "image_url": image_url,

                "apartment_floors": apartment_floors,
                "apartment_elevators": apartment_elevators,
                "apartment_unit_type": apartment_unit_type,
                "apartment_covered_parking": apartment_covered_parking,
                "apartment_view": apartment_view,
                "apartment_services_distance": apartment_services_distance,
                "apartment_fire_alarm": apartment_fire_alarm,
                "apartment_cctv": apartment_cctv,
                "apartment_security": apartment_security,

                "villa_floors": villa_floors,
                "villa_view": villa_view,
                "villa_services_distance": villa_services_distance,
                "villa_private_garden": villa_private_garden,
                "villa_private_swimming_pool": villa_private_swimming_pool,
                "villa_outdoor_majlis": villa_outdoor_majlis,
                "villa_covered_parking": villa_covered_parking,
                "villa_storage_room": villa_storage_room,
                "villa_cctv_alarm_system": villa_cctv_alarm_system,

                "townhouse_floors": townhouse_floors,
                "townhouse_view": townhouse_view,
                "townhouse_services_distance": townhouse_services_distance,
                "townhouse_backyard": townhouse_backyard,
                "townhouse_covered_parking": townhouse_covered_parking,
                "townhouse_storage_room": townhouse_storage_room,
                "townhouse_cctv_alarm_system": townhouse_cctv_alarm_system,

                "commercial_floor_number": commercial_floor_number,
                "commercial_building_view": commercial_building_view,
                "commercial_elevators": commercial_elevators,
                "commercial_reception_area": commercial_reception_area,
                "commercial_internet_speed": commercial_internet_speed,
                "commercial_staff_parking": commercial_staff_parking,
                "commercial_visitor_parking": commercial_visitor_parking,
                "commercial_fire_alarm": commercial_fire_alarm,
                "commercial_security": commercial_security
            }

            columns = ', '.join(property_data.keys())
            placeholders = ', '.join('?' * len(property_data))
            values = tuple(property_data.values())
            conn.execute(f'INSERT INTO properties ({columns}) VALUES ({placeholders})', values)
            conn.commit()
            conn.close()

            flash('Property added successfully! Waiting for admin approval.', 'success')
            return redirect(url_for('agent_dashboard'))

    return render_template('add_property.html', ai_estimate=ai_estimate)





# --------------------------
# Edit Property
# --------------------------
@app.route('/agent/property/<int:property_id>/edit', methods=['GET', 'POST'])
@login_required
@agent_required
def edit_property(property_id):
    """Agent edits their property; verifies ownership."""
    conn = get_db()
    property = conn.execute(
        "SELECT * FROM properties WHERE id = ? AND agent_id = ?",
        (property_id, session['user_id'])
    ).fetchone()

    if not property:
        conn.close()
        flash('Property not found or access denied', 'danger')
        return redirect(url_for('agent_properties'))

    if request.method == 'POST':
        title = request.form.get('title')
        location = request.form.get('location')
        prop_type = request.form.get('prop_type')
        area = float(request.form.get('area', 0))
        bedrooms = int(request.form.get('bedrooms', 0))
        bathrooms = int(request.form.get('bathrooms', 0))
        price = float(request.form.get('price', 0))
        description = request.form.get('description')
        apartment_floors = request.form.get('apartment_floors')
        apartment_elevators = request.form.get('apartment_elevators')
        apartment_unit_type = request.form.get('apartment_unit_type')
        apartment_covered_parking = request.form.get('apartment_covered_parking')
        apartment_view = request.form.get('apartment_view')
        apartment_services_distance = request.form.get('apartment_services_distance')
        apartment_fire_alarm = request.form.get('apartment_fire_alarm')
        apartment_cctv = request.form.get('apartment_cctv')
        apartment_security = request.form.get('apartment_security')
        villa_floors = request.form.get('villa_floors')
        villa_view = request.form.get('villa_view')
        villa_services_distance = request.form.get('villa_services_distance')
        villa_private_garden = request.form.get('villa_private_garden')
        villa_private_swimming_pool = request.form.get('villa_private_swimming_pool')
        villa_outdoor_majlis = request.form.get('villa_outdoor_majlis')
        villa_covered_parking = request.form.get('villa_covered_parking')
        villa_storage_room = request.form.get('villa_storage_room')
        villa_cctv_alarm_system = request.form.get('villa_cctv_alarm_system')
        townhouse_floors = request.form.get('townhouse_floors')
        townhouse_view = request.form.get('townhouse_view')
        townhouse_services_distance = request.form.get('townhouse_services_distance')
        townhouse_backyard = request.form.get('townhouse_backyard')
        townhouse_covered_parking = request.form.get('townhouse_covered_parking')
        townhouse_storage_room = request.form.get('townhouse_storage_room')
        townhouse_cctv_alarm_system = request.form.get('townhouse_cctv_alarm_system')
        commercial_floor_number = request.form.get('commercial_floor_number')
        commercial_building_view = request.form.get('commercial_building_view')
        commercial_elevators = request.form.get('commercial_elevators')
        commercial_reception_area = request.form.get('commercial_reception_area')
        commercial_internet_speed = request.form.get('commercial_internet_speed')
        commercial_staff_parking = request.form.get('commercial_staff_parking')
        commercial_visitor_parking = request.form.get('commercial_visitor_parking')
        commercial_fire_alarm = request.form.get('commercial_fire_alarm')
        commercial_security = request.form.get('commercial_security')

        conn.execute('''
            UPDATE properties 
            SET title=?, location=?, type=?, area=?, bedrooms=?, bathrooms=?, price=?, description=?, apartment_floors=?,
                apartment_elevators=?, apartment_unit_type=?, apartment_covered_parking=?,
                apartment_view=?, apartment_services_distance=?, apartment_fire_alarm=?,
                apartment_cctv=?, apartment_security=?,
                villa_floors=?, villa_view=?, villa_services_distance=?,
                villa_private_garden=?, villa_private_swimming_pool=?, villa_outdoor_majlis=?,
                villa_covered_parking=?, villa_storage_room=?, villa_cctv_alarm_system=?,
                townhouse_floors=?, townhouse_view=?, townhouse_services_distance=?,
                townhouse_backyard=?, townhouse_covered_parking=?, townhouse_storage_room=?,
                townhouse_cctv_alarm_system=?, commercial_floor_number=?, commercial_building_view=?,
                commercial_elevators=?, commercial_reception_area=?, commercial_internet_speed=?,
                commercial_staff_parking=?, commercial_visitor_parking=?, commercial_fire_alarm=?,
                commercial_security=?
            WHERE id=?
        ''', (title, location, prop_type, area, bedrooms, bathrooms, price, description, apartment_floors,
               apartment_elevators, apartment_unit_type, apartment_covered_parking,
               apartment_view, apartment_services_distance, apartment_fire_alarm,
               apartment_cctv, apartment_security,
               villa_floors, villa_view, villa_services_distance,
               villa_private_garden, villa_private_swimming_pool, villa_outdoor_majlis,
               villa_covered_parking, villa_storage_room, villa_cctv_alarm_system,
               townhouse_floors, townhouse_view, townhouse_services_distance,
               townhouse_backyard, townhouse_covered_parking, townhouse_storage_room,
               townhouse_cctv_alarm_system, commercial_floor_number, commercial_building_view,
               commercial_elevators, commercial_reception_area, commercial_internet_speed,
               commercial_staff_parking, commercial_visitor_parking, commercial_fire_alarm,
               commercial_security, property_id))
        conn.commit()
        conn.close()

        flash('Property updated successfully!', 'success')
        return redirect(url_for('agent_properties'))

    conn.close()
    return render_template('edit_property.html', property=property)



# --------------------------
# Delete Property
# --------------------------
@app.route('/agent/property/<int:property_id>/delete', methods=['POST'])
@login_required
@agent_required
def delete_property(property_id):
    """Agent deletes their property."""
    conn = get_db()
    property = conn.execute(
        "SELECT * FROM properties WHERE id = ? AND agent_id = ?",
        (property_id, session['user_id'])
    ).fetchone()

    if property:
        conn.execute("DELETE FROM properties WHERE id = ?", (property_id,))
        conn.commit()
        flash('Property deleted successfully.', 'success')
    else:
        flash('Property not found or access denied.', 'danger')

    conn.close()
    return redirect(url_for('agent_properties'))


# --------------------------
# Agent Inquiries
# --------------------------
@app.route('/agent/inquiries')
@login_required
@agent_required
def agent_inquiries():
    """Show inquiries for the logged-in agent's properties."""
    conn = get_db()
    inquiries = conn.execute('''
        SELECT i.*, p.title AS property_title
        FROM inquiries i
        JOIN properties p ON i.property_id = p.id
        WHERE p.agent_id = ?
        ORDER BY i.created_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()

    return render_template('agent_inquiries.html', inquiries=inquiries)


@app.route('/agent/inquiries/mark_read/<int:inquiry_id>', methods=['POST'])
@login_required
@agent_required
def mark_inquiry_read(inquiry_id):
    """Mark an inquiry as read for the logged-in agent."""
    conn = get_db()
    conn.execute('''
        UPDATE inquiries
        SET status = 'read'
        WHERE id = ? AND property_id IN (
            SELECT id FROM properties WHERE agent_id = ?
        )
    ''', (inquiry_id, session['user_id']))
    conn.commit()
    conn.close()
    return ('', 204)  # empty response for AJAX


# --------------------------
# Request Property Sold
# --------------------------
@app.route('/agent/property/<int:property_id>/request-sold', methods=['GET', 'POST'])
@login_required
@agent_required
def agent_request_sold(property_id):
    """Agent requests marking a property as sold (pending admin approval)."""
    conn = get_db()
    property = conn.execute(
        "SELECT * FROM properties WHERE id = ? AND agent_id = ?",
        (property_id, session['user_id'])
    ).fetchone()

    if not property:
        conn.close()
        flash('Property not found or access denied.', 'danger')
        return redirect(url_for('agent_properties'))

    if request.method == 'POST':
        sold_price = request.form.get('sold_price')
        sold_description = request.form.get('sold_description')
        try:
            sold_price_val = float(sold_price) if sold_price else None
        except ValueError:
            sold_price_val = None

        conn.execute('''
            UPDATE properties
            SET sold_status='sold_pending', sold_price=?, sold_description=?, sold_requested_by=?
            WHERE id=?
        ''', (sold_price_val, sold_description, session['user_id'], property_id))
        conn.commit()
        conn.close()

        flash('Sale request submitted. Admin will review and approve.', 'success')
        return redirect(url_for('agent_properties'))

    conn.close()
    return render_template('agent_request_sold.html', property=property)





# ========================================
# AGENT PROFILE EDIT
# ========================================

@app.route('/agent/edit-profile', methods=['GET', 'POST'])
@login_required
@agent_required
def agent_edit_profile():
    """
    Edit agent profile fields (languages, experience, bio, short_description).
    short_description limited to 25 words for UI consistency.
    """
    conn = get_db()
    agent = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    if not agent:
        conn.close()
        flash('Agent not found', 'danger')
        return redirect(url_for('agent_dashboard'))

    if request.method == 'POST':
        languages = request.form.get('languages')  # e.g., "Arabic,English,Urdu"
        experience = request.form.get('experience')
        bio = request.form.get('bio')
        short_description = request.form.get('short_description')
        Specialization_at = request.form.get('Specialization_at')
        star_sas = 1 if request.form.get('star_sas') == 'on' else 0

        # Limit short_description to 25 words
        if short_description:
            words = short_description.split()
            if len(words) > 25:
                flash('Short description must be 25 words or fewer.', 'danger')
                conn.close()
                return redirect(url_for('agent_edit_profile'))

        try:
            exp_val = int(experience) if experience else None
        except:
            exp_val = None

        conn.execute('''
            UPDATE users
            SET specialization_at=?, languages=?, experience=?, bio=?, short_description=?, star_sas=?
            WHERE id = ?
        ''', (Specialization_at, languages, exp_val, bio, short_description, star_sas, session['user_id']))
        conn.commit()
        conn.close()
        flash('Profile updated!', 'success')
        return redirect(url_for('agent_profile', agent_id=session['user_id']))

    conn.close()
    return render_template('agent_edit_profile.html', agent=agent)



# ========================================
# ChatBot 
# ========================================

@app.route('/chatbot', methods=['POST'])
def chatbot_api():
    user_message = request.json.get('message')
    bot_reply = chatbot_response(user_message)
    return jsonify({'reply': bot_reply})


    

# ========================================
# ERROR HANDLERS
# ========================================

@app.errorhandler(404)
def page_not_found(e):
    """
    Render 404 template when page not found.
    """
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(e):
    """
    Render 500 template on internal server error.
    """
    return render_template('500.html'), 500


# ========================================
# RUN APPLICATION
# ========================================

if __name__ == '__main__':
    # Note: debug mode enabled for local development. Turn off in production.
    app.run(debug=True, host='0.0.0.0', port=5001)
