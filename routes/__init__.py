from .auth_routes import auth_bp
from .admin_routes import admin_bp
from .agent_routes import agent_bp
from .user_routes import user_bp

__all__ = ['auth_bp', 'admin_bp', 'agent_bp', 'user_bp']
