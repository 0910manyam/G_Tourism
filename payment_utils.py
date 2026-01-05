import os
import razorpay
from datetime import datetime, timedelta
from flask import current_app
from models import db, Booking, User

def init_razorpay():
    """Initialize Razorpay client with API keys from environment variables"""
    key_id = os.environ.get('RAZORPAY_KEY_ID')
    key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
    
    if not key_id or not key_secret:
        raise ValueError("Razorpay API keys not found in environment variables")
        
    return razorpay.Client(auth=(key_id, key_secret))

def create_razorpay_order(amount, currency='INR', receipt_id=None):
    """Create a new Razorpay order"""
    try:
        client = init_razorpay()
        order_data = {
            'amount': int(amount * 100),  # Convert to paise
            'currency': currency,
            'payment_capture': 1  # Auto-capture payment
        }
        
        if receipt_id:
            order_data['receipt'] = str(receipt_id)
            
        order = client.order.create(data=order_data)
        return order
    except Exception as e:
        current_app.logger.error(f"Error creating Razorpay order: {str(e)}")
        return None

def verify_payment_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    """Verify the payment signature from Razorpay"""
    try:
        client = init_razorpay()
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        }
        return client.utility.verify_payment_signature(params_dict)
    except Exception as e:
        current_app.logger.error(f"Error verifying payment signature: {str(e)}")
        return False

def create_booking(user_id, destination_id, booking_type, travel_date, amount, points_used=0):
    """Create a new booking record in the database"""
    try:
        # Calculate discount from points (1000 points = ₹100)
        discount = (points_used // 1000) * 100
        final_amount = max(0, amount - discount)
        
        booking = Booking(
            user_id=user_id,
            destination_id=destination_id,
            booking_type=booking_type,
            travel_date=travel_date,
            points_used=points_used,
            discount_applied=discount,
            status='pending_payment',
            amount=final_amount
        )
        
        db.session.add(booking)
        db.session.commit()
        
        return booking
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error creating booking: {str(e)}")
        return None

def update_booking_payment(booking_id, payment_id, status='completed'):
    """Update booking status after successful payment"""
    try:
        booking = Booking.query.get(booking_id)
        if not booking:
            return False
            
        booking.status = status
        booking.payment_id = payment_id
        booking.payment_date = datetime.utcnow()
        
        # Add points to user's account (1 point per ₹10 spent)
        if status == 'completed':
            points_earned = int(booking.amount / 10)
            user = User.query.get(booking.user_id)
            user.points += points_earned
            
            # Check for level up (1000 points per level)
            new_level = user.points // 1000 + 1
            if new_level > user.level:
                user.level = new_level
        
        db.session.commit()
        return True
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error updating booking payment: {str(e)}")
        return False
