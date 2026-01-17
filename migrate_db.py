import sqlite3
import os
from datetime import datetime

# =====================================================
# 🏗️ SASLuxury Database Migration Script
# -----------------------------------------------------
# This script safely upgrades the database schema by:
#   - Adding new columns for 'sold' tracking in properties
#   - Ensuring user profile enhancements exist
#   - Filling missing default values (e.g., property status)
# =====================================================

# --- Database Path ---
DB_PATH = 'database/sasluxury.db'

# --- Step 1: Verify database existence ---
if not os.path.exists(DB_PATH):
    raise FileNotFoundError("❌ Database not found! Please ensure 'sasluxury.db' exists before migration.")

# --- Step 2: Connect to the database ---
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()
print("🚀 Starting SASLuxury Database Migration...\n")

# =====================================================
# 🧩 Helper Functions
# =====================================================

def column_exists(table: str, column: str) -> bool:
    """Check if a column exists in a given table."""
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [info[1] for info in cursor.fetchall()]
    return column in columns


def add_column_if_missing(table: str, column: str, col_type: str):
    """Add a column to a table if it doesn't already exist."""
    if not column_exists(table, column):
        try:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type};")
            print(f"✅ Added column '{column}' to '{table}'.")
        except Exception as e:
            print(f"❌ Failed to add column '{column}' to '{table}': {e}")
    else:
        print(f"⚠️ Column '{column}' already exists in '{table}'.")


# =====================================================
# 🏡 Properties Table Upgrades
# -----------------------------------------------------
# Adding sales-related and status-tracking fields
# =====================================================
properties_columns = {
    "sold_price": "REAL",                           # Price at which the property was sold
    "sold_at": "TIMESTAMP",                         # Timestamp when property was marked sold
    "sold_description": "TEXT",                     # Notes about the sale
    "status": "TEXT DEFAULT 'listed'"               # Property status: listed, pending, approved, sold, etc.
}

print("🏗️ Checking 'properties' table columns...\n")
for col, col_type in properties_columns.items():
    add_column_if_missing("properties", col, col_type)

# Ensure all properties have a default status
try:
    cursor.execute("UPDATE properties SET status = 'listed' WHERE status IS NULL OR TRIM(status) = '';")
    print("🛠️ Defaulted missing property statuses to 'listed'.")
except Exception as e:
    print(f"❌ Error ensuring default property status: {e}")


# =====================================================
# 👤 Users Table Upgrades
# -----------------------------------------------------
# Adding extended profile information for agents/users
# =====================================================
users_columns = {
    "Specialization_at": "TEXT",                    # Area of specialization
    "languages": "TEXT",                            # Spoken languages
    "experience": "INTEGER",                        # Years of experience
    "bio": "TEXT",                                  # Short biography
    "description": "TEXT",                          # Full professional description
    "star_sas": "INTEGER DEFAULT 0"              # Star rating (0-5 scale)
}

print("\n🏗️ Checking 'users' table columns...\n")
for col, col_type in users_columns.items():
    add_column_if_missing("users", col, col_type)


# =====================================================
# 🧮 Data Cleanup / Validation
# -----------------------------------------------------
# Ensures any inconsistencies in data are fixed
# =====================================================

try:
    # Fill missing timestamps for already sold properties
    cursor.execute("""
        UPDATE properties
        SET sold_at = ?
        WHERE status = 'sold' AND (sold_at IS NULL OR sold_at = '');
    """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),))
    print("🕓 Updated missing sold timestamps for sold properties.")
except Exception as e:
    print(f"⚠️ Could not update sold timestamps: {e}")


# =====================================================
# ✅ Finalize Migration
# =====================================================
conn.commit()
conn.close()

print("\n✅ Migration complete! Database is now ready with:")
print("   • Sold property tracking (sold_price, sold_at, sold_description)")
print("   • Default property status system")
print("   • Enhanced user profiles (Specialization_at, languages, experience, bio, description, star_sas)")
print("\n🎉 You can now safely run your Flask app and see sold properties on the admin dashboard.")
