#!/usr/bin/env python3
"""
Ghanaian Data Dashboard - Simple Working Version
"""

import os
import sys
from flask import Flask, send_from_directory, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from dotenv import load_dotenv
import enum

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__, static_folder='app/static')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///orders.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
CORS(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Define models
class NetworkType(enum.Enum):
    MTN = "MTN"
    AIRTELTIGO = "AirtelTigo"
    TELECEL = "Telecel"

class OrderStatus(enum.Enum):
    PAID = "Paid"
    UNPAID = "Unpaid"
    PENDING = "Pending"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"

class APISource(enum.Enum):
    MOOLRE = "Moolre"
    ARKESEL = "Arkesel"

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'is_admin': self.is_admin,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class Order(db.Model):
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(100), nullable=False, index=True)
    api_source = db.Column(db.Enum(APISource), nullable=False, index=True)
    
    network = db.Column(db.Enum(NetworkType), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    data_volume = db.Column(db.String(50))
    status = db.Column(db.Enum(OrderStatus), nullable=False, index=True, default=OrderStatus.PENDING)
    
    customer_name = db.Column(db.String(200))
    customer_phone = db.Column(db.String(20), nullable=False)
    customer_email = db.Column(db.String(200))
    
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    processed_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    transaction_id = db.Column(db.String(100))
    reference_number = db.Column(db.String(100))
    notes = db.Column(db.Text)
    
    __table_args__ = (
        db.UniqueConstraint('external_id', 'api_source', name='unique_external_order'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'external_id': self.external_id,
            'api_source': self.api_source.value,
            'network': self.network.value,
            'amount': self.amount,
            'data_volume': self.data_volume,
            'status': self.status.value,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'customer_email': self.customer_email,
            'order_date': self.order_date.isoformat() if self.order_date else None,
            'processed_date': self.processed_date.isoformat() if self.processed_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'transaction_id': self.transaction_id,
            'reference_number': self.reference_number,
            'notes': self.notes
        }

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/health')
def health_check():
    return {'status': 'healthy', 'message': 'Ghanaian Data Dashboard is running'}

# Auth routes
@app.route('/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid username or password'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account is deactivated'}), 401
    
    login_user(user, remember=True)
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        'message': 'Login successful',
        'user': user.to_dict()
    })

@app.route('/auth/logout', methods=['POST'])
def logout():
    logout_user()
    return jsonify({'message': 'Logout successful'})

@app.route('/auth/me', methods=['GET'])
def get_current_user():
    if current_user.is_authenticated:
        return jsonify({'user': current_user.to_dict()})
    else:
        return jsonify({'user': None})

# API routes for orders
@app.route('/api/orders', methods=['GET'])
@login_required
def get_orders():
    try:
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 50)), 100)
        
        # Build query
        query = Order.query
        
        # Apply filters
        status = request.args.get('status')
        if status:
            try:
                status_enum = OrderStatus(status)
                query = query.filter(Order.status == status_enum)
            except ValueError:
                pass
        
        network = request.args.get('network')
        if network:
            try:
                network_enum = NetworkType(network)
                query = query.filter(Order.network == network_enum)
            except ValueError:
                pass
        
        api_source = request.args.get('api_source')
        if api_source:
            try:
                api_source_enum = APISource(api_source)
                query = query.filter(Order.api_source == api_source_enum)
            except ValueError:
                pass
        
        search = request.args.get('search')
        if search:
            search_term = f'%{search}%'
            query = query.filter(
                db.or_(
                    Order.customer_phone.like(search_term),
                    Order.customer_name.like(search_term),
                    Order.external_id.like(search_term)
                )
            )
        
        # Apply sorting
        sort_by = request.args.get('sort_by', 'order_date')
        sort_order = request.args.get('sort_order', 'desc')
        
        if hasattr(Order, sort_by):
            if sort_order.lower() == 'desc':
                query = query.order_by(getattr(Order, sort_by).desc())
            else:
                query = query.order_by(getattr(Order, sort_by).asc())
        else:
            query = query.order_by(Order.order_date.desc())
        
        # Paginate
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        orders = [order.to_dict() for order in pagination.items]
        
        return jsonify({
            'orders': orders,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/orders/summary', methods=['GET'])
@login_required
def get_orders_summary():
    try:
        from sqlalchemy import func
        
        total_orders = Order.query.count()
        total_amount = db.session.query(func.sum(Order.amount)).scalar() or 0
        
        status_summary = db.session.query(
            Order.status,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.status).all()
        
        network_summary = db.session.query(
            Order.network,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.network).all()
        
        source_summary = db.session.query(
            Order.api_source,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.api_source).all()
        
        return jsonify({
            'total_orders': total_orders,
            'total_amount': float(total_amount),
            'status_breakdown': [
                {
                    'status': item.status.value,
                    'count': item.count,
                    'total_amount': float(item.total_amount or 0)
                }
                for item in status_summary
            ],
            'network_breakdown': [
                {
                    'network': item.network.value,
                    'count': item.count,
                    'total_amount': float(item.total_amount or 0)
                }
                for item in network_summary
            ],
            'source_breakdown': [
                {
                    'source': item.api_source.value,
                    'count': item.count,
                    'total_amount': float(item.total_amount or 0)
                }
                for item in source_summary
            ]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/orders/<int:order_id>', methods=['GET'])
@login_required
def get_order(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        return jsonify(order.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sync/status', methods=['GET'])
@login_required
def get_sync_status():
    return jsonify({
        'total_orders': Order.query.count(),
        'last_check': datetime.utcnow().isoformat(),
        'moolre_api_connected': False,  # Will be updated when APIs are configured
        'arkesel_api_connected': False
    })

# Chart endpoints
@app.route('/api/charts/daily-orders', methods=['GET'])
@login_required
def get_daily_orders_chart():
    try:
        from sqlalchemy import func
        from datetime import timedelta
        
        days = int(request.args.get('days', 30))
        start_date = datetime.utcnow() - timedelta(days=days)
        
        daily_orders = db.session.query(
            func.date(Order.order_date).label('date'),
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).filter(
            Order.order_date >= start_date
        ).group_by(
            func.date(Order.order_date)
        ).order_by(
            func.date(Order.order_date)
        ).all()
        
        return jsonify([
            {
                'date': item.date.isoformat(),
                'count': item.count,
                'total_amount': float(item.total_amount or 0)
            }
            for item in daily_orders
        ])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/charts/network-distribution', methods=['GET'])
@login_required
def get_network_distribution():
    try:
        from sqlalchemy import func
        
        network_data = db.session.query(
            Order.network,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.network).all()
        
        total_count = sum(item.count for item in network_data)
        
        return jsonify([
            {
                'network': item.network.value,
                'count': item.count,
                'total_amount': float(item.total_amount or 0),
                'percentage': round((item.count / total_count) * 100, 2) if total_count > 0 else 0
            }
            for item in network_data
        ])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Moolre Webhook Endpoint
@app.route('/api/moolre/webhook', methods=['POST'])
def moolre_webhook():
    """Handle incoming webhook data from Moolre"""
    try:
        webhook_data = request.get_json()
        
        if not webhook_data:
            return jsonify({'error': 'No data received'}), 400
        
        # Process the webhook data and create/update order
        order_data = process_moolre_webhook(webhook_data)
        
        if order_data:
            # Check if order already exists
            existing_order = Order.query.filter_by(
                external_id=order_data['external_id'],
                api_source=APISource.MOOLRE
            ).first()
            
            if existing_order:
                # Update existing order
                for key, value in order_data.items():
                    if hasattr(existing_order, key) and value is not None:
                        setattr(existing_order, key, value)
                existing_order.updated_at = datetime.utcnow()
            else:
                # Create new order
                new_order = Order(
                    external_id=order_data['external_id'],
                    api_source=APISource.MOOLRE,
                    network=order_data['network'],
                    amount=order_data['amount'],
                    data_volume=order_data.get('data_volume'),
                    status=order_data['status'],
                    customer_name=order_data.get('customer_name'),
                    customer_phone=order_data['customer_phone'],
                    customer_email=order_data.get('customer_email'),
                    order_date=order_data.get('order_date', datetime.utcnow()),
                    processed_date=order_data.get('processed_date'),
                    transaction_id=order_data.get('transaction_id'),
                    reference_number=order_data.get('reference_number'),
                    notes=order_data.get('notes')
                )
                db.session.add(new_order)
            
            db.session.commit()
            return jsonify({'status': 'success', 'message': 'Order processed'})
        
        return jsonify({'status': 'ignored', 'message': 'No valid order data'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

def process_moolre_webhook(webhook_data):
    """Process Moolre webhook data into normalized order format"""
    try:
        # Network mapping
        network_mapping = {
            'mtn': NetworkType.MTN,
            'airteltigo': NetworkType.AIRTELTIGO,
            'telecel': NetworkType.TELECEL,
            'vodafone': NetworkType.TELECEL,
        }
        
        # Status mapping
        status_mapping = {
            'completed': OrderStatus.COMPLETED,
            'paid': OrderStatus.PAID,
            'pending': OrderStatus.PENDING,
            'unpaid': OrderStatus.UNPAID,
            'cancelled': OrderStatus.CANCELLED,
            'failed': OrderStatus.CANCELLED
        }
        
        # Extract and normalize data
        network_name = webhook_data.get('network', '').lower()
        network = network_mapping.get(network_name)
        
        if not network:
            return None
        
        status_name = webhook_data.get('status', '').lower()
        status = status_mapping.get(status_name, OrderStatus.PENDING)
        
        return {
            'external_id': str(webhook_data.get('id') or webhook_data.get('order_id')),
            'network': network,
            'amount': float(webhook_data.get('amount', 0)),
            'data_volume': webhook_data.get('data_volume') or webhook_data.get('bundle_size'),
            'status': status,
            'customer_name': webhook_data.get('customer_name') or webhook_data.get('recipient_name'),
            'customer_phone': webhook_data.get('customer_phone') or webhook_data.get('phone_number'),
            'customer_email': webhook_data.get('customer_email'),
            'transaction_id': webhook_data.get('transaction_id') or webhook_data.get('txn_id'),
            'reference_number': webhook_data.get('reference') or webhook_data.get('ref_number'),
            'notes': webhook_data.get('notes') or webhook_data.get('description')
        }
        
    except Exception as e:
        print(f"Error processing Moolre webhook: {e}")
        return None

# Create database tables and default user
with app.app_context():
    db.create_all()
    
    # Create default admin user if none exists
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
        print(f"Created default admin user: {admin_username} / {admin_password}")
    
    # Production ready - no sample data

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    print(f"Starting Ghanaian Data Dashboard on port {port}")
    print(f"Default admin user: admin / admin123")
    print(f"Dashboard URL: http://localhost:{port}")
    
    app.run(debug=debug, host='0.0.0.0', port=port)
