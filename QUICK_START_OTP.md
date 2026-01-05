# Quick Start: Email Validation & OTP Login

## What's New? ✨

Your GlobeTrotter app now has:
1. ✅ **Email Validation** - Only accepts proper email format
2. ✅ **Email Existence Check** - Rejects non-existing email IDs
3. ✅ **OTP Authentication** - Secure 6-digit OTP sent to email before login

## Quick Setup (5 minutes)

### 1. Install Packages
```bash
pip install -r requirements.txt
```

### 2. Set Email Configuration (Optional for testing)
For **production**, set environment variables:

**macOS/Linux:**
```bash
export MAIL_SERVER="smtp.gmail.com"
export MAIL_PORT="587"
export MAIL_USERNAME="your_email@gmail.com"
export MAIL_PASSWORD="your_app_password"
export MAIL_USE_TLS="True"
```

**Windows (PowerShell):**
```powershell
$env:MAIL_SERVER="smtp.gmail.com"
$env:MAIL_PORT="587"
$env:MAIL_USERNAME="your_email@gmail.com"
$env:MAIL_PASSWORD="your_app_password"
$env:MAIL_USE_TLS="True"
```

### 3. Run Your App
```bash
python app.py
# or
flask run
```

## Testing It Out 🧪

### Test 1: Try Invalid Email
1. Go to **Login** page
2. Enter: `notanemail`
3. See: ❌ "Please enter a valid email address"

### Test 2: Try Non-Existing Email
1. Go to **Login** page
2. Enter: `fake@example.com`
3. See: ❌ "This email does not exist. Please register first..."

### Test 3: Successful Login with OTP
1. **Register** an account with valid email
2. **Verify** your email
3. **Login** with that email and password
4. Get redirected to **OTP Verification** page
5. Check your email for the 6-digit OTP
6. Enter OTP
7. See: ✅ "Login successful!"

### Test 4: Wrong OTP
1. Follow steps 1-5 from Test 3
2. Enter wrong code (e.g., `000000`)
3. See: ❌ "Invalid OTP. Please try again."

### Test 5: Expired OTP
1. Follow steps 1-5 from Test 3
2. Wait 10+ minutes
3. Enter the old OTP
4. See: ❌ "OTP has expired..."

## Development Mode 🔧

**If you don't have email configured:**
- OTP will print to console: `[TEST MODE] OTP for user@example.com: 123456`
- Copy that OTP and use it in the form
- Perfect for local testing!

## Login Flow 📱

**Before:**
```
Email/Username → Password → ✅ Logged In
```

**After (New & Secure):**
```
Email (validated) → Password (verified) → OTP sent to email → Enter OTP → ✅ Logged In
```

## Important Notes 📝

- Emails must be in proper format: `user@domain.com`
- Email must exist in your database (registered accounts)
- OTP expires in **10 minutes**
- Only **6-digit numeric codes** accepted
- Resend OTP has **30-second cooldown**

## Gmail Users 📧

Using Gmail? Follow these steps:

1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Click **Security** (left menu)
3. If you have 2-Step Verification **ON**:
   - Click **App Passwords**
   - Select Mail → macOS/Windows/Linux → Generate
   - Use the 16-character password as `MAIL_PASSWORD`

4. If you have 2-Step Verification **OFF**:
   - Enable "Less secure app access"
   - Use your Gmail password

## Troubleshooting 🔍

| Problem | Solution |
|---------|----------|
| Emails not sending | Check MAIL_USERNAME/PASSWORD, enable Less Secure Apps on Gmail |
| "Session expired" | Session timed out, start login again |
| OTP not received | Check spam folder, click Resend OTP, verify config |
| Invalid email error | Make sure format is `user@domain.com` |

## Files Modified ✏️

- `forms.py` - Added email validation
- `auth.py` - Added OTP routes and logic
- `auth_utils.py` - Added OTP functions
- `models.py` - Added OTP database fields
- `app.py` - Added email configuration
- `templates/login.html` - Updated UI
- `templates/otp_verify.html` - NEW template for OTP entry

## Environment Variables 🔑

```bash
MAIL_SERVER       # SMTP server (default: smtp.gmail.com)
MAIL_PORT         # SMTP port (default: 587)
MAIL_USERNAME     # Email account
MAIL_PASSWORD     # Email password/app password
MAIL_USE_TLS      # Use TLS (default: True)
```

## Need More Help? 📚

See **OTP_EMAIL_SETUP.md** for detailed documentation.

---

**Your app is now more secure!** 🎉
