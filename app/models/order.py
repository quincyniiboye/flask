"""
Order Model - Represents data orders from Moolre and Arkesel APIs
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Text
from flask_sqlalchemy import SQLAlchemy
import enum

# Get db from the main app context
try:
    from app.database import db
except ImportError:
    # Fallback for when running from main app
    db = None

class NetworkType(enum.Enum):
    """Enum for network types in Ghana"""
    MTN = "MTN"
    AIRTELTIGO = "AirtelTigo"
    TELECEL = "Telecel"

class OrderStatus(enum.Enum):
    """Enum for order status"""
    PAID = "Paid"
    UNPAID = "Unpaid"
    PENDING = "Pending"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"

class APISource(enum.Enum):
    """Enum for API source"""
    MOOLRE = "Moolre"
    ARKESEL = "Arkesel"

class Order(db.Model):
    """Order model for storing data order information"""
    
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    external_id = db.Column(db.String(100), nullable=False, index=True)  # ID from external API
    api_source = db.Column(db.Enum(APISource), nullable=False, index=True)
    
    # Order details
    network = db.Column(db.Enum(NetworkType), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    data_volume = db.Column(db.String(50))  # e.g., "1GB", "500MB"
    status = db.Column(db.Enum(OrderStatus), nullable=False, index=True, default=OrderStatus.PENDING)
    
    # Customer information
    customer_name = db.Column(db.String(200))
    customer_phone = db.Column(db.String(20), nullable=False)
    customer_email = db.Column(db.String(200))
    
    # Timestamps
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    processed_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Additional fields
    transaction_id = db.Column(db.String(100))
    reference_number = db.Column(db.String(100))
    notes = db.Column(db.Text)
    
    # Create unique constraint on external_id and api_source to prevent duplicates
    __table_args__ = (
        db.UniqueConstraint('external_id', 'api_source', name='unique_external_order'),
    )
    
    def __repr__(self):
        return f'<Order {self.id}: {self.network.value} - {self.amount} - {self.status.value}>'
    
    def to_dict(self):
        """Convert order to dictionary for JSON serialization"""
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
    
    @classmethod
    def get_orders_by_status(cls, status):
        """Get all orders with specific status"""
        return cls.query.filter_by(status=status).all()
    
    @classmethod
    def get_orders_by_network(cls, network):
        """Get all orders for specific network"""
        return cls.query.filter_by(network=network).all()
    
    @classmethod
    def get_orders_by_source(cls, api_source):
        """Get all orders from specific API source"""
        return cls.query.filter_by(api_source=api_source).all()
    
    @classmethod
    def get_orders_summary(cls):
        """Get summary statistics of orders"""
        from sqlalchemy import func
        
        summary = db.session.query(
            cls.status,
            cls.network,
            func.count(cls.id).label('count'),
            func.sum(cls.amount).label('total_amount')
        ).group_by(cls.status, cls.network).all()
        
        return summary
