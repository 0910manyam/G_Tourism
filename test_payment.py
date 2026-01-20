#!/usr/bin/env python3
"""
Test script for Razorpay payment integration
This script verifies that the payment gateway is properly configured
"""

import os
from dotenv import load_dotenv
import razorpay

# Load environment variables
load_dotenv()

def test_razorpay_connection():
    """Test Razorpay API connection and credentials"""
    print("=" * 60)
    print("RAZORPAY PAYMENT GATEWAY INTEGRATION TEST")
    print("=" * 60)
    
    # Check environment variables
    key_id = os.getenv('RAZORPAY_KEY_ID')
    key_secret = os.getenv('RAZORPAY_KEY_SECRET')
    
    print("\n1. Environment Variables Check:")
    print(f"   RAZORPAY_KEY_ID: {'✓ Set' if key_id else '✗ Missing'} ({len(key_id) if key_id else 0} chars)")
    print(f"   RAZORPAY_KEY_SECRET: {'✓ Set' if key_secret else '✗ Missing'} ({len(key_secret) if key_secret else 0} chars)")
    
    if not key_id or not key_secret:
        print("\n❌ ERROR: Razorpay credentials are missing!")
        print("   Please add RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET to your .env file")
        return False
    
    # Initialize Razorpay client
    try:
        print("\n2. Razorpay Client Initialization:")
        client = razorpay.Client(auth=(key_id, key_secret))
        print("   ✓ Client initialized successfully")
    except Exception as e:
        print(f"   ✗ Error initializing client: {e}")
        return False
    
    # Test API connection by creating a test order
    try:
        print("\n3. Test Order Creation:")
        test_amount = 100  # ₹1.00 in paise
        order = client.order.create({
            'amount': test_amount,
            'currency': 'INR',
            'receipt': 'test_receipt_001',
            'payment_capture': 1
        })
        print(f"   ✓ Test order created successfully!")
        print(f"   Order ID: {order['id']}")
        print(f"   Amount: ₹{order['amount'] / 100:.2f}")
        print(f"   Currency: {order['currency']}")
        print(f"   Status: {order['status']}")
        
        # Attempt to fetch the order to verify
        print("\n4. Order Verification:")
        fetched_order = client.order.fetch(order['id'])
        print(f"   ✓ Order fetched successfully!")
        print(f"   Order ID matches: {fetched_order['id'] == order['id']}")
        
    except razorpay.errors.BadRequestError as e:
        print(f"   ✗ Bad Request Error: {e}")
        print("   This might indicate invalid credentials or API key issues")
        return False
    except razorpay.errors.UnauthorizedError as e:
        print(f"   ✗ Unauthorized Error: {e}")
        print("   Your API credentials are invalid. Please check your Razorpay dashboard")
        return False
    except Exception as e:
        print(f"   ✗ Error creating order: {type(e).__name__}: {e}")
        return False
    
    print("\n5. Integration Status:")
    print("   ✓ Razorpay SDK: v2.0.0")
    print("   ✓ API Connection: Working")
    print("   ✓ Order Creation: Working")
    print("   ✓ Order Retrieval: Working")
    
    print("\n" + "=" * 60)
    print("✅ PAYMENT GATEWAY INTEGRATION: SUCCESSFUL")
    print("=" * 60)
    print("\nYour Razorpay integration is ready to accept payments!")
    print("\nNext steps:")
    print("1. Start your Flask application: python app.py")
    print("2. Create a booking through the website")
    print("3. Use Razorpay test cards for testing:")
    print("   Card: 4111 1111 1111 1111")
    print("   CVV: Any 3 digits")
    print("   Expiry: Any future date")
    print("   OTP: 123456 (for 3D Secure)")
    
    return True

if __name__ == '__main__':
    success = test_razorpay_connection()
    exit(0 if success else 1)
