import sqlite3

class PropertyModel:
    """Property database operations"""
    
    def __init__(self, db_path='database/sasluxury.db'):
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_all_approved(self):
        """Get all approved properties"""
        conn = self.get_connection()
        properties = conn.execute(
            "SELECT * FROM properties WHERE status = 'approved' ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return properties
    
    def get_by_id(self, property_id):
        """Get property by ID"""
        conn = self.get_connection()
        property = conn.execute(
            "SELECT * FROM properties WHERE id = ?", (property_id,)
        ).fetchone()
        conn.close()
        return property
    
    def create(self, data):
        """Create new property"""
        conn = self.get_connection()
        cursor = conn.execute('''
            INSERT INTO properties (agent_id, title, location, type, area, bedrooms, bathrooms, price, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (data['agent_id'], data['title'], data['location'], data['type'], 
              data['area'], data['bedrooms'], data['bathrooms'], data['price'], data['description']))
        conn.commit()
        property_id = cursor.lastrowid
        conn.close()
        return property_id
    
    def update(self, property_id, data):
        """Update property"""
        conn = self.get_connection()
        conn.execute('''
            UPDATE properties 
            SET title=?, location=?, type=?, area=?, bedrooms=?, bathrooms=?, price=?, description=?
            WHERE id = ?
        ''', (data['title'], data['location'], data['type'], data['area'], 
              data['bedrooms'], data['bathrooms'], data['price'], data['description'], property_id))
        conn.commit()
        conn.close()
    
    def delete(self, property_id):
        """Delete property"""
        conn = self.get_connection()
        conn.execute("DELETE FROM properties WHERE id = ?", (property_id,))
        conn.commit()
        conn.close()
