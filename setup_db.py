import sqlite3
from werkzeug.security import generate_password_hash
import os

# =====================================================
# 🏗️ SASLuxury Database Setup Script
# -----------------------------------------------------
# This script initializes the application's SQLite DB.
# It creates all core tables and seeds default admin,
# agent, and user accounts.
#
# Tables created:
#   - users
#   - properties
#   - inquiries
#   - ratings
#   - performance
#   - favorites
#
# Safe to re-run: uses IF NOT EXISTS and INSERT OR IGNORE.
# =====================================================

# -----------------------------------------------------
# Ensure 'database' folder exists
# -----------------------------------------------------
if not os.path.exists('database'):
    os.makedirs('database')
    print("📁 Created 'database' directory.")

# -----------------------------------------------------
# Connect to the SQLite database
# -----------------------------------------------------
conn = sqlite3.connect('database/sasluxury.db')
cursor = conn.cursor()

print("🚀 Setting up SASLuxury database schema...\n")

# =====================================================
# 👤 USERS TABLE
# =====================================================
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'agent', 'user')),
        profile_image TEXT,
        bio TEXT,
        description TEXT,
        specialization_at TEXT,
        languages TEXT,
        experience INTEGER DEFAULT 0,
        star_sas INTEGER DEFAULT 0,
        rating REAL DEFAULT 0,
        total_properties INTEGER DEFAULT 0,
        sold_properties INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')
print("✅ Users table ready.")

# =====================================================
# 🏡 PROPERTIES TABLE
# =====================================================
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
        sold_price REAL,
        sold_at TIMESTAMP,
        sold_description TEXT,
        status TEXT DEFAULT 'listed' CHECK(status IN ('listed', 'pending', 'approved', 'sold', 'rejected')),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (agent_id) REFERENCES users(id)
    )
''')
print("✅ Properties table ready.")

# =====================================================
# 📬 INQUIRIES TABLE
# =====================================================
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
print("✅ Inquiries table ready.")

# =====================================================
# ⭐ RATINGS TABLE (for agents)
# =====================================================
cursor.execute('''
    CREATE TABLE IF NOT EXISTS ratings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        rating INTEGER CHECK(rating BETWEEN 1 AND 5),
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (agent_id) REFERENCES users(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
''')
print("✅ Ratings table ready.")

# =====================================================
# 📈 PERFORMANCE TABLE (Agent Analytics)
# =====================================================
cursor.execute('''
    CREATE TABLE IF NOT EXISTS performance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id INTEGER NOT NULL,
        total_views INTEGER DEFAULT 0,
        inquiries_count INTEGER DEFAULT 0,
        sales_count INTEGER DEFAULT 0,
        month TEXT NOT NULL,
        year INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (agent_id) REFERENCES users(id)
    )
''')
print("✅ Performance table ready.")

# =====================================================
# ❤️ FAVORITES TABLE (User Saved Properties)
# =====================================================
cursor.execute('''
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        property_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (property_id) REFERENCES properties(id)
    )
''')
print("✅ Favorites table ready.")

# =====================================================
# 👥 DEFAULT USER ACCOUNTS
# -----------------------------------------------------
# Preload admin, agent, and user accounts for testing
# =====================================================
admin_password = generate_password_hash('admin123')
cursor.execute('''
    INSERT OR IGNORE INTO users (id, name, email, phone, password, role)
    VALUES (?, ?, ?, ?, ?, ?)
''', (1, 'Admin', 'admin@sasluxury.om', '+968 1234 5678', admin_password, 'admin'))

agent_password = generate_password_hash('agent123')
cursor.execute('''
    INSERT OR IGNORE INTO users (id, name, email, phone, password, role, languages, experience, bio, description)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
''', (2, 'Sample Agent', 'agent@sasluxury.om', '+968 9876 5432', agent_password,
       'agent', 'English, Arabic', 5, 'Luxury real estate expert in Oman.',
       'Specializing in premium waterfront and golf properties.'))

user_password = generate_password_hash('user123')
cursor.execute('''
    INSERT OR IGNORE INTO users (id, name, email, phone, password, role)
    VALUES (?, ?, ?, ?, ?, ?)
''', (3, 'Sample User', 'user@sasluxury.om', '+968 1111 2222', user_password, 'user'))

# Commit changes and close connection
conn.commit()
conn.close()

# =====================================================
# ✅ Summary
# =====================================================
print("\n🎉 Database setup complete with extended features!")
print("=" * 55)
print("👑 ADMIN ACCOUNT")
print("  Email: admin@sasluxury.om")
print("  Password: admin123\n")
print("🤵 AGENT ACCOUNT")
print("  Email: agent@sasluxury.om")
print("  Password: agent123\n")
print("🙋 USER ACCOUNT")
print("  Email: user@sasluxury.om")
print("  Password: user123")
print("=" * 55)
