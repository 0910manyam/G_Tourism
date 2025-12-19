#!/usr/bin/env python3
from app import app, db, User

with app.app_context():
    admin = User.query.filter_by(username='admin').first()
    if admin:
        print(f"Admin user found:")
        print(f"  Username: {admin.username}")
        print(f"  Email: {admin.email}")
        print(f"  Is Admin: {admin.is_admin}")
        print(f"  Points: {admin.points}")
        print(f"  Level: {admin.level}")
        
        if not admin.is_admin:
            print("\n⚠️  Admin user is NOT marked as admin. Fixing...")
            admin.is_admin = True
            db.session.commit()
            print("✓ Admin user updated successfully!")
    else:
        print("❌ Admin user not found in database")
