"""
Data Synchronization Service
Handles syncing data from both Moolre and Arkesel APIs
"""

import logging
from datetime import datetime
from typing import List, Dict
from sqlalchemy.exc import IntegrityError
from app import db
from app.models.order import Order, APISource
from app.services.moolre_api import MoolreAPI
from app.services.arkesel_api import ArkeselAPI

logger = logging.getLogger(__name__)

class SyncService:
    """Service for synchronizing data from external APIs"""
    
    def __init__(self):
        self.moolre_api = MoolreAPI()
        self.arkesel_api = ArkeselAPI()
    
    def sync_all_data(self):
        """Sync data from all APIs"""
        logger.info("Starting full data synchronization")
        
        moolre_count = self.sync_moolre_data()
        arkesel_count = self.sync_arkesel_data()
        
        total_synced = moolre_count + arkesel_count
        logger.info(f"Data synchronization completed. Total orders synced: {total_synced}")
        
        return {
            'moolre_orders': moolre_count,
            'arkesel_orders': arkesel_count,
            'total_orders': total_synced,
            'sync_time': datetime.utcnow().isoformat()
        }
    
    def sync_moolre_data(self) -> int:
        """Sync data from Moolre API"""
        logger.info("Syncing data from Moolre API")
        
        try:
            # Test connection first
            if not self.moolre_api.test_connection():
                logger.warning("Cannot connect to Moolre API, skipping sync")
                return 0
            
            # Fetch orders with pagination
            all_orders = []
            offset = 0
            limit = 100
            
            while True:
                orders = self.moolre_api.fetch_orders(limit=limit, offset=offset)
                if not orders:
                    break
                
                all_orders.extend(orders)
                offset += limit
                
                # Prevent infinite loops
                if len(orders) < limit:
                    break
            
            # Save orders to database
            synced_count = self._save_orders_to_db(all_orders, APISource.MOOLRE)
            logger.info(f"Synced {synced_count} orders from Moolre API")
            
            return synced_count
            
        except Exception as e:
            logger.error(f"Error syncing Moolre data: {e}")
            return 0
    
    def sync_arkesel_data(self) -> int:
        """Sync data from Arkesel API"""
        logger.info("Syncing data from Arkesel API")
        
        try:
            # Test connection first
            if not self.arkesel_api.test_connection():
                logger.warning("Cannot connect to Arkesel API, skipping sync")
                return 0
            
            # Fetch orders with pagination
            all_orders = []
            page = 1
            limit = 100
            
            while True:
                orders = self.arkesel_api.fetch_orders(limit=limit, page=page)
                if not orders:
                    break
                
                all_orders.extend(orders)
                page += 1
                
                # Prevent infinite loops
                if len(orders) < limit:
                    break
            
            # Save orders to database
            synced_count = self._save_orders_to_db(all_orders, APISource.ARKESEL)
            logger.info(f"Synced {synced_count} orders from Arkesel API")
            
            return synced_count
            
        except Exception as e:
            logger.error(f"Error syncing Arkesel data: {e}")
            return 0
    
    def _save_orders_to_db(self, orders: List[Dict], api_source: APISource) -> int:
        """
        Save orders to database, handling duplicates and updates
        
        Args:
            orders: List of normalized order dictionaries
            api_source: API source enum
            
        Returns:
            Number of orders successfully saved/updated
        """
        saved_count = 0
        updated_count = 0
        
        for order_data in orders:
            try:
                # Check if order already exists
                existing_order = Order.query.filter_by(
                    external_id=order_data['external_id'],
                    api_source=api_source
                ).first()
                
                if existing_order:
                    # Update existing order
                    updated = self._update_order(existing_order, order_data)
                    if updated:
                        updated_count += 1
                else:
                    # Create new order
                    new_order = self._create_order(order_data)
                    if new_order:
                        saved_count += 1
                
            except Exception as e:
                logger.error(f"Error saving order {order_data.get('external_id')}: {e}")
                continue
        
        # Commit all changes
        try:
            db.session.commit()
            logger.info(f"Successfully saved {saved_count} new orders and updated {updated_count} orders")
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error committing orders to database: {e}")
            return 0
        
        return saved_count + updated_count
    
    def _create_order(self, order_data: Dict) -> bool:
        """Create new order in database"""
        try:
            order = Order(
                external_id=order_data['external_id'],
                api_source=order_data['api_source'],
                network=order_data['network'],
                amount=order_data['amount'],
                data_volume=order_data.get('data_volume'),
                status=order_data['status'],
                customer_name=order_data.get('customer_name'),
                customer_phone=order_data['customer_phone'],
                customer_email=order_data.get('customer_email'),
                order_date=order_data.get('order_date') or datetime.utcnow(),
                processed_date=order_data.get('processed_date'),
                transaction_id=order_data.get('transaction_id'),
                reference_number=order_data.get('reference_number'),
                notes=order_data.get('notes')
            )
            
            db.session.add(order)
            return True
            
        except Exception as e:
            logger.error(f"Error creating order: {e}")
            return False
    
    def _update_order(self, existing_order: Order, order_data: Dict) -> bool:
        """Update existing order with new data"""
        try:
            # Update fields that might have changed
            fields_to_update = [
                'status', 'amount', 'data_volume', 'customer_name', 
                'customer_email', 'processed_date', 'transaction_id', 
                'reference_number', 'notes'
            ]
            
            updated = False
            for field in fields_to_update:
                new_value = order_data.get(field)
                if new_value is not None:
                    current_value = getattr(existing_order, field)
                    if current_value != new_value:
                        setattr(existing_order, field, new_value)
                        updated = True
            
            if updated:
                existing_order.updated_at = datetime.utcnow()
            
            return updated
            
        except Exception as e:
            logger.error(f"Error updating order: {e}")
            return False
    
    def sync_single_order(self, api_source: APISource, order_id: str) -> bool:
        """
        Sync a single order by ID
        
        Args:
            api_source: Which API to fetch from
            order_id: External order ID
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if api_source == APISource.MOOLRE:
                order_data = self.moolre_api.fetch_order_by_id(order_id)
            elif api_source == APISource.ARKESEL:
                order_data = self.arkesel_api.fetch_order_by_id(order_id)
            else:
                logger.error(f"Unknown API source: {api_source}")
                return False
            
            if not order_data:
                logger.warning(f"Order {order_id} not found in {api_source.value} API")
                return False
            
            # Save to database
            success = self._save_orders_to_db([order_data], api_source) > 0
            return success
            
        except Exception as e:
            logger.error(f"Error syncing single order {order_id} from {api_source.value}: {e}")
            return False
    
    def get_sync_status(self) -> Dict:
        """Get current synchronization status"""
        try:
            # Get order counts by API source
            moolre_count = Order.query.filter_by(api_source=APISource.MOOLRE).count()
            arkesel_count = Order.query.filter_by(api_source=APISource.ARKESEL).count()
            total_count = Order.query.count()
            
            # Get latest order dates
            latest_moolre_order = Order.query.filter_by(api_source=APISource.MOOLRE)\
                .order_by(Order.created_at.desc()).first()
            latest_arkesel_order = Order.query.filter_by(api_source=APISource.ARKESEL)\
                .order_by(Order.created_at.desc()).first()
            
            # Test API connections
            moolre_connected = self.moolre_api.test_connection()
            arkesel_connected = self.arkesel_api.test_connection()
            
            return {
                'total_orders': total_count,
                'moolre_orders': moolre_count,
                'arkesel_orders': arkesel_count,
                'latest_moolre_sync': latest_moolre_order.created_at.isoformat() if latest_moolre_order else None,
                'latest_arkesel_sync': latest_arkesel_order.created_at.isoformat() if latest_arkesel_order else None,
                'moolre_api_connected': moolre_connected,
                'arkesel_api_connected': arkesel_connected,
                'last_check': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting sync status: {e}")
            return {
                'error': str(e),
                'last_check': datetime.utcnow().isoformat()
            }
