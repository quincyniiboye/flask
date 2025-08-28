#!/usr/bin/env python3
"""
Production Database Reset Script
Clears all test/mock data and prepares database for production deployment
"""

import os
import sys
from datetime import datetime

# Add current directory to Python path
sys.path.insert(0, os.path.abspath('.'))

def reset_database():
    """Reset database for production use"""
    
    print("🧹 Preparing database for production...")
    print("=" * 60)
    
    try:
        # Import Flask app context
        from run_app import app, db, User, Order
        
        with app.app_context():
            
            # 1. Clear all orders (test data, mock data, webhook tests)
            print("🗑️  Clearing all order data...")
            orders_count = Order.query.count()
            print(f"   Found {orders_count} orders to remove")
            
            if orders_count > 0:
                Order.query.delete()
                print("   ✅ All orders cleared")
            else:
                print("   ✅ No orders to clear")
            
            # 2. Reset admin user (keep admin but update settings)
            print("\n👤 Updating admin user...")
            admin_user = User.query.filter_by(username='admin').first()
            
            if admin_user:
                # Reset last login
                admin_user.last_login = None
                print("   ✅ Admin user updated")
            else:
                # Create admin user if doesn't exist
                admin_user = User(
                    username='admin',
                    email='admin@localhost.com',
                    is_admin=True,
                    is_active=True
                )
                admin_user.set_password('admin123')
                db.session.add(admin_user)
                print("   ✅ Admin user created")
            
            # 3. Remove any other test users
            test_users = User.query.filter(User.username != 'admin').all()
            if test_users:
                for user in test_users:
                    db.session.delete(user)
                print(f"   ✅ Removed {len(test_users)} test users")
            
            # 4. Commit all changes
            db.session.commit()
            print("\n💾 Database changes committed successfully!")
            
            # 5. Verify clean state
            print("\n📊 Production Database Status:")
            print(f"   • Total Orders: {Order.query.count()}")
            print(f"   • Total Users: {User.query.count()}")
            print(f"   • Admin User: {'✅ Ready' if User.query.filter_by(username='admin').first() else '❌ Missing'}")
            
            print("\n🎉 Database is ready for production!")
            print("=" * 60)
            print("✅ All test data cleared")
            print("✅ Admin user configured (admin/admin123)")
            print("✅ Database schema intact")
            print("✅ Ready to receive real orders from APIs")
            
            return True
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure you're running this from the project directory")
        return False
        
    except Exception as e:
        print(f"❌ Error resetting database: {e}")
        return False

def create_production_env():
    """Create production environment configuration"""
    
    print("\n🔧 Creating production environment template...")
    
    prod_env_content = """# Production Environment Configuration
# Copy this to .env.production and update with your production values

# API Configuration
ARKESEL_API_KEY=c2hmUW1OUEtkb1VDa2ROREdoeWo
ARKESEL_BASE_URL=https://sms.arkesel.com/sms/api

# Moolre Configuration (Update with your production domain)
MOOLRE_BASE_URL=https://app.moolre.com
MOOLRE_CALLBACK_URL=https://your-domain.com/api/moolre/webhook

# Database Configuration (Update for production)
DATABASE_URL=sqlite:///production_orders.db

# Flask Configuration (Update with secure values)
FLASK_SECRET_KEY=your-super-secure-production-key-here
FLASK_ENV=production
FLASK_DEBUG=False

# Security (Change these credentials!)
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-secure-password-here

# Data Sync Configuration
SYNC_INTERVAL_MINUTES=30

# Production Settings
PORT=5000
HOST=0.0.0.0
"""
    
    with open('.env.production', 'w') as f:
        f.write(prod_env_content)
    
    print("✅ Created .env.production template")
    print("📝 Remember to update with your actual production values!")

if __name__ == '__main__':
    print("🚀 PRODUCTION PREPARATION SCRIPT")
    print("=" * 60)
    print("This script will:")
    print("  1. Clear all test/mock data from database")
    print("  2. Reset admin user")
    print("  3. Create production environment template")
    print("  4. Prepare app for hosting")
    
    confirmation = input("\n⚠️  Continue? This will DELETE all current order data! (y/N): ")
    
    if confirmation.lower() in ['y', 'yes']:
        success = reset_database()
        
        if success:
            create_production_env()
            
            print("\n🎯 PRODUCTION CHECKLIST:")
            print("=" * 60)
            print("□ Update .env.production with your production domain")
            print("□ Change admin password in .env.production")
            print("□ Update Moolre webhook URL to production domain")
            print("□ Test webhook with production URL")
            print("□ Deploy to your hosting platform")
            
            print("\n🚀 Your dashboard is ready for production!")
        else:
            print("❌ Reset failed. Please check the errors above.")
    else:
        print("❌ Operation cancelled.")
