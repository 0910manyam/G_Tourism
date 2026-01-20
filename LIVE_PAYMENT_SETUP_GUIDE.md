# 🚀 Live Payment Setup Guide - Razorpay Integration

## Overview
This guide will help you convert your Razorpay test mode payment to **live production mode** with both **Card** and **UPI** payment options.

---

## 📋 Prerequisites Checklist

Before going live, ensure you have:

- [ ] Active Razorpay account with KYC completed
- [ ] Business/merchant account verified
- [ ] Bank account linked to Razorpay
- [ ] Live API keys generated from Razorpay Dashboard

---

## Step 1: Complete Razorpay KYC & Activation

### 1.1 Login to Razorpay Dashboard
1. Go to https://dashboard.razorpay.com/
2. Login with your account credentials

### 1.2 Complete KYC (Know Your Customer)
1. Navigate to **Settings** → **Account & Settings**
2. Click on **Business Details** or **KYC Details**
3. Complete the following:
   - **Business Information** (Name, Type, Address)
   - **PAN Card** (For business/individual)
   - **GST Number** (if applicable)
   - **Bank Account Details** (Account Number, IFSC, Branch)
   - **Identity Proof** (Aadhaar/Passport/Driving License)
   - **Address Proof**

### 1.3 Submit for Verification
- Submit all documents
- Wait for Razorpay team to verify (usually 24-48 hours)
- You'll receive an email when activation is complete

---

## Step 2: Generate Live API Keys

### 2.1 Navigate to API Keys Section
1. In Razorpay Dashboard, go to **Settings** → **API Keys**
2. You'll see two modes:
   - **Test Mode** (currently active - starts with `rzp_test_`)
   - **Live Mode** (starts with `rzp_live_`)

### 2.2 Generate Live Keys
1. Switch to **Live Mode** toggle
2. Click **Generate Live API Keys** button
3. You'll get:
   - **Key ID**: `rzp_live_XXXXXXXXXXXX` (public key)
   - **Key Secret**: `YYYYYYYYYYYYYYYY` (private key - shown only once!)

⚠️ **IMPORTANT**: 
- **Copy and save the Key Secret immediately** - it won't be shown again!
- Keep these keys secure and never commit them to public repositories

---

## Step 3: Enable Payment Methods

### 3.1 Enable Cards
1. Go to **Settings** → **Payment Methods**
2. Enable the following:
   - ✅ **Debit Cards** (Visa, Mastercard, RuPay)
   - ✅ **Credit Cards** (Visa, Mastercard, American Express)
   - ✅ **International Cards** (if you want to accept international payments)

### 3.2 Enable UPI
1. In the same **Payment Methods** section
2. Enable:
   - ✅ **UPI** (Unified Payments Interface)
   - This includes: Google Pay, PhonePe, Paytm, BHIM, etc.

### 3.3 Optional Payment Methods (Recommended)
- ✅ **Net Banking** (50+ banks)
- ✅ **Wallets** (Paytm, Mobikwik, Freecharge, etc.)
- ✅ **EMI** (Easy Monthly Installments - for high-value bookings)
- ✅ **Cardless EMI** (LazyPay, ZestMoney)

### 3.4 Set Payment Preferences
1. Go to **Settings** → **Checkout**
2. Configure:
   - Default payment methods order
   - Auto-retry failed payments
   - Save customer cards for future (tokenization)

---

## Step 4: Update Your Application

### 4.1 Update Environment Variables

Open your `.env` file and replace test keys with live keys:

```bash
# OLD (Test Mode)
RAZORPAY_KEY_ID=rzp_test_XXXXXXXXXXXX
RAZORPAY_KEY_SECRET=test_YYYYYYYYYYYY

# NEW (Live Mode)
RAZORPAY_KEY_ID=rzp_live_XXXXXXXXXXXX
RAZORPAY_KEY_SECRET=live_YYYYYYYYYYYY
```

### 4.2 Restart Your Application

```bash
# Stop the current Flask app (Ctrl+C if running)

# Restart with new keys
python3 app.py
```

---

## Step 5: UPI Payment - Already Enabled! ✅

**Good News**: Your current Razorpay integration already supports UPI payment!

When customers click "Pay Now", Razorpay automatically shows:
- 💳 **Cards** (Debit/Credit)
- 📱 **UPI** (Google Pay, PhonePe, Paytm, etc.)
- 🏦 **Net Banking** (if enabled)
- 💰 **Wallets** (if enabled)

### How UPI Payment Works:

1. Customer selects **UPI** option in Razorpay checkout
2. They can choose:
   - **Enter UPI ID** (e.g., `user@paytm`, `user@oksbi`)
   - **Scan QR Code** (using any UPI app)
   - **Select UPI App** (Google Pay, PhonePe, BHIM, etc.)
3. Complete payment in their UPI app
4. Instant confirmation (within seconds)

**No code changes needed!** Razorpay SDK handles everything automatically.

---

## Step 6: Test Live Payments (Small Amount First)

### 6.1 Test with Small Amount
1. Start your application
2. Create a booking
3. Make a payment of ₹10 or ₹50 using:
   - Your real debit/credit card
   - Your UPI ID
4. Verify payment success
5. Check Razorpay Dashboard → Payments to see the transaction

### 6.2 Verify Settlement
1. Go to **Razorpay Dashboard** → **Settlements**
2. Check settlement schedule (usually T+3 days)
3. Verify bank account where money will be deposited

---

## Step 7: Additional Razorpay Features (Optional)

### 7.1 Enable Instant Settlements (Recommended)
- Go to **Settings** → **Instant Settlements**
- Get your money within minutes instead of 3 days
- Small fee per instant settlement

### 7.2 Setup Webhooks for Real-time Notifications
1. Go to **Settings** → **Webhooks**
2. Add webhook URL: `https://yourdomain.com/razorpay/webhook`
3. Select events:
   - `payment.captured`
   - `payment.failed`
   - `order.paid`
   - `refund.created`

### 7.3 Setup Email Notifications
- **Settings** → **Notifications**
- Enable email alerts for:
  - Successful payments
  - Failed payments
  - Refunds

### 7.4 Refund Management
- Go to **Payments** → Select a payment
- Click **Refund** button
- Choose: Full refund or Partial refund
- Refund is processed within 5-7 business days

---

## Step 8: Security Best Practices

### 8.1 Secure Your API Keys
```bash
# NEVER commit .env file to Git
echo ".env" >> .gitignore

# Set proper file permissions
chmod 600 .env
```

### 8.2 Use Environment Variables
Your current code already does this correctly:
```python
key_id = os.getenv('RAZORPAY_KEY_ID')
key_secret = os.getenv('RAZORPAY_KEY_SECRET')
```

### 8.3 Enable IP Whitelisting (Production)
1. Go to **Settings** → **API Keys** → **Security**
2. Add your server's IP address to whitelist
3. Only requests from whitelisted IPs will be accepted

### 8.4 Monitor Failed Payments
- Regularly check **Dashboard** → **Payments** → **Failed**
- Analyze failure reasons
- Contact customers for retry if needed

---

## Step 9: Compliance & Legal Requirements

### 9.1 Add Payment Terms
Update your website footer/terms with:
- Refund Policy (7-day/14-day/30-day)
- Cancellation Policy
- Privacy Policy for payment data
- Link to Razorpay's terms: https://razorpay.com/terms/

### 9.2 Display Trust Badges
Add to your payment page:
- "Secured by Razorpay" badge
- SSL certificate badge
- Payment method logos (Visa, Mastercard, UPI, etc.)

### 9.3 GST Compliance
If your turnover > ₹20 lakhs:
- Register for GST
- Add GST number to Razorpay account
- Issue GST invoices to customers

---

## Step 10: Go Live Checklist

Before accepting real payments, verify:

- [ ] KYC completed and approved
- [ ] Live API keys generated and added to `.env`
- [ ] Payment methods enabled (Cards, UPI, Net Banking)
- [ ] Test payment successful with small amount
- [ ] Bank account verified for settlements
- [ ] Refund policy documented
- [ ] SSL certificate installed (HTTPS)
- [ ] Webhook setup (optional but recommended)
- [ ] Email notifications configured
- [ ] Privacy policy updated
- [ ] Terms & conditions updated

---

## 🎯 Quick Start Commands

```bash
# 1. Update .env file with live keys
nano .env
# Replace test keys with live keys

# 2. Restart Flask application
python3 app.py

# 3. Test with small payment
# Visit: http://127.0.0.1:5003
# Make a ₹10 booking and complete payment
```

---

## 📊 Razorpay Pricing (As of 2026)

### Standard Pricing
- **Domestic Cards**: 2% per transaction
- **UPI**: 0% (free up to certain limit, then nominal fee)
- **Net Banking**: 2% per transaction
- **Wallets**: 2% per transaction
- **International Cards**: 3% + GST

### Settlement Time
- **Standard**: T+3 working days (free)
- **Instant Settlement**: Within minutes (₹10 per settlement)

### No Setup Fees
- No monthly fees
- No annual maintenance charges
- Pay only for successful transactions

---

## 🆘 Troubleshooting

### Issue: "Payment Failed - Authentication Failed"
- **Cause**: Incorrect API keys or expired test keys
- **Solution**: Double-check live API keys in `.env` file

### Issue: "Payment Method Not Available"
- **Cause**: Payment method not enabled in dashboard
- **Solution**: Go to Settings → Payment Methods and enable

### Issue: "Webhook Not Receiving Events"
- **Cause**: Incorrect webhook URL or firewall blocking
- **Solution**: Use public HTTPS URL with valid SSL certificate

### Issue: "Settlement Not Received"
- **Cause**: Bank details incorrect or T+3 days not passed
- **Solution**: Check bank account in Settings → Bank Accounts

---

## 📞 Support Contacts

### Razorpay Support
- **Email**: support@razorpay.com
- **Phone**: +91-80-6891-6091
- **Help Center**: https://razorpay.com/support/
- **Live Chat**: Available in dashboard (bottom-right corner)

### Emergency Support (24/7)
- Available for critical payment issues
- Access via dashboard → Support

---

## 🎓 Additional Resources

1. **Razorpay Documentation**: https://razorpay.com/docs/
2. **API Reference**: https://razorpay.com/docs/api/
3. **Integration Guide**: https://razorpay.com/docs/payment-gateway/web-integration/
4. **UPI Documentation**: https://razorpay.com/docs/payments/upi/
5. **Testing Guide**: https://razorpay.com/docs/payments/payments/test-card-details/

---

## ✅ You're All Set!

Once you complete Steps 1-4:
1. Your application will accept **real payments**
2. Customers can pay using **Cards**, **UPI**, **Net Banking**, etc.
3. Money will be settled to your bank account in T+3 days
4. No code changes needed - UPI is already integrated!

**Need help?** Contact Razorpay support or refer to their comprehensive documentation.

---

**Last Updated**: January 8, 2026
**Author**: Gamified Tourism Platform Team
**Razorpay SDK Version**: v2.0.0 (Python)
