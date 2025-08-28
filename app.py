#!/usr/bin/env python3
"""
Ghanaian Data Dashboard - Main Application Entry Point
Integrates Moolre and Arkesel APIs for order management
"""

import os
import sys
from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_login import LoginManager
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
import atexit
import logging

# Load environment variables
load_dotenv()

# Add the app directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Initialize Flask app
app = Flask(__name__, static_folder='app/static')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///orders.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
CORS(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth.login'

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create __init__.py files if they don't exist
os.makedirs('app', exist_ok=True)
os.makedirs('app/models', exist_ok=True)
os.makedirs('app/services', exist_ok=True)
os.makedirs('app/api', exist_ok=True)

for directory in ['app', 'app/models', 'app/services', 'app/api']:
    init_file = os.path.join(directory, '__init__.py')
    if not os.path.exists(init_file):
        with open(init_file, 'w') as f:
            f.write('')

# Make db available to other modules by creating a simple db module
with open('app/database.py', 'w') as f:
    f.write('''
from flask_sqlalchemy import SQLAlchemy
db = None
''')

# Now we can import after setting up the structure
try:
    from app.models.order import Order
    from app.models.user import User
    from app.api.routes import api_bp
    from app.api.auth import auth_bp
except ImportError as e:
    logger.error(f"Import error: {e}")
    # We'll handle this in the routes below

# Register blueprints (with error handling)
try:
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/auth')
except:
    logger.warning("Could not register blueprints - they will be added when imports work")

@login_manager.user_loader
def load_user(user_id):
    try:
        from app.models.user import User
        return User.query.get(int(user_id))
    except:
        return None

@app.route('/')
def index():
    """Main dashboard page"""
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return {'status': 'healthy', 'message': 'Ghanaian Data Dashboard is running'}

# Create tables and setup scheduler
with app.app_context():
    try:
        db.create_all()
        logger.info("Database tables created successfully")
        
        # Create default admin user if none exists
        try:
            from app.models.user import User
            if User.query.count() == 0:
                admin_username = os.getenv('ADMIN_USERNAME', 'admin')
                admin_password = os.getenv('ADMIN_PASSWORD', 'admin123')
                
                admin_user = User(
                    username=admin_username,
                    email='admin@localhost.com',
                    is_admin=True,
                    is_active=True
                )
                admin_user.set_password(admin_password)
                
                db.session.add(admin_user)
                db.session.commit()
                logger.info(f"Created default admin user: {admin_username}")
        except Exception as e:
            logger.warning(f"Could not create admin user: {e}")
        
        # Initialize and start sync scheduler
        try:
            from app.services.sync_service import SyncService
            sync_service = SyncService()
            
            scheduler = BackgroundScheduler()
            sync_interval = int(os.getenv('SYNC_INTERVAL_MINUTES', 30))
            
            scheduler.add_job(
                func=sync_service.sync_all_data,
                trigger="interval",
                minutes=sync_interval,
                id='sync_job'
            )
            
            scheduler.start()
            logger.info(f"Started sync scheduler with {sync_interval} minute intervals")
            
            # Shutdown scheduler when app exits
            atexit.register(lambda: scheduler.shutdown())
        except Exception as e:
            logger.warning(f"Could not start sync scheduler: {e}")
        
    except Exception as e:
        logger.error(f"Error during app initialization: {e}")

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Starting Ghanaian Data Dashboard on port {port}")
    app.run(debug=debug, host='0.0.0.0', port=port)
