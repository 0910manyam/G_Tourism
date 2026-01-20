#!/bin/bash
echo "Restoring .env file with proper configurations..."
cat > .env << 'ENDEOF'
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-16-character-app-password

RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=your_razorpay_secret

GEMINI_API_KEY=your_gemini_api_key_here

FLASK_ENV=development
SECRET_KEY=your-secret-key-here-change-in-production
DATABASE_URL=sqlite:///gamified_tourism.db
ENDEOF
chmod +x restore_env.sh
echo "Run ./restore_env.sh to restore .env file"
