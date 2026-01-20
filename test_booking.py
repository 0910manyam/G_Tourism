#!/usr/bin/env python3
"""
Booking Creation Diagnostic Tool
Run this to test if booking creation is working properly
"""

from app import app, db
from models import Booking, User, Destination
from datetime import datetime, timedelta
import json

def test_booking_creation():
    """Test booking creation with all validations"""
    
    print("=" * 60)
    print("BOOKING CREATION DIAGNOSTIC TEST")
    print("=" * 60)
    
    with app.app_context():
        # Step 1: Check users
        print("\n1. Checking Users...")
        user = User.query.first()
        if not user:
            print("   ❌ No users found in database")
            print("   Create a user by registering on the website")
            return False
        print(f"   ✓ Found user: {user.username} (ID: {user.id})")
        print(f"   Points: {user.points}")
        
        # Step 2: Check destinations
        print("\n2. Checking Destinations...")
        destination = Destination.query.first()
        if not destination:
            print("   ❌ No destinations found in database")
            return False
        print(f"   ✓ Found destination: {destination.name} (ID: {destination.id})")
        
        # Step 3: Test booking creation
        print("\n3. Testing Booking Creation...")
        try:
            test_transport = {
                'id': 'flt-TEST-001',
                'airline': 'Test Airways',
                'flightNumber': 'TA-101',
                'departure': {'time': '10:00', 'location': 'Mumbai'},
                'arrival': {'time': '12:00', 'location': destination.name},
                'duration': '2h 0m',
                'price': 5000,
                'stops': 0,
                'amenities': ['Meal', 'Cabin Baggage']
            }
            
            tomorrow = datetime.now() + timedelta(days=1)
            
            booking = Booking(
                user_id=user.id,
                destination_id=destination.id,
                transport_type='flight',
                travel_date=tomorrow,
                transport_details=json.dumps(test_transport),
                num_people=2,
                base_amount=2000.0,
                transport_amount=10000.0,
                discount_applied=0.0,
                points_used=0,
                status='pending_payment',
                payment_status='pending'
            )
            
            db.session.add(booking)
            db.session.commit()
            
            print("   ✓ Booking created successfully!")
            print(f"   Booking ID: {booking.id}")
            print(f"   Booking Reference: {booking.booking_reference}")
            print(f"   User: {user.username}")
            print(f"   Destination: {destination.name}")
            print(f"   Travel Date: {booking.travel_date.strftime('%Y-%m-%d')}")
            print(f"   Number of People: {booking.num_people}")
            print(f"   Base Amount: ₹{booking.base_amount}")
            print(f"   Transport Amount: ₹{booking.transport_amount}")
            print(f"   Status: {booking.status}")
            print(f"   Payment Status: {booking.payment_status}")
            
            # Step 4: Verify transport details
            print("\n4. Verifying Transport Details...")
            transport_info = json.loads(booking.transport_details)
            print(f"   ✓ Transport Type: {booking.transport_type}")
            print(f"   ✓ Airline: {transport_info.get('airline')}")
            print(f"   ✓ Flight Number: {transport_info.get('flightNumber')}")
            print(f"   ✓ Price: ₹{transport_info.get('price')}")
            
            # Step 5: Calculate amounts
            print("\n5. Amount Calculations...")
            tax = (booking.base_amount + booking.transport_amount) * 0.18
            total = (booking.base_amount + booking.transport_amount + tax) - booking.discount_applied
            print(f"   Base Amount: ₹{booking.base_amount:.2f}")
            print(f"   Transport Amount: ₹{booking.transport_amount:.2f}")
            print(f"   Tax (18%): ₹{tax:.2f}")
            print(f"   Discount: ₹{booking.discount_applied:.2f}")
            print(f"   Total: ₹{total:.2f}")
            
            # Clean up
            print("\n6. Cleaning Up...")
            db.session.delete(booking)
            db.session.commit()
            print("   ✓ Test booking removed")
            
            print("\n" + "=" * 60)
            print("✅ ALL TESTS PASSED - Booking creation is working!")
            print("=" * 60)
            print("\nYou can now:")
            print("1. Start the app: python3 app.py")
            print("2. Login to the website")
            print("3. Book a destination")
            print("4. Complete payment")
            
            return True
            
        except Exception as e:
            print(f"   ❌ Error creating booking: {e}")
            import traceback
            traceback.print_exc()
            db.session.rollback()
            return False

if __name__ == '__main__':
    success = test_booking_creation()
    exit(0 if success else 1)
