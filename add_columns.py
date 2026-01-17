import sqlite3

conn = sqlite3.connect('database/sasluxury.db')
cursor = conn.cursor()

columns = [
    "apartment_floors INTEGER",
    "apartment_elevators INTEGER",
    "apartment_unit_type TEXT",
    "apartment_covered_parking TEXT",
    "apartment_view TEXT",
    "apartment_services_distance REAL",
    "apartment_fire_alarm TEXT",
    "apartment_cctv TEXT",
    "apartment_security TEXT",
    "villa_floors INTEGER",
    "villa_view TEXT",
    "villa_services_distance REAL",
    "villa_private_garden TEXT",
    "villa_private_swimming_pool TEXT",
    "villa_outdoor_majlis TEXT",
    "villa_covered_parking TEXT",
    "villa_storage_room TEXT",
    "villa_cctv_alarm_system TEXT",
    "townhouse_floors INTEGER",
    "townhouse_view TEXT",
    "townhouse_services_distance REAL",
    "townhouse_backyard TEXT",
    "townhouse_covered_parking TEXT",
    "townhouse_storage_room TEXT",
    "townhouse_cctv_alarm_system TEXT",
    "commercial_floor_number INTEGER",
    "commercial_building_view TEXT",
    "commercial_elevators INTEGER",
    "commercial_reception_area TEXT",
    "commercial_internet_speed REAL",
    "commercial_staff_parking TEXT",
    "commercial_visitor_parking TEXT",
    "commercial_fire_alarm TEXT",
    "commercial_security TEXT"
]

for col in columns:
    try:
        cursor.execute(f"ALTER TABLE properties ADD COLUMN {col}")
    except sqlite3.OperationalError:
        pass  # column already exists

conn.commit()
conn.close()
print("✅ Missing columns added successfully!")
