
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import jwt
import secrets
from models import User, db
from forms import LoginForm, RegistrationForm
from auth_utils import generate_otp, send_otp_email
from email_validator import validate_email, EmailNotValidError
from extensions import mail as extensions_mail
import os

auth_bp = Blueprint('auth', __name__)

# Profile management routes
@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = current_user
    if request.method == 'POST':
        bio = request.form.get('bio', '').strip()
        user.bio = bio
        # Handle profile image upload
        if 'profile_image' in request.files:
            image = request.files['profile_image']
            if image and image.filename:
                filename = secure_filename(image.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
                os.makedirs(upload_folder, exist_ok=True)
                image_path = os.path.join(upload_folder, filename)
                image.save(image_path)
                user.profile_image = f'uploads/profiles/{filename}'
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.profile'))
    return render_template('profile.html', user=user)

# View other user profiles
@auth_bp.route('/user/<int:user_id>')
def view_user_profile(user_id):
    user = User.query.get_or_404(user_id)
    from models import Visit, UserAchievement
    user_visits = Visit.query.filter_by(user_id=user.id).order_by(Visit.visit_date.desc()).all()
    user_achievements = UserAchievement.query.filter_by(user_id=user.id).all()
    return render_template('view_profile.html',
        user=user,
        visits=user_visits,
        achievements=user_achievements
    )

# Temporary route to print the actual Google OAuth callback URI
@auth_bp.route('/print-google-callback-uri')
def print_google_callback_uri():
    uri = url_for('auth.google_callback', _external=True)
    return f"<h2>Google OAuth Callback URI:</h2><p>{uri}</p>"
from auth_utils import generate_otp, send_otp_email
from email_validator import validate_email, EmailNotValidError
import os

# Try to import Authlib for OAuth; if missing, fall back to a no-op implementation
try:
    from authlib.integrations.flask_client import OAuth
    oauth = OAuth()
    _OAUTH_AVAILABLE = True
except Exception:
    oauth = None
    _OAUTH_AVAILABLE = False
def init_oauth(app):
    if not _OAUTH_AVAILABLE:
        return
    oauth.init_app(app)
    # Register Google OAuth client
    oauth.register(
        name='google',
        client_id=os.getenv('GOOGLE_CLIENT_ID'),
        client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
        server_metadata_url=os.getenv('GOOGLE_DISCOVERY_URL'),
        client_kwargs={'scope': 'openid email profile'}
    )

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    form = RegistrationForm()
    if form.validate_on_submit():
        # Validate email deliverability before creating user
        try:
            valid = validate_email(form.email.data.strip().lower(), check_deliverability=True)
            normalized_email = valid.email
        except EmailNotValidError as e:
            form.email.errors = (str(e),)
            return render_template('register.html', title='Register', form=form)
        # Create new user
        user = User(
            username=form.username.data,
            email=normalized_email,
            password_hash=generate_password_hash(form.password.data)
        )
        
        # Generate verification token
        user.verification_token = secrets.token_urlsafe(32)
        user.verification_token_expiry = datetime.utcnow() + timedelta(hours=24)
        
        db.session.add(user)
        db.session.commit()
        
        # Send verification email
        send_verification_email(user.email, user.verification_token)
        
        flash('Registration successful! Please check your email to verify your account.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('register.html', title='Register', form=form)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user:
            form.email.errors = ('This email does not exist. Please register first or check your email address.',)
            return render_template('login.html', title='Login', form=form)
        if check_password_hash(user.password_hash, form.password.data):
            if not user.is_verified:
                flash('Your email is not verified yet. Please check your email for the verification link. You can still proceed with login using OTP.', 'warning')
            otp = generate_otp()
            user.otp_code = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
            user.otp_verified = False
            db.session.commit()
            email_sent = send_otp_email(user.email, otp)
            if not email_sent:
                flash('Warning: Could not send OTP email. Check your email configuration.', 'warning')
            session['user_id_for_otp'] = user.id
            flash('OTP has been sent to your email (or printed to console if not configured). Please enter it to complete login.', 'success')
            return redirect(url_for('auth.verify_otp'))
        else:
            form.password.errors = ('Invalid password',)
    return render_template('login.html', title='Login', form=form)

@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    user_id = session.get('user_id_for_otp')
    if not user_id:
        flash('Session expired. Please login again.', 'danger')
        return redirect(url_for('auth.login'))
    
    user = User.query.get(user_id)
    if not user:
        flash('User not found. Please login again.', 'danger')
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        otp_code = request.form.get('otp_code', '').strip()
        
        # Check if OTP is valid
        if not otp_code:
            flash('Please enter the OTP.', 'danger')
            return render_template('otp_verify.html', email=user.email)
        
        # Check OTP expiry
        if user.otp_expiry and user.otp_expiry < datetime.utcnow():
            flash('OTP has expired. Please login again to get a new OTP.', 'danger')
            session.pop('user_id_for_otp', None)
            return redirect(url_for('auth.login'))
        
        # Check OTP match
        if user.otp_code == otp_code:
            user.otp_verified = True
            user.otp_code = None
            user.otp_expiry = None
            db.session.commit()
            
            # Log in the user
            login_user(user, remember=request.form.get('remember'))
            session.pop('user_id_for_otp', None)
            
            flash('Login successful!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')
    
    return render_template('otp_verify.html', email=user.email)

@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    user_id = session.get('user_id_for_otp')
    if not user_id:
        return {'status': 'error', 'message': 'Session expired'}, 401
    
    user = User.query.get(user_id)
    if not user:
        return {'status': 'error', 'message': 'User not found'}, 404
    
    # Generate new OTP
    otp = generate_otp()
    user.otp_code = otp
    user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
    db.session.commit()
    
    # Send OTP email
    if send_otp_email(user.email, otp):
        return {'status': 'success', 'message': 'OTP resent to your email'}, 200
    else:
        return {'status': 'error', 'message': 'Failed to resend OTP'}, 500

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    """Handle forgot password requests"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        
        # Check if email exists
        user = User.query.filter_by(email=email).first()
        if not user:
            flash('No account found with that email address.', 'error')
            return render_template('forgot_password.html', form={'email': email})
        
        # Generate reset token
        from auth_utils import generate_token
        reset_token = generate_token(user.id, is_admin=False)
        
        # Send reset email
        from auth_utils import send_otp_email
        # Reusing OTP email function for password reset
        otp = generate_otp()
        print(f"DEBUG: Generated OTP: '{otp}' (type: {type(otp)})")
        session['reset_otp'] = otp
        session['reset_email'] = email
        session['reset_otp_time'] = datetime.utcnow().isoformat()
        print(f"DEBUG: Stored in session - OTP: '{session['reset_otp']}'")
        
        email_sent = send_otp_email(email, otp, context='password_reset')
        if email_sent:
            flash('Password reset instructions sent to your email.', 'info')
            return redirect(url_for('auth.otp_verify_reset'))
        else:
            flash('Error sending reset email. Please try again.', 'error')
            return render_template('forgot_password.html', form={'email': email})
    
    return render_template('forgot_password.html')

@auth_bp.route('/otp_verify_reset', methods=['GET', 'POST'])
def otp_verify_reset():
    """Verify OTP for password reset"""
    print(f"DEBUG: Session state: {dict(session)}")
    if request.method == 'POST':
        otp = request.form.get('otp_code', '').strip()
        stored_otp = session.get('reset_otp')
        stored_time = session.get('reset_otp_time')
        
        print(f"DEBUG: User entered OTP: '{otp}' (type: {type(otp)})")
        print(f"DEBUG: User entered OTP repr: {repr(otp)}")
        print(f"DEBUG: User entered OTP length: {len(otp)}")
        print(f"DEBUG: Stored OTP: '{stored_otp}' (type: {type(stored_otp)})")
        print(f"DEBUG: Stored OTP repr: {repr(stored_otp)}")
        print(f"DEBUG: Stored OTP length: {len(stored_otp)}")
        print(f"DEBUG: Comparison result: {str(otp).strip() == str(stored_otp).strip()}")
        
        # Try different comparison methods
        print(f"DEBUG: Direct comparison: {otp == stored_otp}")
        print(f"DEBUG: Stripped comparison: {otp.strip() == stored_otp.strip()}")
        print(f"DEBUG: Repr comparison: {repr(otp) == repr(stored_otp)}")
        
        if not stored_otp or not stored_time:
            flash('Invalid or expired reset session.', 'error')
            return redirect(url_for('auth.forgot_password'))

        from datetime import datetime, timedelta

        # Convert stored time back to datetime
        try:
            stored_time_dt = datetime.fromisoformat(stored_time)
        except Exception:
            flash('Invalid session time. Please request OTP again.', 'error')
            return redirect(url_for('auth.forgot_password'))

        # Check OTP expiry (10 minutes)
        if datetime.utcnow() - stored_time_dt > timedelta(minutes=10):
            flash('OTP has expired. Please request a new one.', 'error')
            return redirect(url_for('auth.forgot_password'))

        # Debug logging
        print(f"DEBUG: User entered OTP: '{otp}' (type: {type(otp)})")
        print(f"DEBUG: Stored OTP: '{stored_otp}' (type: {type(stored_otp)})")
        print(f"DEBUG: Comparison result: {str(otp).strip() == str(stored_otp).strip()}")
        
        # Ensure both OTPs are compared as strings
        if str(otp).strip() == str(stored_otp).strip():
            reset_email = session.get('reset_email')

            # Clear only OTP and time, but keep email for password reset
            session.pop('reset_otp', None)
            session.pop('reset_otp_time', None)

            flash('OTP verified. You can now reset your password.', 'info')
            return redirect(url_for('auth.reset_password', email=reset_email))
        else:
            flash('Invalid OTP. Please try again.', 'error')
            return render_template('otp_verify_reset.html')

    return render_template('otp_verify_reset.html', email=session.get('reset_email', ''))

@auth_bp.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    """Reset password with OTP verification"""
    if not session.get('reset_email'):
        flash('Invalid session. Please start over.', 'error')
        return redirect(url_for('auth.forgot_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not new_password or len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('reset_password.html')
        
        if new_password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('reset_password.html')
        
        # Update password
        user = User.query.filter_by(email=session['reset_email']).first()
        if user:
            user.password_hash = generate_password_hash(new_password, method='sha256')
            db.session.commit()
            
            # Clear session
            session.pop('reset_email', None)
            
            flash('Password reset successfully. Please login with your new password.', 'info')
            return redirect(url_for('auth.login'))
    
    return render_template('reset_password.html', email=session.get('reset_email', ''))


def send_verification_email(email, token):
        """Send email verification link to user email."""
        verification_url = url_for('auth.verify_email', token=token, _external=True)
    
        try:
                sender_email = current_app.config.get('MAIL_USERNAME')
                smtp_configured = bool(sender_email and current_app.config.get('MAIL_PASSWORD'))
        
                text = f"Please click the link below to verify your email:\n{verification_url}\n\nThis link will expire in 24 hours."
                html = f"""\
                <html>
                    <body>
                        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                            <h2 style="color: #4F46E5;">GlobeTrotter - Verify Your Email</h2>
                            <p>Welcome to GlobeTrotter! Please verify your email to complete registration.</p>
                            <p>
                                <a href="{verification_url}" style="display: inline-block; padding: 12px 30px; background-color: #4F46E5; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0;">
                                    Verify Email
                                </a>
                            </p>
                            <p>Or copy and paste this link in your browser:</p>
                            <p style="word-break: break-all; color: #666;">{verification_url}</p>
                            <p><strong>This link will expire in 24 hours.</strong></p>
                            <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                            <p style="color: #666; font-size: 12px;">This is an automated message. Please do not reply to this email.</p>
                        </div>
                    </body>
                </html>
                """
        
                if smtp_configured and extensions_mail:
                        # Use Flask-Mail
                        print(f"Attempting to send email via Flask-Mail to {email}")
                        print(f"Sender: {sender_email}")
                        print(f"Mail config: Server={current_app.config.get('MAIL_SERVER')}, Port={current_app.config.get('MAIL_PORT')}")
                        msg = Message(subject='Verify Your GlobeTrotter Account',
                                                    sender=current_app.config.get('MAIL_DEFAULT_SENDER') or sender_email,
                                                    recipients=[email])
                        msg.body = text
                        msg.html = html
                        try:
                            extensions_mail.send(msg)
                            print(f"Email sent successfully via Flask-Mail")
                            return True
                        except Exception as e:
                            print(f"Flask-Mail error: {e}")
                            return False
        
                # Fallback: use smtplib
                import smtplib
                from email.mime.text import MIMEText
                from email.mime.multipart import MIMEMultipart
        
                smtp_server = current_app.config.get('MAIL_SERVER', 'smtp.gmail.com')
                smtp_port = current_app.config.get('MAIL_PORT', 587)
                sender_password = current_app.config.get('MAIL_PASSWORD')
                
                print(f"Fallback: Attempting to send via smtplib to {email}")
                print(f"Fallback: Server={smtp_server}, Port={smtp_port}, User={sender_email}")
        
                if not smtp_configured:
                        # If email config not set, just log it (for development)
                        print(f"[TEST MODE] Verification URL for {email}: {verification_url}")
                        return True
        
                message = MIMEMultipart('alternative')
                message['Subject'] = 'Verify Your GlobeTrotter Account'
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
                print(f"Error sending verification email: {e}")
                return False
@auth_bp.route('/verify/<token>')
def verify_email(token):
    user = User.query.filter_by(verification_token=token).first()
    
    if not user:
        flash('Invalid or expired verification token.', 'danger')
        return redirect(url_for('auth.login'))
        
    if user.verification_token_expiry < datetime.utcnow():
        flash('Verification token has expired. Please register again.', 'danger')
        return redirect(url_for('auth.register'))
        
    user.is_verified = True
    user.verification_token = None
    user.verification_token_expiry = None
    db.session.commit()
    
    flash('Your email has been verified! You can now log in.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/google')
def google_login():
    # Start OAuth flow with Google (only if Authlib is available)
    if not _OAUTH_AVAILABLE:
        flash('Google sign-in is not available because the Authlib dependency is missing.', 'warning')
        return redirect(url_for('auth.login'))

    if not (os.getenv('GOOGLE_CLIENT_ID') and os.getenv('GOOGLE_CLIENT_SECRET')):
        flash('Google sign-in is not configured. Please set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.', 'warning')
        return redirect(url_for('auth.login'))

    redirect_uri = url_for('auth.google_callback', _external=True)
    print(f"DEBUG: Google OAuth redirect URI: {redirect_uri}")
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/google/callback')
def google_callback():
    if not _OAUTH_AVAILABLE:
        flash('Google sign-in is not available because the Authlib dependency is missing.', 'warning')
        return redirect(url_for('auth.login'))

    token = oauth.google.authorize_access_token()
    if not token:
        flash('Google authentication failed.', 'danger')
        return redirect(url_for('auth.login'))

    userinfo = oauth.google.parse_id_token(token, nonce=None)
    if not userinfo:
        flash('Failed to retrieve user info from Google.', 'danger')
        return redirect(url_for('auth.login'))

    # Find or create user
    email = userinfo.get('email')
    name = userinfo.get('name') or userinfo.get('email').split('@')[0]

    user = User.query.filter_by(email=email).first()
    if not user:
        # create a new user and mark verified
        user = User(username=name, email=email, password_hash=generate_password_hash(secrets.token_urlsafe(16)))
        user.is_verified = True
        db.session.add(user)
        db.session.commit()

    # Log the user in
    login_user(user)
    flash('Logged in with Google.', 'success')
    return redirect(url_for('index'))
