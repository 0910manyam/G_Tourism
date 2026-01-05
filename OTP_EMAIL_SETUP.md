# Email Validation and OTP Authentication Setup

## Overview
This document explains the new email validation and OTP (One-Time Password) authentication system implemented for the GlobeTrotter application.

## Features Implemented

### 1. **Email Format Validation**
- Only accepts valid email addresses in proper email format (e.g., `user@example.com`)
- Uses `email-validator` library for robust validation
- Login form now requires a valid email address
- If invalid email format is entered, an error message is displayed: "Please enter a valid email address"

### 2. **Email Existence Check**
- Before login, the system checks if the email exists in the database
- If email doesn't exist, user sees: "This email does not exist. Please register first or check your email address."
- If email is not yet verified during registration, login is blocked with: "Please verify your email before logging in."

### 3. **OTP (One-Time Password) Authentication**
- After successful email and password verification, an OTP is generated and sent to the user's email
- 6-digit OTP code sent via email
- OTP expires after 10 minutes
- User must enter the OTP to complete the login process
- OTP can be resent if not received (with a 30-second cooldown)

## Setup Instructions

### Step 1: Install Required Packages
The required packages have already been added to `requirements.txt`:
- `Flask-Mail==0.9.1`
- `email-validator==2.0.0`
- `PyJWT==2.8.1`

Install them using:
```bash
pip install -r requirements.txt
```

### Step 2: Configure Email Settings (Optional)
To enable actual email sending, set these environment variables:

#### For Gmail:
```bash
export MAIL_SERVER="smtp.gmail.com"
export MAIL_PORT="587"
export MAIL_USERNAME="your_email@gmail.com"
export MAIL_PASSWORD="your_app_password"
export MAIL_USE_TLS="True"
```

**Note for Gmail Users:**
- Enable "Less secure app access" OR
- Use an "App Password" if you have 2-factor authentication enabled

#### For Other Email Providers:
```bash
export MAIL_SERVER="your_smtp_server.com"
export MAIL_PORT="587"  # or 465 for SSL
export MAIL_USERNAME="your_email"
export MAIL_PASSWORD="your_password"
export MAIL_USE_TLS="True"
```

### Step 3: Update Database
The new OTP fields have been added to the User model:
- `otp_code` - Stores the 6-digit OTP
- `otp_expiry` - Timestamp when OTP expires
- `otp_verified` - Boolean flag for verification status

Database tables are automatically created/updated when the app starts.

## Database Changes

### User Model Updates
```python
# New fields added to User model
otp_code = db.Column(db.String(6), nullable=True)
otp_expiry = db.Column(db.DateTime, nullable=True)
otp_verified = db.Column(db.Boolean, default=False)
```

## Login Flow

### New Login Process:
1. User enters email and password on login page
2. System validates email format
3. System checks if email exists in database
4. System verifies password
5. **NEW:** System generates 6-digit OTP and sends to user's email
6. User is redirected to OTP verification page
7. User enters OTP within 10 minutes
8. Upon successful OTP verification, user is logged in

### Previous Login Process:
- Email/Username → Password → Login ✗

### New Login Process:
- Email → Password → OTP Email → OTP Entry → Login ✓

## User Interface Changes

### 1. Login Page (`login.html`)
- Changed "Username or Email" field to just "Email"
- Added email format validation messages
- Shows error if email doesn't exist
- Form now uses Flask-WTF for better validation display

### 2. New OTP Verification Page (`otp_verify.html`)
- Clean, modern interface for OTP entry
- 6-digit numeric input with auto-formatting
- "Resend OTP" button with 30-second cooldown timer
- Timer display showing OTP expiration
- Option to "Remember me" before verification
- Link to return to login if needed

## API Routes

### New/Modified Routes:

#### 1. `POST /auth/login`
- **Before:** Directly logged in user
- **Now:** Validates email, password, generates OTP, redirects to OTP verification

#### 2. `GET/POST /auth/verify-otp` (NEW)
- Displays OTP entry form
- Verifies OTP code
- Logs in user if OTP is correct
- Shows error if OTP is invalid or expired

#### 3. `POST /auth/resend-otp` (NEW)
- Resends OTP to user's email
- Returns JSON response with status

## Functions Added

### In `auth_utils.py`:

```python
def generate_otp():
    """Generate a 6-digit OTP"""
    
def send_otp_email(email, otp):
    """Send OTP to user email using SMTP"""
```

## Testing

### Test Case 1: Invalid Email Format
1. Go to login page
2. Enter "invalidemail" (no @)
3. Expected: Error message "Please enter a valid email address"

### Test Case 2: Non-Existing Email
1. Go to login page
2. Enter "nonexistent@example.com"
3. Expected: Error message "This email does not exist..."

### Test Case 3: Correct Login with OTP
1. Register account and verify email
2. Go to login page
3. Enter correct email and password
4. Expected: Redirected to OTP verification page
5. Enter OTP from email
6. Expected: Successfully logged in

### Test Case 4: Invalid OTP
1. Complete steps 1-4 from Test Case 3
2. Enter wrong OTP
3. Expected: Error message "Invalid OTP. Please try again."

### Test Case 5: Expired OTP
1. Complete steps 1-4 from Test Case 3
2. Wait 10+ minutes
3. Enter the old OTP
4. Expected: Error message "OTP has expired..."

### Test Case 6: Resend OTP
1. Complete steps 1-4 from Test Case 3
2. Click "Resend OTP"
3. Expected: New OTP sent to email, 30-second cooldown

## Development Mode

If email configuration is not set up, the system will:
- Print OTP to console: `[TEST MODE] OTP for user@example.com: 123456`
- Allow testing without actual email sending

## Email Template

Users receive a formatted HTML email with:
- Application branding
- Clear OTP display
- Expiration warning
- Security notice

## Security Considerations

1. **OTP Expiry:** 10 minutes to prevent unauthorized access
2. **One-time Use:** OTP is cleared after successful verification
3. **Email Validation:** Prevents typos and invalid email addresses
4. **Password Required:** OTP sent only after correct password entry
5. **Session Management:** OTP verification tied to session user_id

## Troubleshooting

### Issue: Emails Not Sending
**Solution:** 
- Check MAIL_USERNAME and MAIL_PASSWORD environment variables
- For Gmail, use App Password instead of regular password
- Check MAIL_SERVER and MAIL_PORT settings

### Issue: "Session expired" Error
**Solution:**
- Don't wait too long between login and OTP entry
- Clear browser cookies and try again

### Issue: OTP Not Received
**Solution:**
- Check spam/junk folder
- Click "Resend OTP" button
- Check email address is correct
- Verify email configuration if running locally

## Database Migration (If using Alembic)

If you're using Flask-Migrate/Alembic, create a migration:
```bash
flask db migrate -m "Add OTP fields to User model"
flask db upgrade
```

## Configuration Variables

| Variable | Default | Description |
|----------|---------|-------------|
| MAIL_SERVER | smtp.gmail.com | SMTP server address |
| MAIL_PORT | 587 | SMTP port |
| MAIL_USERNAME | None | Email account username |
| MAIL_PASSWORD | None | Email account password |
| MAIL_USE_TLS | True | Use TLS encryption |

## Future Enhancements

1. **SMS OTP Option:** Add SMS-based OTP for faster delivery
2. **Biometric Login:** Face/Fingerprint recognition after OTP
3. **Remember Device:** Skip OTP on trusted devices
4. **Login Attempts:** Limit failed attempts to prevent brute force
5. **Email Verification Link:** Resend verification email functionality

## Support

For issues or questions about the OTP authentication system, check:
- `auth.py` - Main authentication routes
- `auth_utils.py` - OTP generation and sending logic
- `forms.py` - Form validation rules
- `otp_verify.html` - OTP entry UI
- `login.html` - Updated login UI
