#!/bin/bash
# Environment Setup Script for Email & OTP Authentication
# This script helps you configure email sending for OTP functionality

# ============================================================================
# OPTION 1: GMAIL SETUP (RECOMMENDED)
# ============================================================================

# Step 1: Go to https://myaccount.google.com/apppasswords
# Step 2: Select "Mail" and "macOS/Windows/Linux" or your device type
# Step 3: Google will generate a 16-character password
# Step 4: Copy and paste that password below

echo "=== GMAIL SETUP ==="
echo "1. Go to: https://myaccount.google.com/apppasswords"
echo "2. Select Mail and your device type"
echo "3. Copy the 16-character password generated"
echo ""

# Set these environment variables
export MAIL_SERVER="smtp.gmail.com"
export MAIL_PORT="587"
export MAIL_USERNAME="your_email@gmail.com"        # Change this
export MAIL_PASSWORD="xxxx xxxx xxxx xxxx"          # Paste 16-char password here
export MAIL_USE_TLS="True"

echo "Gmail configuration set!"
echo "MAIL_USERNAME: $MAIL_USERNAME"
echo "MAIL_SERVER: $MAIL_SERVER"
echo ""

# ============================================================================
# OPTION 2: OTHER EMAIL PROVIDERS
# ============================================================================

# Uncomment and modify for other providers:

# Microsoft Outlook/Hotmail
# export MAIL_SERVER="smtp-mail.outlook.com"
# export MAIL_PORT="587"
# export MAIL_USERNAME="your_email@outlook.com"
# export MAIL_PASSWORD="your_password"
# export MAIL_USE_TLS="True"

# Yahoo Mail
# export MAIL_SERVER="smtp.mail.yahoo.com"
# export MAIL_PORT="587"
# export MAIL_USERNAME="your_email@yahoo.com"
# export MAIL_PASSWORD="your_password"
# export MAIL_USE_TLS="True"

# Custom SMTP Server
# export MAIL_SERVER="mail.yourcompany.com"
# export MAIL_PORT="587"
# export MAIL_USERNAME="your_email"
# export MAIL_PASSWORD="your_password"
# export MAIL_USE_TLS="True"

# ============================================================================
# VERIFY SETUP
# ============================================================================

echo "Verifying email configuration..."
python3 << 'EOF'
import os
config = {
    'MAIL_SERVER': os.getenv('MAIL_SERVER'),
    'MAIL_PORT': os.getenv('MAIL_PORT'),
    'MAIL_USERNAME': os.getenv('MAIL_USERNAME'),
    'MAIL_PASSWORD': '***' if os.getenv('MAIL_PASSWORD') else 'NOT SET',
    'MAIL_USE_TLS': os.getenv('MAIL_USE_TLS'),
}

print("\n✅ Current Email Configuration:")
for key, value in config.items():
    print(f"  {key}: {value}")

# Check if all required fields are set
required_fields = ['MAIL_SERVER', 'MAIL_PORT', 'MAIL_USERNAME', 'MAIL_PASSWORD', 'MAIL_USE_TLS']
missing = [f for f in required_fields if not os.getenv(f)]

if missing:
    print(f"\n⚠️  Missing configuration: {', '.join(missing)}")
    print("    Email sending will use TEST MODE (console output)")
else:
    print("\n✅ All email configuration is set!")
    print("    OTP emails will be sent via SMTP")
EOF

echo ""
echo "=== SETUP COMPLETE ==="
echo ""
echo "Now you can run your Flask app:"
echo "  python app.py"
echo "  or"
echo "  flask run"
echo ""
echo "The OTP feature is ready to use!"
