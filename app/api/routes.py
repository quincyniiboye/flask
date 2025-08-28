"""
API Routes for Ghanaian Data Dashboard
Provides REST endpoints for the frontend
"""

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from sqlalchemy import func, desc, asc
from app import db
from app.models.order import Order, NetworkType, OrderStatus, APISource
from app.services.sync_service import SyncService
from app.services.export_service import ExportService

api_bp = Blueprint('api', __name__)
sync_service = SyncService()
export_service = ExportService()

@api_bp.route('/orders', methods=['GET'])
@login_required
def get_orders():
    """Get orders with optional filtering and pagination"""
    try:
        # Get query parameters
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 50)), 100)  # Limit to 100
        
        # Filters
        status = request.args.get('status')
        network = request.args.get('network')
        api_source = request.args.get('api_source')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        search = request.args.get('search')  # Search in customer phone/name
        
        # Sorting
        sort_by = request.args.get('sort_by', 'order_date')
        sort_order = request.args.get('sort_order', 'desc')
        
        # Build query
        query = Order.query
        
        # Apply filters
        if status:
            try:
                status_enum = OrderStatus(status)
                query = query.filter(Order.status == status_enum)
            except ValueError:
                return jsonify({'error': 'Invalid status value'}), 400
        
        if network:
            try:
                network_enum = NetworkType(network)
                query = query.filter(Order.network == network_enum)
            except ValueError:
                return jsonify({'error': 'Invalid network value'}), 400
        
        if api_source:
            try:
                api_source_enum = APISource(api_source)
                query = query.filter(Order.api_source == api_source_enum)
            except ValueError:
                return jsonify({'error': 'Invalid api_source value'}), 400
        
        if date_from:
            try:
                date_from_obj = datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                query = query.filter(Order.order_date >= date_from_obj)
            except ValueError:
                return jsonify({'error': 'Invalid date_from format'}), 400
        
        if date_to:
            try:
                date_to_obj = datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                query = query.filter(Order.order_date <= date_to_obj)
            except ValueError:
                return jsonify({'error': 'Invalid date_to format'}), 400
        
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
        if hasattr(Order, sort_by):
            if sort_order.lower() == 'desc':
                query = query.order_by(desc(getattr(Order, sort_by)))
            else:
                query = query.order_by(asc(getattr(Order, sort_by)))
        else:
            query = query.order_by(desc(Order.order_date))
        
        # Paginate
        pagination = query.paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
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

@api_bp.route('/orders/summary', methods=['GET'])
@login_required
def get_orders_summary():
    """Get summary statistics of orders"""
    try:
        # Overall statistics
        total_orders = Order.query.count()
        
        # Orders by status
        status_summary = db.session.query(
            Order.status,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.status).all()
        
        # Orders by network
        network_summary = db.session.query(
            Order.network,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.network).all()
        
        # Orders by API source
        source_summary = db.session.query(
            Order.api_source,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.api_source).all()
        
        # Recent orders (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_orders = Order.query.filter(Order.order_date >= week_ago).count()
        
        # Total amount
        total_amount = db.session.query(func.sum(Order.amount)).scalar() or 0
        
        return jsonify({
            'total_orders': total_orders,
            'total_amount': float(total_amount),
            'recent_orders_7d': recent_orders,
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

@api_bp.route('/orders/<int:order_id>', methods=['GET'])
@login_required
def get_order(order_id):
    """Get a specific order by ID"""
    try:
        order = Order.query.get_or_404(order_id)
        return jsonify(order.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/sync/status', methods=['GET'])
@login_required
def get_sync_status():
    """Get synchronization status"""
    try:
        status = sync_service.get_sync_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/sync/run', methods=['POST'])
@login_required
def run_sync():
    """Manually trigger data synchronization"""
    try:
        if not current_user.is_admin:
            return jsonify({'error': 'Admin access required'}), 403
        
        result = sync_service.sync_all_data()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/export/csv', methods=['POST'])
@login_required
def export_csv():
    """Export orders to CSV"""
    try:
        filters = request.json or {}
        
        # Get filtered orders
        orders = _get_filtered_orders(filters)
        
        # Generate CSV
        csv_content, filename = export_service.export_to_csv(orders)
        
        return jsonify({
            'filename': filename,
            'download_url': f'/api/download/{filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/export/excel', methods=['POST'])
@login_required
def export_excel():
    """Export orders to Excel"""
    try:
        filters = request.json or {}
        
        # Get filtered orders
        orders = _get_filtered_orders(filters)
        
        # Generate Excel file
        filename = export_service.export_to_excel(orders)
        
        return jsonify({
            'filename': filename,
            'download_url': f'/api/download/{filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/export/pdf', methods=['POST'])
@login_required
def export_pdf():
    """Export orders to PDF"""
    try:
        filters = request.json or {}
        
        # Get filtered orders
        orders = _get_filtered_orders(filters)
        
        # Generate PDF
        filename = export_service.export_to_pdf(orders)
        
        return jsonify({
            'filename': filename,
            'download_url': f'/api/download/{filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/download/<filename>', methods=['GET'])
@login_required
def download_file(filename):
    """Download exported file"""
    try:
        return export_service.serve_file(filename)
    except Exception as e:
        return jsonify({'error': str(e)}), 404

def _get_filtered_orders(filters):
    """Helper function to get filtered orders"""
    query = Order.query
    
    # Apply filters similar to get_orders
    if 'status' in filters:
        try:
            status_enum = OrderStatus(filters['status'])
            query = query.filter(Order.status == status_enum)
        except ValueError:
            pass
    
    if 'network' in filters:
        try:
            network_enum = NetworkType(filters['network'])
            query = query.filter(Order.network == network_enum)
        except ValueError:
            pass
    
    if 'api_source' in filters:
        try:
            api_source_enum = APISource(filters['api_source'])
            query = query.filter(Order.api_source == api_source_enum)
        except ValueError:
            pass
    
    if 'date_from' in filters:
        try:
            date_from_obj = datetime.fromisoformat(filters['date_from'].replace('Z', '+00:00'))
            query = query.filter(Order.order_date >= date_from_obj)
        except ValueError:
            pass
    
    if 'date_to' in filters:
        try:
            date_to_obj = datetime.fromisoformat(filters['date_to'].replace('Z', '+00:00'))
            query = query.filter(Order.order_date <= date_to_obj)
        except ValueError:
            pass
    
    return query.all()

@api_bp.route('/charts/daily-orders', methods=['GET'])
@login_required
def get_daily_orders_chart():
    """Get daily orders data for charts"""
    try:
        days = int(request.args.get('days', 30))
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Query daily order counts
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

@api_bp.route('/charts/network-distribution', methods=['GET'])
@login_required
def get_network_distribution():
    """Get network distribution data for pie charts"""
    try:
        network_data = db.session.query(
            Order.network,
            func.count(Order.id).label('count'),
            func.sum(Order.amount).label('total_amount')
        ).group_by(Order.network).all()
        
        return jsonify([
            {
                'network': item.network.value,
                'count': item.count,
                'total_amount': float(item.total_amount or 0),
                'percentage': round((item.count / sum(d.count for d in network_data)) * 100, 2)
            }
            for item in network_data
        ])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/moolre/webhook', methods=['POST'])
def moolre_webhook():
    """Handle Moolre webhook notifications"""
    import logging
    
    logger = logging.getLogger(__name__)
    
    try:
        # Get webhook data
        webhook_data = request.get_json()
        
        if not webhook_data:
            logger.error("Moolre webhook: No JSON data received")
            return jsonify({'error': 'No data provided'}), 400
        
        logger.info(f"Moolre webhook received: {webhook_data}")
        
        # Extract and normalize order data
        try:
            # Map network types
            network_mapping = {
                'mtn': NetworkType.MTN,
                'airteltigo': NetworkType.AIRTELTIGO,
                'telecel': NetworkType.TELECEL,
                'vodafone': NetworkType.TELECEL,  # Vodafone is now Telecel
            }
            
            network_name = webhook_data.get('network', '').lower()
            network = network_mapping.get(network_name)
            if not network:
                logger.error(f"Unknown network type: {network_name}")
                return jsonify({'error': f'Unknown network: {network_name}'}), 400
            
            # Map status types
            status_mapping = {
                'completed': OrderStatus.COMPLETED,
                'paid': OrderStatus.PAID,
                'pending': OrderStatus.PENDING,
                'unpaid': OrderStatus.UNPAID,
                'cancelled': OrderStatus.CANCELLED,
                'failed': OrderStatus.CANCELLED
            }
            
            status_name = webhook_data.get('status', '').lower()
            status = status_mapping.get(status_name, OrderStatus.PENDING)
            
            # Parse dates
            order_date = datetime.utcnow()
            if webhook_data.get('created_at'):
                try:
                    order_date = datetime.fromisoformat(webhook_data['created_at'].replace('Z', '+00:00'))
                except:
                    pass
            
            processed_date = None
            if webhook_data.get('processed_at'):
                try:
                    processed_date = datetime.fromisoformat(webhook_data['processed_at'].replace('Z', '+00:00'))
                except:
                    pass
            
            # Create order data
            external_id = str(webhook_data.get('id') or webhook_data.get('order_id'))
            if not external_id:
                logger.error("Moolre webhook: No order ID provided")
                return jsonify({'error': 'No order ID provided'}), 400
            
            # Check if order already exists
            existing_order = Order.query.filter_by(
                external_id=external_id,
                api_source=APISource.MOOLRE
            ).first()
            
            if existing_order:
                # Update existing order
                existing_order.network = network
                existing_order.amount = float(webhook_data.get('amount', 0))
                existing_order.data_volume = webhook_data.get('data_volume') or webhook_data.get('bundle_size')
                existing_order.status = status
                existing_order.customer_name = webhook_data.get('customer_name') or webhook_data.get('recipient_name')
                existing_order.customer_phone = webhook_data.get('customer_phone') or webhook_data.get('phone_number')
                existing_order.customer_email = webhook_data.get('customer_email')
                existing_order.processed_date = processed_date
                existing_order.transaction_id = webhook_data.get('transaction_id') or webhook_data.get('txn_id')
                existing_order.reference_number = webhook_data.get('reference') or webhook_data.get('ref_number')
                existing_order.notes = webhook_data.get('notes') or webhook_data.get('description')
                existing_order.updated_at = datetime.utcnow()
                
                logger.info(f"Updated existing Moolre order: {external_id}")
            else:
                # Create new order
                new_order = Order(
                    external_id=external_id,
                    api_source=APISource.MOOLRE,
                    network=network,
                    amount=float(webhook_data.get('amount', 0)),
                    data_volume=webhook_data.get('data_volume') or webhook_data.get('bundle_size'),
                    status=status,
                    customer_name=webhook_data.get('customer_name') or webhook_data.get('recipient_name'),
                    customer_phone=webhook_data.get('customer_phone') or webhook_data.get('phone_number'),
                    customer_email=webhook_data.get('customer_email'),
                    order_date=order_date,
                    processed_date=processed_date,
                    transaction_id=webhook_data.get('transaction_id') or webhook_data.get('txn_id'),
                    reference_number=webhook_data.get('reference') or webhook_data.get('ref_number'),
                    notes=webhook_data.get('notes') or webhook_data.get('description')
                )
                
                db.session.add(new_order)
                logger.info(f"Created new Moolre order: {external_id}")
            
            # Commit changes
            db.session.commit()
            
            return jsonify({
                'status': 'success',
                'message': 'Order processed successfully',
                'order_id': external_id
            }), 200
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error processing Moolre webhook data: {e}")
            logger.error(f"Webhook data: {webhook_data}")
            return jsonify({'error': 'Failed to process order data'}), 500
        
    except Exception as e:
        logger.error(f"Moolre webhook error: {e}")
        return jsonify({'error': 'Webhook processing failed'}), 500
