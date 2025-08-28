# Deployment Guide - Ghanaian Data Dashboard

## Pre-Deployment Steps

### 1. Install Python Dependencies

```bash
# Install all required packages
pip install -r requirements.txt
```

### 2. Environment Setup

Create a `.env` file based on `.env.example`:

```bash
# Copy the template
copy .env.example .env

# Edit the .env file with your actual API credentials:
MOOLRE_API_KEY=your_actual_moolre_api_key
ARKESEL_API_KEY=your_actual_arkesel_api_key
FLASK_SECRET_KEY=your_very_secure_secret_key_here
ADMIN_USERNAME=your_admin_username
ADMIN_PASSWORD=your_secure_admin_password
```

### 3. Quick Test

Test the application setup:

```bash
# Run the application
python run_app.py

# You should see output like:
# Starting Ghanaian Data Dashboard on port 5000
# Created default admin user: admin / admin123
# Added sample orders for testing
# Dashboard URL: http://localhost:5000
```

## Production Deployment

### 1. Server Requirements

**Minimum Requirements:**
- Python 3.7+
- 1GB RAM
- 10GB storage
- Ubuntu 20.04 or Windows Server 2019+

**Recommended:**
- Python 3.9+
- 2GB+ RAM
- 20GB+ storage
- SSL certificate for HTTPS

### 2. Production Configuration

Create production `.env` file:

```bash
# Production settings
FLASK_ENV=production
FLASK_SECRET_KEY=very-long-random-secure-key-here
DATABASE_URL=postgresql://user:password@localhost:5432/dashboard_db

# API Configuration
MOOLRE_API_KEY=your_production_moolre_key
ARKESEL_API_KEY=your_production_arkesel_key

# Admin Configuration
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure-admin-password

# Server Configuration
PORT=5000
SYNC_INTERVAL_MINUTES=15
```

### 3. Database Setup (Production)

For PostgreSQL (recommended for production):

```bash
# Install PostgreSQL
# Ubuntu/Debian:
sudo apt-get install postgresql postgresql-contrib python3-dev libpq-dev

# Windows: Download and install from postgresql.org

# Create database
sudo -u postgres psql
CREATE DATABASE dashboard_db;
CREATE USER dashboard_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE dashboard_db TO dashboard_user;
\q

# Update DATABASE_URL in .env:
DATABASE_URL=postgresql://dashboard_user:secure_password@localhost:5432/dashboard_db
```

### 4. Web Server Setup (Production)

#### Option A: Using Gunicorn (Linux)

```bash
# Install Gunicorn
pip install gunicorn

# Create gunicorn service file
sudo nano /etc/systemd/system/dashboard.service

[Unit]
Description=Ghanaian Data Dashboard
After=network.target

[Service]
User=your-username
Group=www-data
WorkingDirectory=/path/to/ghanaian-data-dashboard
Environment="PATH=/path/to/ghanaian-data-dashboard/venv/bin"
ExecStart=/path/to/ghanaian-data-dashboard/venv/bin/gunicorn --workers 3 --bind unix:dashboard.sock -m 007 run_app:app
Restart=always

[Install]
WantedBy=multi-user.target

# Start the service
sudo systemctl daemon-reload
sudo systemctl start dashboard
sudo systemctl enable dashboard
```

#### Option B: Direct Python (Development/Small Scale)

```bash
# Run directly
python run_app.py

# Or with specific host/port
python -c "
import os
os.environ['PORT'] = '8080'
os.environ['FLASK_ENV'] = 'production'
exec(open('run_app.py').read())
"
```

### 5. Nginx Configuration (Optional but Recommended)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        include proxy_params;
        proxy_pass http://unix:/path/to/dashboard.sock;
    }

    location /static/ {
        alias /path/to/ghanaian-data-dashboard/app/static/;
    }
}
```

## Testing Checklist

### Functional Tests

- [ ] **Login System**
  - [ ] Can login with admin credentials
  - [ ] Invalid login shows error message
  - [ ] Logout works properly

- [ ] **Dashboard Loading**
  - [ ] Main page loads without errors
  - [ ] Summary cards display data
  - [ ] Charts render properly

- [ ] **Order Management**
  - [ ] Orders table loads with sample data
  - [ ] Filters work (status, network, source)
  - [ ] Search functionality works
  - [ ] Pagination works
  - [ ] Sorting by columns works

- [ ] **Order Details**
  - [ ] Clicking "View" opens order details modal
  - [ ] All order information displays correctly
  - [ ] Modal can be closed

- [ ] **API Integration**
  - [ ] Sync status shows connection status
  - [ ] Manual sync works (admin only)
  - [ ] API error handling works

### Performance Tests

- [ ] **Load Time**
  - [ ] Dashboard loads in under 3 seconds
  - [ ] Large order lists (1000+ orders) load efficiently
  - [ ] Filtering is responsive

- [ ] **Memory Usage**
  - [ ] Application uses reasonable memory (<500MB for basic usage)
  - [ ] No memory leaks during extended use

### Security Tests

- [ ] **Authentication**
  - [ ] Cannot access dashboard without login
  - [ ] Session expires appropriately
  - [ ] Password is properly hashed

- [ ] **Data Protection**
  - [ ] API keys are not visible in browser
  - [ ] SQL injection protection (use parameterized queries)
  - [ ] XSS protection (data is properly escaped)

## API Integration Testing

### Moolre API

```python
# Test Moolre connection
python -c "
from app.services.moolre_api import MoolreAPI
api = MoolreAPI()
print('Moolre API connected:', api.test_connection())
orders = api.fetch_orders(limit=5)
print(f'Fetched {len(orders)} orders')
"
```

### Arkesel API

```python
# Test Arkesel connection
python -c "
from app.services.arkesel_api import ArkeselAPI
api = ArkeselAPI()
print('Arkesel API connected:', api.test_connection())
orders = api.fetch_orders(limit=5)
print(f'Fetched {len(orders)} orders')
"
```

## Monitoring and Maintenance

### 1. Log Files

Monitor these logs:
- Application logs: Check console output or configure logging to files
- Web server logs: `/var/log/nginx/` (if using Nginx)
- System logs: `/var/log/syslog` or Windows Event Viewer

### 2. Database Maintenance

```bash
# SQLite maintenance
sqlite3 orders.db "VACUUM;"

# PostgreSQL maintenance
psql -d dashboard_db -c "VACUUM ANALYZE;"
```

### 3. Backup Strategy

```bash
# Database backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)

# SQLite backup
cp orders.db "backups/orders_$DATE.db"

# PostgreSQL backup
pg_dump dashboard_db > "backups/dashboard_$DATE.sql"
```

### 4. Update Procedure

```bash
# 1. Backup current installation
cp -r ghanaian-data-dashboard ghanaian-data-dashboard.backup

# 2. Pull updates (if using version control)
git pull origin main

# 3. Update dependencies
pip install -r requirements.txt --upgrade

# 4. Test in development mode
FLASK_ENV=development python run_app.py

# 5. If tests pass, restart production service
sudo systemctl restart dashboard
```

## Troubleshooting Common Issues

### Issue: Application won't start

**Solution:**
```bash
# Check Python path
which python
python --version

# Check dependencies
pip list | grep -E "(Flask|SQLAlchemy)"

# Check permissions
ls -la run_app.py
```

### Issue: Database connection errors

**Solution:**
```bash
# Check database file exists (SQLite)
ls -la orders.db

# Check PostgreSQL connection
psql -d dashboard_db -c "SELECT 1;"

# Check environment variables
echo $DATABASE_URL
```

### Issue: API sync not working

**Solution:**
```bash
# Test API keys
curl -H "Authorization: Bearer $MOOLRE_API_KEY" https://app.moolre.com/api/test

# Check network connectivity
ping app.moolre.com
ping arkesel.com

# Review API service logs
python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
from app.services.sync_service import SyncService
sync = SyncService()
sync.sync_all_data()
"
```

## Performance Optimization

### Database Optimization

```sql
-- Add indexes for better query performance
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_network ON orders(network);
CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_orders_api_source ON orders(api_source);
```

### Application Caching

Add Redis for caching (optional):

```python
# requirements.txt addition
redis==4.3.4
flask-caching==2.0.2

# In app configuration
from flask_caching import Cache
cache = Cache(app, config={'CACHE_TYPE': 'redis'})
```

### Static File Serving

For production, serve static files through Nginx:

```nginx
location /static/ {
    alias /path/to/dashboard/app/static/;
    expires 30d;
    add_header Cache-Control "public, immutable";
}
```

## Success Metrics

The deployment is successful when:

1. **Functionality**: All features work as expected
2. **Performance**: Dashboard loads in <3 seconds
3. **Reliability**: 99%+ uptime
4. **Security**: No unauthorized access possible
5. **Integration**: APIs sync data successfully
6. **Usability**: Users can effectively manage orders

## Support and Maintenance

### Daily Tasks
- [ ] Monitor application logs
- [ ] Check API sync status
- [ ] Verify dashboard accessibility

### Weekly Tasks
- [ ] Review order data accuracy
- [ ] Check system resource usage
- [ ] Test backup and restore procedures

### Monthly Tasks
- [ ] Update dependencies (if needed)
- [ ] Review security logs
- [ ] Performance optimization review
- [ ] User feedback collection

Your Ghanaian Data Dashboard is now ready for deployment and production use!
