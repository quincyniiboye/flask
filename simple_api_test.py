#!/usr/bin/env python3
"""
Simple API test using direct HTTP requests
"""

import requests
import json
from datetime import datetime

def test_arkesel_direct():
    """Test Arkesel API directly with HTTP requests"""
    print('🧪 Testing Arkesel API (Direct HTTP)...')
    print('=' * 50)
    
    api_key = "c2hmUW1OUEtkb1VDa2ROREdoeWo"
    base_url = "https://sms.arkesel.com/sms/api"
    
    headers = {
        'api-key': api_key,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    print(f'API Key: {api_key[:10]}...')
    print(f'Base URL: {base_url}')
    
    # Test connection with user endpoint
    print('\n📡 Testing connection...')
    try:
        response = requests.get(f'{base_url}/user', headers=headers, timeout=10)
        print(f'Status Code: {response.status_code}')
        
        if response.status_code == 200:
            print('✅ Connection SUCCESS')
            user_data = response.json()
            print(f'User Data: {json.dumps(user_data, indent=2)}')
        else:
            print('❌ Connection FAILED')
            print(f'Response: {response.text}')
            return False
            
    except Exception as e:
        print(f'❌ Connection ERROR: {e}')
        return False
    
    # Test balance endpoint
    print('\n💰 Testing balance endpoint...')
    try:
        balance_response = requests.get(f'{base_url}/user/balance', headers=headers, timeout=10)
        if balance_response.status_code != 200:
            balance_response = requests.get(f'{base_url}/balance', headers=headers, timeout=10)
        
        print(f'Balance Status: {balance_response.status_code}')
        if balance_response.status_code == 200:
            balance_data = balance_response.json()
            print(f'Balance: {json.dumps(balance_data, indent=2)}')
        else:
            print(f'Balance Response: {balance_response.text}')
    except Exception as e:
        print(f'Balance Error: {e}')
    
    # Test data orders endpoint
    print('\n📋 Testing data orders endpoint...')
    endpoints_to_try = ['/data-orders', '/orders', '/transactions', '/bundles/orders']
    
    for endpoint in endpoints_to_try:
        try:
            print(f'  Trying: {base_url}{endpoint}')
            response = requests.get(f'{base_url}{endpoint}', headers=headers, timeout=10)
            print(f'  Status: {response.status_code}')
            
            if response.status_code == 200:
                data = response.json()
                print(f'  ✅ SUCCESS - Found data: {type(data)}')
                if isinstance(data, dict):
                    print(f'     Keys: {list(data.keys())}')
                elif isinstance(data, list):
                    print(f'     Items: {len(data)}')
                
                print(f'  Sample Response: {json.dumps(data, indent=2)[:500]}...')
                break
            else:
                print(f'  ❌ FAILED - {response.text[:100]}')
        except Exception as e:
            print(f'  ❌ ERROR - {e}')
    
    return True

def test_moolre_webhook():
    """Test Moolre webhook endpoint"""
    print('\n\n📨 Testing Moolre Webhook...')
    print('=' * 50)
    
    test_data = {
        "id": "TEST_" + datetime.now().strftime('%Y%m%d_%H%M%S'),
        "network": "mtn",
        "amount": 5.50,
        "status": "paid",
        "customer_phone": "+233123456789",
        "data_volume": "1GB",
        "customer_name": "Test Customer",
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    
    print(f'Test Payload: {json.dumps(test_data, indent=2)}')
    
    try:
        response = requests.post(
            'http://localhost:5000/api/moolre/webhook',
            json=test_data,
            timeout=10
        )
        
        print(f'\n📡 Webhook Response:')
        print(f'Status Code: {response.status_code}')
        print(f'Response: {response.json()}')
        
        if response.status_code == 200:
            print('\n✅ Webhook test SUCCESSFUL!')
            print('   Check your dashboard - a test order should appear!')
            return True
        else:
            print('\n❌ Webhook test FAILED!')
            return False
            
    except Exception as e:
        print(f'\n❌ Webhook test ERROR: {e}')
        return False

if __name__ == '__main__':
    print('🚀 API Integration Tests')
    print('=' * 60)
    
    print('📋 What These APIs Do:')
    print('   🔗 Moolre: Mobile data bundle sales platform')
    print('   📨 Arkesel: SMS and data services platform')
    print('   📊 Dashboard: Unified view of all orders')
    
    arkesel_ok = test_arkesel_direct()
    webhook_ok = test_moolre_webhook()
    
    print('\n\n📊 Test Results Summary:')
    print('=' * 60)
    print(f'Arkesel API:    {"✅ WORKING" if arkesel_ok else "❌ FAILED"}')
    print(f'Moolre Webhook: {"✅ WORKING" if webhook_ok else "❌ FAILED"}')
    
    if webhook_ok:
        print('\n🎉 Your Moolre integration is ready!')
        print('   Real orders from Moolre will now appear in your dashboard.')
    
    if arkesel_ok:
        print('\n🎉 Your Arkesel integration is ready!')
        print('   You can manually sync Arkesel data using the Sync button.')
