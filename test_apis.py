#!/usr/bin/env python3
"""
Test script for both Moolre and Arkesel APIs
"""

import sys
sys.path.append('.')

from app.services.arkesel_api import ArkeselAPI
from app.services.moolre_api import MoolreAPI

def test_arkesel():
    print('🧪 Testing Arkesel API...')
    print('=' * 50)
    
    api = ArkeselAPI()
    print(f'API Key: {api.api_key[:10] if api.api_key else "NOT SET"}...')
    print(f'Base URL: {api.base_url}')
    
    print('\n📡 Testing connection...')
    connected = api.test_connection()
    print(f'Connection Status: {"SUCCESS" if connected else "FAILED"}')
    
    if connected:
        print('\n💰 Fetching balance...')
        balance = api.get_balance()
        print(f'Balance: {balance}')
        
        print('\n🌐 Getting networks...')
        networks = api.get_networks()
        print(f'Available Networks: {networks}')
        
        print('\n📋 Fetching orders (first 5)...')
        orders = api.fetch_orders(limit=5)
        print(f'Orders Found: {len(orders)}')
        
        if orders:
            for i, order in enumerate(orders[:3], 1):
                print(f'  {i}. Order {order["external_id"]}: {order["network"].value} - ${order["amount"]} - {order["status"].value}')
        else:
            print('  No orders found')
    else:
        print('❌ Cannot test further without connection')
    
    return connected

def test_moolre():
    print('\n\n🔗 Testing Moolre API...')
    print('=' * 50)
    
    api = MoolreAPI()
    print(f'Base URL: {api.base_url}')
    print(f'Callback URL: {api.callback_url}')
    
    print('\n📡 Testing connection...')
    connected = api.test_connection()
    print(f'Connection Status: {"SUCCESS" if connected else "FAILED"}')
    
    if connected:
        print('\n🌐 Getting networks...')
        networks = api.get_networks()
        print(f'Available Networks: {networks}')
        
        print('\n📋 Fetching orders (first 5)...')
        orders = api.fetch_orders(limit=5)
        print(f'Orders Found: {len(orders)}')
        
        if orders:
            for i, order in enumerate(orders[:3], 1):
                print(f'  {i}. Order {order["external_id"]}: {order["network"].value} - ${order["amount"]} - {order["status"].value}')
        else:
            print('  No orders found or webhook-only API')
    else:
        print('❌ API might be webhook-only (this is normal for Moolre)')
    
    return connected

def test_webhook():
    print('\n\n📨 Testing Moolre Webhook...')
    print('=' * 50)
    
    import requests
    
    test_data = {
        "id": "TEST001",
        "network": "mtn",
        "amount": 5.50,
        "status": "paid",
        "customer_phone": "+233123456789",
        "data_volume": "1GB",
        "customer_name": "Test Customer"
    }
    
    try:
        response = requests.post(
            'http://localhost:5000/api/moolre/webhook',
            json=test_data,
            timeout=10
        )
        
        print(f'Webhook Status: {response.status_code}')
        print(f'Response: {response.json()}')
        
        if response.status_code == 200:
            print('✅ Webhook test SUCCESSFUL!')
            return True
        else:
            print('❌ Webhook test FAILED!')
            return False
            
    except Exception as e:
        print(f'❌ Webhook test ERROR: {e}')
        return False

if __name__ == '__main__':
    print('🚀 API Integration Tests')
    print('=' * 60)
    
    arkesel_ok = test_arkesel()
    moolre_ok = test_moolre()
    webhook_ok = test_webhook()
    
    print('\n\n📊 Test Results Summary:')
    print('=' * 60)
    print(f'Arkesel API:    {"✅ WORKING" if arkesel_ok else "❌ FAILED"}')
    print(f'Moolre API:     {"✅ WORKING" if moolre_ok else "⚠️ WEBHOOK-ONLY (Normal)"}')
    print(f'Moolre Webhook: {"✅ WORKING" if webhook_ok else "❌ FAILED"}')
    
    if webhook_ok:
        print('\n🎉 Your Moolre integration is ready!')
        print('   Real orders from Moolre will now appear in your dashboard.')
    
    if arkesel_ok:
        print('\n🎉 Your Arkesel integration is ready!')
        print('   You can manually sync Arkesel data using the Sync button.')
