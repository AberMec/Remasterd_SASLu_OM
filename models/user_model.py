import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

class UserModel:
    """User database operations"""
    
    def __init__(self, db_path='database/sasluxury.db'):
        self.db_path = db_path
    
    def get_connection(self):
        """Get database connection"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def get_by_email(self, email):
        """Get user by email"""
        conn = self.get_connection()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        return user
    
    def get_by_id(self, user_id):
        """Get user by ID"""
        conn = self.get_connection()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return user
    
    def create(self, name, email, phone, password, role):
        """Create new user"""
        conn = self.get_connection()
        hashed_password = generate_password_hash(password)
        cursor = conn.execute('''
            INSERT INTO users (name, email, phone, password, role)
            VALUES (?, ?, ?, ?, ?)
        ''', (name, email, phone, hashed_password, role))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()
        return user_id
    
    def verify_password(self, user, password):
        """Verify user password"""
        return check_password_hash(user['password'], password)
