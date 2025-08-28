"""
Moolre API Integration Service
Handles authentication and data fetching from app.moolre.com
"""

import os
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime
from app.models.order import NetworkType, OrderStatus, APISource

logger = logging.getLogger(__name__)

class MoolreAPI:
    """Service for interacting with Moolre API"""
    
    def __init__(self):
        self.base_url = os.getenv('MOOLRE_BASE_URL', 'https://app.moolre.com')
        self.callback_url = os.getenv('MOOLRE_CALLBACK_URL', 'http://localhost:5000/api/moolre/webhook')
        self.session = requests.Session()
        
        logger.info(f"Moolre API configured with callback URL: {self.callback_url}")
        
        # Set default headers for webhook requests
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'User-Agent': 'Ghanaian-Data-Dashboard/1.0'
        })
    
    def test_connection(self) -> bool:
        """Test API connection and authentication"""
        try:
            response = self.session.get(f'{self.base_url}/auth/test')
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to test Moolre API connection: {e}")
            return False
    
    def fetch_orders(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """
        Fetch orders from Moolre API
        
        Args:
            limit: Number of orders to fetch
            offset: Offset for pagination
            
        Returns:
            List of order dictionaries
        """
        try:
            params = {
                'limit': limit,
                'offset': offset,
                'include_details': True
            }
            
            response = self.session.get(f'{self.base_url}/orders', params=params)
            response.raise_for_status()
            
            data = response.json()
            orders = data.get('orders', []) if isinstance(data, dict) else data
            
            # Normalize order data to our format
            normalized_orders = []
            for order in orders:
                normalized_order = self._normalize_order(order)
                if normalized_order:
                    normalized_orders.append(normalized_order)
            
            return normalized_orders
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch orders from Moolre API: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching Moolre orders: {e}")
            return []
    
    def fetch_order_by_id(self, order_id: str) -> Optional[Dict]:
        """
        Fetch a specific order by ID
        
        Args:
            order_id: External order ID
            
        Returns:
            Order dictionary or None if not found
        """
        try:
            response = self.session.get(f'{self.base_url}/orders/{order_id}')
            response.raise_for_status()
            
            order_data = response.json()
            return self._normalize_order(order_data)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch order {order_id} from Moolre API: {e}")
            return None
    
    def _normalize_order(self, raw_order: Dict) -> Optional[Dict]:
        """
        Normalize raw order data from Moolre API to our standard format
        
        Args:
            raw_order: Raw order data from API
            
        Returns:
            Normalized order dictionary
        """
        try:
            # Map Moolre fields to our standard format
            # Note: These field mappings may need adjustment based on actual API response
            
            # Determine network type
            network_mapping = {
                'mtn': NetworkType.MTN,
                'airteltigo': NetworkType.AIRTELTIGO,
                'telecel': NetworkType.TELECEL,
                'vodafone': NetworkType.TELECEL,  # Vodafone is now Telecel
            }
            
            network_name = raw_order.get('network', '').lower()
            network = network_mapping.get(network_name)
            if not network:
                logger.warning(f"Unknown network type: {network_name}")
                return None
            
            # Determine order status
            status_mapping = {
                'completed': OrderStatus.COMPLETED,
                'paid': OrderStatus.PAID,
                'pending': OrderStatus.PENDING,
                'unpaid': OrderStatus.UNPAID,
                'cancelled': OrderStatus.CANCELLED,
                'failed': OrderStatus.CANCELLED
            }
            
            status_name = raw_order.get('status', '').lower()
            status = status_mapping.get(status_name, OrderStatus.PENDING)
            
            # Parse date strings
            order_date = self._parse_date(raw_order.get('created_at') or raw_order.get('order_date'))
            processed_date = self._parse_date(raw_order.get('processed_at'))
            
            normalized_order = {
                'external_id': str(raw_order.get('id') or raw_order.get('order_id')),
                'api_source': APISource.MOOLRE,
                'network': network,
                'amount': float(raw_order.get('amount', 0)),
                'data_volume': raw_order.get('data_volume') or raw_order.get('bundle_size'),
                'status': status,
                'customer_name': raw_order.get('customer_name') or raw_order.get('recipient_name'),
                'customer_phone': raw_order.get('customer_phone') or raw_order.get('phone_number'),
                'customer_email': raw_order.get('customer_email'),
                'order_date': order_date,
                'processed_date': processed_date,
                'transaction_id': raw_order.get('transaction_id') or raw_order.get('txn_id'),
                'reference_number': raw_order.get('reference') or raw_order.get('ref_number'),
                'notes': raw_order.get('notes') or raw_order.get('description')
            }
            
            return normalized_order
            
        except Exception as e:
            logger.error(f"Error normalizing Moolre order data: {e}")
            logger.error(f"Raw order data: {raw_order}")
            return None
    
    def _parse_date(self, date_string: str) -> Optional[datetime]:
        """Parse date string to datetime object"""
        if not date_string:
            return None
            
        try:
            # Try common date formats
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%dT%H:%M:%S',
                '%Y-%m-%dT%H:%M:%SZ',
                '%Y-%m-%d',
                '%d-%m-%Y %H:%M:%S',
                '%d/%m/%Y %H:%M:%S'
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(date_string, fmt)
                except ValueError:
                    continue
            
            logger.warning(f"Could not parse date: {date_string}")
            return None
            
        except Exception as e:
            logger.error(f"Error parsing date {date_string}: {e}")
            return None
    
    def get_networks(self) -> List[str]:
        """Get list of available networks from Moolre API"""
        try:
            response = self.session.get(f'{self.base_url}/networks')
            response.raise_for_status()
            
            data = response.json()
            return data.get('networks', ['MTN', 'AirtelTigo', 'Telecel'])
            
        except Exception as e:
            logger.error(f"Failed to fetch networks from Moolre API: {e}")
            return ['MTN', 'AirtelTigo', 'Telecel']  # Default networks
