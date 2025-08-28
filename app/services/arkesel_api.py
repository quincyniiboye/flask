"""
Arkesel API Integration Service
Handles authentication and data fetching from arkesel.com
"""

import os
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime
from app.models.order import NetworkType, OrderStatus, APISource

logger = logging.getLogger(__name__)

class ArkeselAPI:
    """Service for interacting with Arkesel API"""
    
    def __init__(self):
        self.api_key = os.getenv('ARKESEL_API_KEY')
        self.base_url = os.getenv('ARKESEL_BASE_URL', 'https://arkesel.com/api')
        self.session = requests.Session()
        
        if not self.api_key:
            logger.warning("ARKESEL_API_KEY not set in environment variables")
        
        # Set default headers - Arkesel uses api-key header, not Bearer token
        self.session.headers.update({
            'api-key': self.api_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def test_connection(self) -> bool:
        """Test API connection and authentication"""
        try:
            response = self.session.get(f'{self.base_url}/user')
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to test Arkesel API connection: {e}")
            return False
    
    def fetch_orders(self, limit: int = 100, page: int = 1) -> List[Dict]:
        """
        Fetch orders from Arkesel API
        
        Args:
            limit: Number of orders to fetch per page
            page: Page number for pagination
            
        Returns:
            List of order dictionaries
        """
        try:
            params = {
                'per_page': limit,
                'page': page,
                'include': 'details'
            }
            
            # Arkesel might have different endpoint names
            # Try common variations
            endpoints_to_try = [
                '/data-orders',
                '/orders',
                '/transactions',
                '/bundles/orders'
            ]
            
            for endpoint in endpoints_to_try:
                try:
                    response = self.session.get(f'{self.base_url}{endpoint}', params=params)
                    if response.status_code == 200:
                        break
                except:
                    continue
            else:
                logger.error("Could not find valid orders endpoint for Arkesel API")
                return []
            
            response.raise_for_status()
            data = response.json()
            
            # Extract orders from response (structure may vary)
            orders = []
            if isinstance(data, dict):
                orders = data.get('data', data.get('orders', data.get('transactions', [])))
            elif isinstance(data, list):
                orders = data
            
            # Normalize order data to our format
            normalized_orders = []
            for order in orders:
                normalized_order = self._normalize_order(order)
                if normalized_order:
                    normalized_orders.append(normalized_order)
            
            return normalized_orders
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch orders from Arkesel API: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching Arkesel orders: {e}")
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
            endpoints_to_try = [
                f'/data-orders/{order_id}',
                f'/orders/{order_id}',
                f'/transactions/{order_id}'
            ]
            
            for endpoint in endpoints_to_try:
                try:
                    response = self.session.get(f'{self.base_url}{endpoint}')
                    if response.status_code == 200:
                        order_data = response.json()
                        return self._normalize_order(order_data)
                except:
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to fetch order {order_id} from Arkesel API: {e}")
            return None
    
    def _normalize_order(self, raw_order: Dict) -> Optional[Dict]:
        """
        Normalize raw order data from Arkesel API to our standard format
        
        Args:
            raw_order: Raw order data from API
            
        Returns:
            Normalized order dictionary
        """
        try:
            # Map Arkesel fields to our standard format
            # Note: These field mappings may need adjustment based on actual API response
            
            # Determine network type
            network_mapping = {
                'mtn': NetworkType.MTN,
                'mtn-gh': NetworkType.MTN,
                'airteltigo': NetworkType.AIRTELTIGO,
                'airtel-tigo': NetworkType.AIRTELTIGO,
                'tigo': NetworkType.AIRTELTIGO,
                'telecel': NetworkType.TELECEL,
                'vodafone': NetworkType.TELECEL,  # Vodafone is now Telecel
            }
            
            network_name = raw_order.get('network', raw_order.get('operator', '')).lower()
            network = network_mapping.get(network_name)
            if not network:
                logger.warning(f"Unknown network type: {network_name}")
                return None
            
            # Determine order status
            status_mapping = {
                'successful': OrderStatus.COMPLETED,
                'completed': OrderStatus.COMPLETED,
                'paid': OrderStatus.PAID,
                'pending': OrderStatus.PENDING,
                'processing': OrderStatus.PENDING,
                'unpaid': OrderStatus.UNPAID,
                'cancelled': OrderStatus.CANCELLED,
                'failed': OrderStatus.CANCELLED,
                'error': OrderStatus.CANCELLED
            }
            
            status_name = raw_order.get('status', raw_order.get('state', '')).lower()
            status = status_mapping.get(status_name, OrderStatus.PENDING)
            
            # Parse date strings
            order_date = self._parse_date(
                raw_order.get('created_at') or 
                raw_order.get('date_created') or 
                raw_order.get('timestamp')
            )
            processed_date = self._parse_date(
                raw_order.get('processed_at') or 
                raw_order.get('completed_at')
            )
            
            normalized_order = {
                'external_id': str(
                    raw_order.get('id') or 
                    raw_order.get('transaction_id') or 
                    raw_order.get('order_id')
                ),
                'api_source': APISource.ARKESEL,
                'network': network,
                'amount': float(raw_order.get('amount', raw_order.get('cost', 0))),
                'data_volume': (
                    raw_order.get('data_volume') or 
                    raw_order.get('bundle_volume') or
                    raw_order.get('package')
                ),
                'status': status,
                'customer_name': (
                    raw_order.get('customer_name') or 
                    raw_order.get('recipient_name') or
                    raw_order.get('name')
                ),
                'customer_phone': (
                    raw_order.get('customer_phone') or 
                    raw_order.get('phone_number') or
                    raw_order.get('msisdn') or
                    raw_order.get('recipient')
                ),
                'customer_email': raw_order.get('customer_email') or raw_order.get('email'),
                'order_date': order_date,
                'processed_date': processed_date,
                'transaction_id': (
                    raw_order.get('transaction_id') or 
                    raw_order.get('txn_id') or
                    raw_order.get('reference_id')
                ),
                'reference_number': (
                    raw_order.get('reference') or 
                    raw_order.get('ref_number') or
                    raw_order.get('external_reference')
                ),
                'notes': raw_order.get('notes') or raw_order.get('description') or raw_order.get('message')
            }
            
            return normalized_order
            
        except Exception as e:
            logger.error(f"Error normalizing Arkesel order data: {e}")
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
                '%Y-%m-%dT%H:%M:%S.%fZ',
                '%Y-%m-%d',
                '%d-%m-%Y %H:%M:%S',
                '%d/%m/%Y %H:%M:%S',
                '%Y/%m/%d %H:%M:%S'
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
        """Get list of available networks from Arkesel API"""
        try:
            response = self.session.get(f'{self.base_url}/operators')
            if response.status_code != 200:
                response = self.session.get(f'{self.base_url}/networks')
            
            response.raise_for_status()
            
            data = response.json()
            networks = data.get('operators', data.get('networks', ['MTN', 'AirtelTigo', 'Telecel']))
            
            return networks
            
        except Exception as e:
            logger.error(f"Failed to fetch networks from Arkesel API: {e}")
            return ['MTN', 'AirtelTigo', 'Telecel']  # Default networks
    
    def get_balance(self) -> Optional[Dict]:
        """Get account balance from Arkesel API"""
        try:
            response = self.session.get(f'{self.base_url}/user/balance')
            if response.status_code != 200:
                response = self.session.get(f'{self.base_url}/balance')
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to fetch balance from Arkesel API: {e}")
            return None
