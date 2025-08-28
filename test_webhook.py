#!/usr/bin/env python3

import requests
import json
from datetime import datetime

def test_webhook():
    test_data = {
        'id': 'TEST_' + datetime.now().strftime('%Y%m%d_%H%M%S'),
        'network': 'mtn',
        'amount': 5.50,
        'status': 'paid',
        'customer_phone': '+233123456789',
        'data_volume': '1GB',
        'customer_name': 'Test Customer',
        'created_at': datetime.utcnow().isoformat() + 'Z'
    }

    print('📨 Testing Moolre Webhook...')
    print('Payload:', json.dumps(test_data, indent=2))

    try:
        response = requests.post(
            'http://localhost:5000/api/moolre/webhook',
            json=test_data,
            timeout=10
        )
        
        print(f'Status: {response.status_code}')
        print(f'Response: {response.json()}')
        
        if response.status_code == 200:
            print('✅ Webhook SUCCESS! Check your dashboard.')
            return True
        else:
            print('❌ Webhook FAILED!')
            return False
            
    except Exception as e:
        print(f'❌ ERROR: {e}')
        return False

if __name__ == '__main__':
    test_webhook()
