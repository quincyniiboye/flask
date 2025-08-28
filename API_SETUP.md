# API Integration Setup Guide

## 🎯 **Current Status**

✅ **Arkesel API**: Configured and ready  
⚠️ **Moolre API**: Webhook setup required  

## 📡 **Arkesel API Setup**

### ✅ **Already Configured**
- **API Key**: `c2hmUW1OUEtkb1VDa2ROREdoeWo`
- **Endpoint**: `https://sms.arkesel.com/sms/api`
- **Authentication**: `api-key` header (not Bearer token)

### 🔧 **How It Works**
The dashboard will attempt to fetch data orders from Arkesel using these endpoints:
- `/data-orders` - For data bundle orders
- `/orders` - General orders
- `/transactions` - Transaction history

### 🧪 **Test Arkesel Connection**
```bash
# Test your Arkesel API
python -c "
from app.services.arkesel_api import ArkeselAPI
api = ArkeselAPI()
print('Connection:', api.test_connection())
orders = api.fetch_orders(limit=5)
print(f'Orders found: {len(orders)}')
"
```

## 🔗 **Moolre API Setup**

### ⚡ **Webhook Configuration Required**

Since Moolre doesn't provide API keys but uses callback URLs, you need to:

#### 1. **Your Webhook URL**
```
http://localhost:5000/api/moolre/webhook
```
*For production, replace `localhost` with your actual domain*

#### 2. **Configure in Moolre Dashboard**
1. Log into your Moolre account
2. Go to **Settings** → **Webhooks** or **API Settings**
3. Add this webhook URL: `http://localhost:5000/api/moolre/webhook`
4. Set events: `order.created`, `order.updated`, `order.completed`

#### 3. **Production Webhook URL**
When you deploy to production, update Moolre with:
```
https://your-domain.com/api/moolre/webhook
```

### 📨 **How Moolre Integration Works**
1. **Customer places order** → Moolre processes
2. **Moolre sends webhook** → Your dashboard receives data
3. **Dashboard stores order** → Available in your interface
4. **Real-time updates** → Order status changes sync automatically

### 🧪 **Test Webhook Endpoint**
```bash
# Test the webhook endpoint
curl -X POST http://localhost:5000/api/moolre/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "id": "TEST001",
    "network": "mtn",
    "amount": 5.50,
    "status": "completed",
    "customer_phone": "+233123456789",
    "data_volume": "1GB"
  }'
```

## 🔧 **Manual Data Import (Alternative)**

If APIs don't have your historical data, you can:

### 1. **CSV Import Format**
Create a CSV file with these columns:
```csv
external_id,api_source,network,amount,data_volume,status,customer_name,customer_phone,customer_email,order_date
ORD001,Moolre,MTN,5.50,1GB,Paid,John Doe,+233123456789,john@example.com,2025-01-15
ORD002,Arkesel,AirtelTigo,3.25,500MB,Pending,Jane Smith,+233987654321,,2025-01-16
```

### 2. **Import Script**
```python
# Run this to import CSV data
import pandas as pd
from run_app import app, Order, NetworkType, OrderStatus, APISource, db
from datetime import datetime

with app.app_context():
    df = pd.read_csv('your_orders.csv')
    
    for _, row in df.iterrows():
        order = Order(
            external_id=row['external_id'],
            api_source=APISource(row['api_source']),
            network=NetworkType(row['network']),
            amount=float(row['amount']),
            data_volume=row['data_volume'],
            status=OrderStatus(row['status']),
            customer_name=row['customer_name'],
            customer_phone=row['customer_phone'],
            customer_email=row.get('customer_email'),
            order_date=datetime.strptime(row['order_date'], '%Y-%m-%d')
        )
        db.session.add(order)
    
    db.session.commit()
    print(f"Imported {len(df)} orders")
```

## 🚀 **Next Steps**

### ✅ **Immediate Actions**
1. **Configure Moolre webhook** in their dashboard
2. **Test both APIs** using the commands above
3. **Add your API keys** to `.env` file (already done for Arkesel)

### 📊 **Expected Results**
- **Arkesel orders** will sync automatically every 30 minutes
- **Moolre orders** will appear real-time via webhooks
- **Dashboard will show** unified view of all orders
- **Export functionality** will include all data sources

## 🔍 **Troubleshooting**

### Arkesel Issues
- **401 Unauthorized**: Check API key is correct
- **404 Not Found**: API endpoint might have changed
- **No orders**: Account might not have data bundle orders

### Moolre Issues
- **Webhook not received**: Check URL configuration in Moolre dashboard
- **Invalid data**: Check webhook payload format
- **Connection refused**: Ensure your server is accessible

### Dashboard Issues
- **Orders not appearing**: Check browser console for JavaScript errors
- **Login problems**: Verify admin credentials (admin/admin123)
- **Sync errors**: Check server logs for API connection issues

## 📞 **Contact Information**

- **Arkesel Support**: Check their website documentation
- **Moolre Support**: Contact them for webhook setup assistance
- **Dashboard Issues**: Check the logs in your terminal

## 🎯 **Success Checklist**

- [ ] Arkesel API key configured and tested
- [ ] Moolre webhook URL added to their dashboard
- [ ] Dashboard shows orders from both sources
- [ ] Real-time sync working for new orders
- [ ] Export functionality working
- [ ] Authentication working (admin/admin123)

Your dashboard is now configured for both APIs! 🎉
