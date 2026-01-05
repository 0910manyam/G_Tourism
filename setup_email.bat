@echo off
REM Environment Setup Script for Email & OTP Authentication (Windows)
REM This script helps you configure email sending for OTP functionality

echo ============================================================================
echo OPTION 1: GMAIL SETUP (RECOMMENDED)
echo ============================================================================

echo.
echo Step 1: Go to https://myaccount.google.com/apppasswords
echo Step 2: Select "Mail" and "Windows" (or your device type)
echo Step 3: Google will generate a 16-character password
echo Step 4: Copy and paste that password in the command below
echo.

REM Set these environment variables
setx MAIL_SERVER "smtp.gmail.com"
setx MAIL_PORT "587"
setx MAIL_USERNAME "your_email@gmail.com"
setx MAIL_PASSWORD "xxxx xxxx xxxx xxxx"
setx MAIL_USE_TLS "True"

echo Gmail configuration set!
echo MAIL_USERNAME: %MAIL_USERNAME%
echo MAIL_SERVER: %MAIL_SERVER%
echo.

echo ============================================================================
echo OPTION 2: OTHER EMAIL PROVIDERS
echo ============================================================================

echo.
echo For Microsoft Outlook/Hotmail:
echo   setx MAIL_SERVER "smtp-mail.outlook.com"
echo   setx MAIL_PORT "587"
echo   setx MAIL_USERNAME "your_email@outlook.com"
echo   setx MAIL_PASSWORD "your_password"
echo   setx MAIL_USE_TLS "True"
echo.

echo For Yahoo Mail:
echo   setx MAIL_SERVER "smtp.mail.yahoo.com"
echo   setx MAIL_PORT "587"
echo   setx MAIL_USERNAME "your_email@yahoo.com"
echo   setx MAIL_PASSWORD "your_password"
echo   setx MAIL_USE_TLS "True"
echo.

echo ============================================================================
echo VERIFY SETUP
echo ============================================================================

python << PYEOF
import os

print("\n✅ Current Email Configuration:")
config = {
    'MAIL_SERVER': os.getenv('MAIL_SERVER'),
    'MAIL_PORT': os.getenv('MAIL_PORT'),
    'MAIL_USERNAME': os.getenv('MAIL_USERNAME'),
    'MAIL_PASSWORD': '***' if os.getenv('MAIL_PASSWORD') else 'NOT SET',
    'MAIL_USE_TLS': os.getenv('MAIL_USE_TLS'),
}

for key, value in config.items():
    print(f"  {key}: {value}")

required_fields = ['MAIL_SERVER', 'MAIL_PORT', 'MAIL_USERNAME', 'MAIL_PASSWORD', 'MAIL_USE_TLS']
missing = [f for f in required_fields if not os.getenv(f)]

if missing:
    print(f"\n⚠️  Missing configuration: {', '.join(missing)}")
    print("    Email sending will use TEST MODE (console output)")
else:
    print("\n✅ All email configuration is set!")
    print("    OTP emails will be sent via SMTP")
PYEOF

echo.
echo ============================================================================
echo SETUP COMPLETE
echo ============================================================================

echo.
echo Now you can run your Flask app:
echo   python app.py
echo   or
echo   flask run
echo.
echo The OTP feature is ready to use!
echo.

pause
