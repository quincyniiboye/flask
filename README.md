# Ghanaian Data Orders Dashboard

A comprehensive web dashboard for managing and tracking data orders from Moolre and Arkesel APIs. This dashboard integrates with both APIs to provide unified order management, reporting, and analytics for Ghanaian telecom networks (MTN, AirtelTigo, and Telecel).

## Features

### Core Functionality
- **Multi-API Integration**: Seamlessly integrates with both Moolre and Arkesel APIs
- **Network Support**: Supports all major Ghanaian networks (MTN, AirtelTigo, Telecel)
- **Order Management**: View, filter, and search orders across all sources
- **Status Tracking**: Track orders by status (Paid, Unpaid, Pending, Completed, Cancelled)
- **Real-time Sync**: Automated synchronization with external APIs

### Dashboard Features
- **Summary Cards**: Quick overview of total orders, amounts, and status breakdown
- **Interactive Charts**: Daily order trends and network distribution visualization
- **Advanced Filtering**: Filter by status, network, API source, date range, and search terms
- **Sorting & Pagination**: Efficient data browsing with sortable columns
- **Order Details**: Detailed view of individual orders with all customer and transaction information

### Data Export
- **Multiple Formats**: Export to CSV, Excel, and PDF
- **Filtered Exports**: Export only the data that matches your current filters
- **Comprehensive Reports**: Include summary statistics and detailed order information

### Security & Authentication
- **User Authentication**: Secure login system with session management
- **Role-based Access**: Admin and regular user roles
- **API Key Management**: Secure storage of API credentials
- **Password Security**: Encrypted password storage

## Quick Start

### Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

### Installation

1. **Clone or download the project**:
   ```bash
   cd ghanaian-data-dashboard
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables** (optional):
   ```bash
   cp .env.example .env
   ```
   Edit `.env` file with your API keys and settings:
   ```
   MOOLRE_API_KEY=your_moolre_api_key_here
   ARKESEL_API_KEY=your_arkesel_api_key_here
   FLASK_SECRET_KEY=your_secure_secret_key_here
   ADMIN_USERNAME=admin
   ADMIN_PASSWORD=your_secure_password_here
   ```

4. **Run the application**:
   ```bash
   python run_app.py
   ```

5. **Access the dashboard**:
   Open your web browser and go to `http://localhost:5000`

### Default Login
- **Username**: `admin`
- **Password**: `admin123`

**⚠️ Important**: Change the default password immediately after first login!

## Project Structure

```
ghanaian-data-dashboard/
│
├── app/
│   ├── static/
│   │   ├── css/
│   │   │   └── styles.css           # Dashboard styling
│   │   ├── js/
│   │   │   └── app.js               # Frontend JavaScript
│   │   └── index.html               # Main dashboard page
│   │
│   ├── models/                      # Database models
│   │   ├── order.py                 # Order data model
│   │   └── user.py                  # User authentication model
│   │
│   ├── services/                    # Business logic services
│   │   ├── moolre_api.py           # Moolre API integration
│   │   ├── arkesel_api.py          # Arkesel API integration
│   │   ├── sync_service.py         # Data synchronization
│   │   └── export_service.py       # Data export functionality
│   │
│   └── api/                        # REST API endpoints
│       ├── routes.py               # Main API routes
│       └── auth.py                 # Authentication routes
│
├── run_app.py                      # Simplified application runner
├── app.py                          # Main application file (alternative)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
└── README.md                       # This file
```

## API Integration

### Moolre API
The dashboard integrates with the Moolre API to fetch data orders. Configure your API key in the environment variables:

```bash
MOOLRE_API_KEY=your_api_key_here
MOOLRE_BASE_URL=https://app.moolre.com/api
```

### Arkesel API
Similarly, configure the Arkesel API:

```bash
ARKESEL_API_KEY=your_api_key_here
ARKESEL_BASE_URL=https://arkesel.com/api
```

**Note**: The API integration modules are designed to be flexible and will attempt to work with common API endpoint patterns. You may need to adjust the field mappings in `app/services/moolre_api.py` and `app/services/arkesel_api.py` based on the actual API response formats.

## Usage Guide

### Dashboard Overview
1. **Login** with your credentials
2. **Summary Cards** show key metrics at the top
3. **Charts** provide visual insights into order trends
4. **Order Table** displays detailed order information

### Filtering Orders
Use the filter controls to narrow down orders:
- **Status**: Filter by order status (Paid, Unpaid, etc.)
- **Network**: Filter by telecom network (MTN, AirtelTigo, Telecel)
- **Source**: Filter by API source (Moolre, Arkesel)
- **Date Range**: Filter orders within specific dates
- **Search**: Search by customer phone, name, or order ID

### Exporting Data
1. Apply any desired filters
2. Click the **Export** dropdown button
3. Choose your preferred format (CSV, Excel, PDF)
4. File will be downloaded automatically

### Managing Orders
- Click **View** button on any order to see detailed information
- Use column headers to sort data
- Navigate through pages using pagination controls

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `FLASK_SECRET_KEY` | Secret key for session security | `dev-secret-key` |
| `DATABASE_URL` | Database connection string | `sqlite:///orders.db` |
| `MOOLRE_API_KEY` | Moolre API authentication key | None |
| `MOOLRE_BASE_URL` | Moolre API base URL | `https://app.moolre.com/api` |
| `ARKESEL_API_KEY` | Arkesel API authentication key | None |
| `ARKESEL_BASE_URL` | Arkesel API base URL | `https://arkesel.com/api` |
| `ADMIN_USERNAME` | Default admin username | `admin` |
| `ADMIN_PASSWORD` | Default admin password | `admin123` |
| `SYNC_INTERVAL_MINUTES` | API sync interval | `30` |
| `PORT` | Server port | `5000` |
| `FLASK_ENV` | Environment mode | `development` |

### Database
The application uses SQLite by default, which requires no additional setup. For production, you can use PostgreSQL or MySQL by changing the `DATABASE_URL`.

### Sync Configuration
Orders are automatically synchronized from the APIs every 30 minutes (configurable). Admin users can also trigger manual sync from the dashboard.

## API Endpoints

The dashboard provides REST API endpoints for integration:

### Authentication
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/me` - Get current user info

### Orders
- `GET /api/orders` - List orders with filtering and pagination
- `GET /api/orders/{id}` - Get specific order details
- `GET /api/orders/summary` - Get order summary statistics

### Charts
- `GET /api/charts/daily-orders` - Daily order data for charts
- `GET /api/charts/network-distribution` - Network distribution data

### System
- `GET /health` - Health check endpoint
- `GET /api/sync/status` - Synchronization status

## Troubleshooting

### Common Issues

1. **"Import Error" messages**:
   - Ensure all dependencies are installed: `pip install -r requirements.txt`
   - Try using `run_app.py` instead of `app.py`

2. **API connection failures**:
   - Verify API keys are correctly set in environment variables
   - Check API endpoint URLs are accessible
   - Review API documentation for any changes in authentication

3. **Database errors**:
   - Ensure the application has write permissions in the directory
   - For SQLite, the database file will be created automatically

4. **Permission errors**:
   - Make sure the application directory is writable
   - Check file permissions on static files

### Development Mode
Run with debug mode for development:
```bash
FLASK_ENV=development python run_app.py
```

### Production Deployment
For production deployment:
1. Set `FLASK_ENV=production`
2. Use a secure secret key
3. Configure a production database (PostgreSQL/MySQL)
4. Use a proper web server (nginx + gunicorn)
5. Set up SSL/HTTPS
6. Configure proper logging

## Sample Data

The application includes sample data for testing:
- 3 sample orders from different networks and API sources
- Various order statuses for demonstration
- Default admin user for immediate access

## Support

For issues related to:
- **API Integration**: Check the API documentation from Moolre and Arkesel
- **Technical Issues**: Review the logs and error messages
- **Feature Requests**: Modify the code to add custom functionality

## Security Notes

- Change default passwords immediately
- Use strong secret keys in production
- Keep API keys secure and don't commit them to version control
- Regularly update dependencies for security patches
- Use HTTPS in production environments

## License

This project is designed for business use in Ghana's telecom data reselling industry. Customize and deploy according to your specific requirements.
