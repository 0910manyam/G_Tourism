# ⚡ Quick Guide: Enable Live Payments (5 Minutes)

## Current Status
✅ Your app is in **TEST MODE** - accepts only test cards  
🎯 Goal: Switch to **LIVE MODE** - accept real payments (Cards, UPI, etc.)

---

## 🚀 Steps to Go Live

### Step 1: Complete Razorpay KYC (One-time, 24-48 hours)
1. Login: https://dashboard.razorpay.com/
2. Go to **Settings** → **Account & Settings**
3. Submit:
   - Business details (name, type)
   - PAN card
   - Bank account (for receiving money)
   - GST (if applicable)
   - Identity proof (Aadhaar/Passport)
4. Wait for approval email (usually 1-2 days)

### Step 2: Generate Live API Keys
1. In Razorpay Dashboard → **Settings** → **API Keys**
2. Toggle to **Live Mode**
3. Click **Generate Live API Keys**
4. Copy both:
   - Key ID: `rzp_live_XXXXXXXXXXXX`
   - Key Secret: `YYYYYYYYYYYYYYYY` (shown only once!)

### Step 3: Update Your `.env` File
```bash
# Replace these lines in your .env file:
RAZORPAY_KEY_ID=rzp_live_XXXXXXXXXXXX
RAZORPAY_KEY_SECRET=YYYYYYYYYYYYYYYY
```

### Step 4: Enable Payment Methods in Dashboard
1. Go to **Settings** → **Payment Methods**
2. Enable:
   - ✅ Cards (Visa, Mastercard, RuPay)
   - ✅ UPI (Google Pay, PhonePe, Paytm)
   - ✅ Net Banking (optional)
   - ✅ Wallets (optional)

### Step 5: Restart Your App
```bash
python3 app.py
```

### Step 6: Test with Small Payment
1. Create a booking
2. Pay ₹10 using your real card/UPI
3. Verify payment in Dashboard → Payments

---

## 💳 Payment Methods - Already Integrated!

**Good News**: Your app already supports ALL these payment methods:

### Automatically Available:
- 💳 **Debit Cards** (Visa, Mastercard, RuPay)
- 💳 **Credit Cards** (Visa, Mastercard, Amex)
- 📱 **UPI** (Google Pay, PhonePe, BHIM, Paytm, etc.)
- 🏦 **Net Banking** (50+ banks)
- 💰 **Wallets** (Paytm, Mobikwik, etc.)

**No Code Changes Needed!** 🎉

When customers click "Pay Now", Razorpay automatically shows all enabled payment methods.

### How UPI Works:
1. Customer selects **UPI** option
2. Chooses method:
   - Enter UPI ID (e.g., `user@paytm`)
   - Scan QR code
   - Select UPI app
3. Complete payment in UPI app
4. Instant confirmation (2-5 seconds)

---

## 💰 Money Settlement

**Where does payment go?**
- Bank account you linked during KYC
- Default: T+3 working days (free)
- Optional: Instant settlement (₹10 fee, within minutes)

**Check settlement:**
- Dashboard → **Settlements**

---

## 💵 Pricing

- **Domestic Cards**: 2% per transaction
- **UPI**: 0% (free for small merchants)
- **Net Banking**: 2%
- **No setup fees**, no monthly fees

---

## 🔒 Security Checklist

```bash
# 1. Never commit .env to Git
echo ".env" >> .gitignore

# 2. Secure file permissions
chmod 600 .env

# 3. Use HTTPS in production
# Install SSL certificate on your domain
```

---

## ⚠️ Important Notes

1. **KYC is mandatory** - Cannot go live without it
2. **Test first** - Make a ₹10 payment to verify everything works
3. **Keep keys secret** - Never share Key Secret with anyone
4. **Refund policy** - Define your refund policy (7/14/30 days)
5. **Customer support** - Be ready to handle payment queries

---

## 📊 Dashboard Overview

After going live, monitor:
- **Payments**: All successful/failed payments
- **Settlements**: Money deposited to your bank
- **Refunds**: Issue refunds if needed
- **Analytics**: Payment success rate, popular methods

---

## 🆘 Common Issues

### "Payment Failed - Authentication Error"
- Check if live keys are correct in `.env`
- Restart Flask app after updating keys

### "This payment method is not available"
- Enable it in Dashboard → Payment Methods
- Wait 5 minutes for changes to reflect

### "Settlement not received"
- Check bank account details in Settings
- Standard settlement is T+3 days
- Check Dashboard → Settlements for status

---

## 📞 Get Help

**Razorpay Support:**
- Email: support@razorpay.com
- Phone: +91-80-6891-6091
- Live Chat: In dashboard (bottom-right)
- Help: https://razorpay.com/support/

---

## ✅ Final Checklist

Before going live:
- [ ] KYC completed & approved
- [ ] Live API keys generated
- [ ] Keys added to `.env` file
- [ ] Payment methods enabled
- [ ] App restarted with new keys
- [ ] Test payment successful
- [ ] Bank account verified
- [ ] Refund policy documented

---

## 🎯 TL;DR - Absolute Minimum

```bash
# 1. Complete KYC on Razorpay Dashboard
# 2. Generate live keys
# 3. Update .env:
RAZORPAY_KEY_ID=rzp_live_XXXXXXXXXXXX
RAZORPAY_KEY_SECRET=YYYYYYYYYYYYYYYY

# 4. Restart app
python3 app.py

# 5. Make test payment of ₹10
# Done! 🎉
```

**UPI is already working** - no extra code needed!

---

**Read the detailed guide**: `LIVE_PAYMENT_SETUP_GUIDE.md`

**Last Updated**: January 8, 2026
