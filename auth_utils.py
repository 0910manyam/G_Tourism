import jwt
import secrets
import random
import smtplib
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, current_app
from werkzeug.security import check_password_hash
from models import User
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app
from flask_mail import Message
from extensions import mail as extensions_mail

def generate_token(user_id, is_admin=False):
    """Generate JWT token for the user"""
    payload = {
        'exp': datetime.utcnow() + timedelta(days=1),
        'iat': datetime.utcnow(),
        'sub': user_id,
        'is_admin': is_admin
    }
    return jwt.encode(
        payload,
        current_app.config['JWT_SECRET_KEY'],
        algorithm='HS256'
    )

def generate_otp():
    """Generate a 6-digit OTP"""
    return str(random.randint(100000, 999999))

def send_otp_email(email, otp, context='login'):
    """Send OTP to user email using Flask-Mail if configured, otherwise fallback to smtplib or console."""
    try:
        # If Flask-Mail is initialized and credentials are provided, prefer it
        sender_email = current_app.config.get('MAIL_USERNAME')
        smtp_configured = bool(sender_email and current_app.config.get('MAIL_PASSWORD'))

        if context == 'password_reset':
            text = f"Your OTP for GlobeTrotter password reset is: {otp}\n\nThis OTP will expire in 10 minutes."
            html = f"""\
            <html>
              <body>
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                  <h2 style="color: #4F46E5;">GlobeTrotter - Password Reset OTP</h2>
                  <p>Your One-Time Password (OTP) for password reset is:</p>
                  <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #4F46E5; letter-spacing: 2px; margin: 0;">{otp}</h1>
                  </div>
                  <p><strong>This OTP will expire in 10 minutes.</strong></p>
                  <p>If you did not request this OTP, please ignore this email.</p>
                  <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                  <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply to this email.</p>
                </div>
              </body>
            </html>
            """
        else:  # Default login context
            text = f"Your OTP for GlobeTrotter login is: {otp}\n\nThis OTP will expire in 10 minutes."
            html = f"""\
            <html>
              <body>
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                  <h2 style="color: #4F46E5;">GlobeTrotter - Login OTP</h2>
                  <p>Your One-Time Password (OTP) for login is:</p>
                  <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #4F46E5; letter-spacing: 2px; margin: 0;">{otp}</h1>
                  </div>
                  <p><strong>This OTP will expire in 10 minutes.</strong></p>
                  <p>If you did not request this OTP, please ignore this email.</p>
                  <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                  <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply to this email.</p>
                </div>
              </body>
            </html>
            """

        if smtp_configured and extensions_mail:
            # Use Flask-Mail
            subject = 'Your OTP for GlobeTrotter Password Reset' if context == 'password_reset' else 'Your OTP for GlobeTrotter Login'
            msg = Message(subject=subject,
                          sender=current_app.config.get('MAIL_DEFAULT_SENDER') or sender_email,
                          recipients=[email])
            msg.body = text
            msg.html = html
            extensions_mail.send(msg)
            return True

        # Fallback: use smtplib if minimal config present
        smtp_server = current_app.config.get('MAIL_SERVER', 'smtp.gmail.com')
        smtp_port = current_app.config.get('MAIL_PORT', 587)
        sender_password = current_app.config.get('MAIL_PASSWORD')

        if not smtp_configured:
            # If email config not set, just log it (for development)
            print(f"[TEST MODE] OTP for {email}: {otp}")
            return True

        # Create message using MIME
        message = MIMEMultipart('alternative')
        message['Subject'] = 'Your OTP for GlobeTrotter Password Reset' if context == 'password_reset' else 'Your OTP for GlobeTrotter Login'
        message['From'] = sender_email
        message['To'] = email
        message.attach(MIMEText(text, 'plain'))
        message.attach(MIMEText(html, 'html'))

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, email, message.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Error sending OTP email: {e}")
        return False

def token_required(f):
    """Decorator to protect routes with JWT"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Check for token in Authorization header
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header.split(" ")[1]
        
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
            
        try:
            data = jwt.decode(
                token, 
                current_app.config['JWT_SECRET_KEY'],
                algorithms=['HS256']
            )
            current_user = User.query.get(data['sub'])
            if not current_user:
                return jsonify({'message': 'User not found'}), 401
                
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token'}), 401
            
        return f(current_user, *args, **kwargs)
    
    return decorated

def admin_required(f):
    """Decorator to protect admin-only routes"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header.split(" ")[1]
        
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
            
        try:
            data = jwt.decode(
                token, 
                current_app.config['JWT_SECRET_KEY'],
                algorithms=['HS256']
            )
            
            if not data.get('is_admin', False):
                return jsonify({'message': 'Admin access required'}), 403
                
            current_user = User.query.get(data['sub'])
            if not current_user or not current_user.is_admin:
                return jsonify({'message': 'Admin access required'}), 403
                
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid token'}), 401
            
        return f(current_user, *args, **kwargs)
    
    return decorated

