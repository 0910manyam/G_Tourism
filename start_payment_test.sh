#!/bin/bash

# Gamified Tourism - Payment Gateway Quick Start
# This script helps you test the complete payment flow

echo "=================================================="
echo "  Gamified Tourism - Payment Gateway Test"
echo "=================================================="
echo ""

# Check if app is running
echo "Step 1: Starting Flask Application..."
echo "----------------------------------------"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 not found. Please install Python 3.x"
    exit 1
fi

echo "✓ Python3 found"

# Check if required packages are installed
echo ""
echo "Step 2: Checking Dependencies..."
echo "----------------------------------------"

python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Flask not installed"
    echo "Run: pip3 install -r requirements.txt"
    exit 1
fi
echo "✓ Flask installed"

python3 -c "import razorpay" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Razorpay SDK not installed"
    echo "Run: pip3 install razorpay"
    exit 1
fi
echo "✓ Razorpay SDK installed"

# Check .env file
echo ""
echo "Step 3: Checking Configuration..."
echo "----------------------------------------"

if [ ! -f .env ]; then
    echo "❌ .env file not found"
    echo "Create .env file with your Razorpay keys"
    exit 1
fi
echo "✓ .env file found"

# Test Razorpay connection
echo ""
echo "Step 4: Testing Razorpay Connection..."
echo "----------------------------------------"

python3 test_payment.py
if [ $? -ne 0 ]; then
    echo ""
    echo "❌ Razorpay connection test failed"
    echo "Please check your API keys in .env file"
    exit 1
fi

echo ""
echo "=================================================="
echo "  ✅ All checks passed!"
echo "=================================================="
echo ""
echo "Next Steps:"
echo "1. Start the application:"
echo "   python3 app.py"
echo ""
echo "2. Open your browser and navigate to:"
echo "   http://localhost:5003"
echo ""
echo "3. Test the payment flow:"
echo "   - Login/Register as a user"
echo "   - Browse destinations"
echo "   - Click 'Book Now' on any destination"
echo "   - Select transport and date"
echo "   - Proceed to payment"
echo ""
echo "4. Use these test card details:"
echo "   Card: 4111 1111 1111 1111"
echo "   CVV: 123"
echo "   Expiry: 12/25"
echo "   OTP: 123456 (if prompted)"
echo ""
echo "=================================================="
echo ""

# Ask if user wants to start the app
read -p "Do you want to start the Flask application now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Starting Flask application..."
    echo "Press Ctrl+C to stop the server"
    echo ""
    python3 app.py
fi
