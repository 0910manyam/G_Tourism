from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
from verification_service import comprehensive_verification

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gamified_tourism.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    visits = db.relationship('Visit', backref='user', lazy=True)
    achievements = db.relationship('UserAchievement', backref='user', lazy=True)
    bookings = db.relationship('Booking', backref='user', lazy=True)

class Destination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    category = db.Column(db.String(50))  # offbeat, popular, adventure, cultural, etc.
    image_url = db.Column(db.String(500))
    popularity_score = db.Column(db.Integer, default=0)
    points_reward = db.Column(db.Integer, default=100)
    is_offbeat = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    challenges = db.relationship('Challenge', backref='destination', lazy=True)
    visits = db.relationship('Visit', backref='destination', lazy=True)

class Challenge(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    points = db.Column(db.Integer, default=50)
    challenge_type = db.Column(db.String(50))  # photo, checkin, quiz, activity
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Visit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    visit_date = db.Column(db.DateTime, default=datetime.utcnow)
    points_earned = db.Column(db.Integer, default=0)
    verified = db.Column(db.Boolean, default=False)

class Achievement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(100))
    points_required = db.Column(db.Integer)
    badge_type = db.Column(db.String(50))  # bronze, silver, gold, platinum

class UserAchievement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievement.id'), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)
    achievement = db.relationship('Achievement')

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    booking_type = db.Column(db.String(50))  # hotel, activity, dining
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    travel_date = db.Column(db.DateTime)
    discount_applied = db.Column(db.Float, default=0)
    points_used = db.Column(db.Integer, default=0)
    status = db.Column(db.String(50), default='pending')
    destination = db.relationship('Destination')

class ChallengeSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenge.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    image_filename = db.Column(db.String(500), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    verification_status = db.Column(db.String(50), default='pending')  # pending, verified, rejected
    verification_notes = db.Column(db.Text)
    ai_confidence_score = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    verified_at = db.Column(db.DateTime)
    points_awarded = db.Column(db.Integer, default=0)
    user = db.relationship('User', backref='challenge_submissions')
    challenge = db.relationship('Challenge')
    destination = db.relationship('Destination')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Helper function to calculate user level
def calculate_level(points):
    return (points // 500) + 1

# Helper function to check and award achievements
def check_and_award_achievements(user):
    """
    Check if user qualifies for any new achievements and award them
    """
    achievements_to_check = [
        {
            'name': 'First Steps',
            'condition': lambda u: len(u.visits) >= 1,
            'description': 'Complete your first destination visit',
            'icon': 'trophy',
            'points_required': 0,
            'badge_type': 'bronze'
        },
        {
            'name': 'Explorer',
            'condition': lambda u: len(u.visits) >= 5,
            'description': 'Visit 5 different destinations',
            'icon': 'map',
            'points_required': 500,
            'badge_type': 'silver'
        },
        {
            'name': 'Adventurer',
            'condition': lambda u: len(u.visits) >= 10,
            'description': 'Visit 10 different destinations',
            'icon': 'compass',
            'points_required': 1000,
            'badge_type': 'gold'
        },
        {
            'name': 'Offbeat Pioneer',
            'condition': lambda u: sum(1 for v in u.visits if v.destination.is_offbeat) >= 5,
            'description': 'Visit 5 offbeat locations',
            'icon': 'star',
            'points_required': 750,
            'badge_type': 'gold'
        },
        {
            'name': 'Master Traveler',
            'condition': lambda u: u.level >= 10,
            'description': 'Reach level 10',
            'icon': 'crown',
            'points_required': 5000,
            'badge_type': 'platinum'
        },
        {
            'name': 'Challenge Master',
            'condition': lambda u: len(u.challenge_submissions) >= 5 and sum(1 for cs in u.challenge_submissions if cs.verification_status == 'verified') >= 5,
            'description': 'Complete 5 challenges successfully',
            'icon': 'star',
            'points_required': 500,
            'badge_type': 'silver'
        },
        {
            'name': 'Point Collector',
            'condition': lambda u: u.points >= 2000,
            'description': 'Earn 2000 points',
            'icon': 'coins',
            'points_required': 2000,
            'badge_type': 'silver'
        }
    ]
    
    for achievement_data in achievements_to_check:
        # Check if user already has this achievement
        existing = Achievement.query.filter_by(name=achievement_data['name']).first()
        if not existing:
            # Create achievement if it doesn't exist
            existing = Achievement(
                name=achievement_data['name'],
                description=achievement_data['description'],
                icon=achievement_data['icon'],
                points_required=achievement_data['points_required'],
                badge_type=achievement_data['badge_type']
            )
            db.session.add(existing)
            db.session.commit()
        
        # Check if user already earned this achievement
        user_has_achievement = UserAchievement.query.filter_by(
            user_id=user.id,
            achievement_id=existing.id
        ).first()
        
        # Award achievement if user qualifies and doesn't have it yet
        if not user_has_achievement and achievement_data['condition'](user):
            user_achievement = UserAchievement(
                user_id=user.id,
                achievement_id=existing.id
            )
            db.session.add(user_achievement)
            db.session.commit()

# Helper function to check allowed file extensions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Helper function to save uploaded file
def save_uploaded_file(file):
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
        filename = timestamp + filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

# Routes
@app.route('/')
def index():
    # Get featured destinations
    featured_destinations = Destination.query.filter_by(is_offbeat=True).limit(6).all()
    popular_destinations = Destination.query.order_by(Destination.popularity_score.desc()).limit(6).all()
    
    user_data = None
    if current_user.is_authenticated:
        user_data = {
            'points': current_user.points,
            'level': current_user.level,
            'visits_count': len(current_user.visits),
            'achievements_count': len(current_user.achievements)
        }
    
    return render_template('index.html', 
                         featured=featured_destinations,
                         popular=popular_destinations,
                         user_data=user_data)

@app.route('/explore')
def explore():
    category = request.args.get('category', 'all')
    search_query = request.args.get('q', '')
    
    query = Destination.query
    
    if category != 'all':
        query = query.filter_by(category=category)
    
    if search_query:
        query = query.filter(
            (Destination.name.ilike(f'%{search_query}%')) |
            (Destination.location.ilike(f'%{search_query}%')) |
            (Destination.description.ilike(f'%{search_query}%'))
        )
    
    destinations = query.all()
    
    return render_template('explore.html', 
                         destinations=destinations,
                         category=category,
                         search_query=search_query)

@app.route('/destination/<int:destination_id>')
def destination_detail(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    challenges = Challenge.query.filter_by(destination_id=destination_id, is_active=True).all()
    
    user_visited = False
    if current_user.is_authenticated:
        user_visited = Visit.query.filter_by(
            user_id=current_user.id,
            destination_id=destination_id
        ).first() is not None
    
    return render_template('destination.html',
                         destination=destination,
                         challenges=challenges,
                         user_visited=user_visited)

@app.route('/checkin/<int:destination_id>', methods=['POST'])
@login_required
def checkin(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    
    # Check if already visited
    existing_visit = Visit.query.filter_by(
        user_id=current_user.id,
        destination_id=destination_id
    ).first()
    
    if existing_visit:
        return jsonify({'success': False, 'message': 'Already checked in to this destination'})
    
    # Create visit record
    visit = Visit(
        user_id=current_user.id,
        destination_id=destination_id,
        points_earned=destination.points_reward,
        verified=True
    )
    db.session.add(visit)
    
    # Update user points and level
    current_user.points += destination.points_reward
    current_user.level = calculate_level(current_user.points)
    
    # Update destination popularity
    destination.popularity_score += 1
    
    db.session.commit()
    
    # Check for new achievements
    check_and_award_achievements(current_user)
    
    return jsonify({
        'success': True,
        'points_earned': destination.points_reward,
        'total_points': current_user.points,
        'level': current_user.level
    })

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('register'))
            
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password, method='sha256')
        )
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid username or password', 'error')
            return redirect(url_for('login'))
            
        login_user(user)
        return redirect(url_for('index'))
        
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/leaderboard')
def leaderboard():
    top_users = User.query.order_by(User.points.desc()).limit(50).all()
    return render_template('leaderboard.html', users=top_users)

@app.route('/profile')
@login_required
def profile():
    user_visits = Visit.query.filter_by(user_id=current_user.id).order_by(Visit.visit_date.desc()).all()
    user_achievements = UserAchievement.query.filter_by(user_id=current_user.id).all()
    
    return render_template('profile.html',
                         visits=user_visits,
                         achievements=user_achievements)

# API Endpoints
@app.route('/api/search')
def api_search():
    query = request.args.get('q', '')
    category = request.args.get('category', '')
    
    destinations_query = Destination.query
    
    if query:
        destinations_query = destinations_query.filter(
            (Destination.name.ilike(f'%{query}%')) |
            (Destination.location.ilike(f'%{query}%')) |
            (Destination.description.ilike(f'%{query}%'))
        )
    
    if category:
        destinations_query = destinations_query.filter_by(category=category)
    
    destinations = destinations_query.limit(20).all()
    
    return jsonify([{
        'id': d.id,
        'name': d.name,
        'location': d.location,
        'category': d.category,
        'image_url': d.image_url,
        'points_reward': d.points_reward,
        'is_offbeat': d.is_offbeat
    } for d in destinations])

@app.route('/api/destinations/<int:destination_id>')
def api_destination(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    return jsonify({
        'id': destination.id,
        'name': destination.name,
        'description': destination.description,
        'location': destination.location,
        'latitude': destination.latitude,
        'longitude': destination.longitude,
        'category': destination.category,
        'image_url': destination.image_url,
        'points_reward': destination.points_reward,
        'is_offbeat': destination.is_offbeat
    })

@app.route('/api/leaderboard')
def api_leaderboard():
    top_users = User.query.order_by(User.points.desc()).limit(10).all()
    return jsonify([{
        'rank': idx + 1,
        'username': user.username,
        'points': user.points,
        'level': user.level,
        'visits': len(user.visits)
    } for idx, user in enumerate(top_users)])

@app.route('/api/user/stats')
@login_required
def api_user_stats():
    return jsonify({
        'username': current_user.username,
        'points': current_user.points,
        'level': current_user.level,
        'visits_count': len(current_user.visits),
        'achievements_count': len(current_user.achievements)
    })

# Admin Routes
@app.route('/admin')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    destinations = Destination.query.all()
    challenges = Challenge.query.all()
    users = User.query.all()
    
    return render_template('admin_dashboard.html',
                         destinations=destinations,
                         challenges=challenges,
                         users=users,
                         total_destinations=len(destinations),
                         total_challenges=len(challenges),
                         total_users=len(users))

@app.route('/admin/add-challenge', methods=['GET', 'POST'])
@login_required
def add_challenge():
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        destination_id = request.form.get('destination_id')
        title = request.form.get('title')
        description = request.form.get('description')
        points = request.form.get('points', 50)
        challenge_type = request.form.get('challenge_type', 'activity')
        
        if not destination_id or not title:
            flash('Destination and title are required', 'error')
            return redirect(url_for('add_challenge'))
        
        challenge = Challenge(
            destination_id=int(destination_id),
            title=title,
            description=description,
            points=int(points),
            challenge_type=challenge_type,
            is_active=True
        )
        db.session.add(challenge)
        db.session.commit()
        
        flash(f'Challenge "{title}" added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    destinations = Destination.query.all()
    return render_template('add_challenge.html', destinations=destinations)

@app.route('/admin/edit-challenge/<int:challenge_id>', methods=['GET', 'POST'])
@login_required
def edit_challenge(challenge_id):
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    challenge = Challenge.query.get_or_404(challenge_id)
    
    if request.method == 'POST':
        challenge.title = request.form.get('title', challenge.title)
        challenge.description = request.form.get('description', challenge.description)
        challenge.points = int(request.form.get('points', challenge.points))
        challenge.challenge_type = request.form.get('challenge_type', challenge.challenge_type)
        challenge.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        flash('Challenge updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    
    destinations = Destination.query.all()
    return render_template('edit_challenge.html', challenge=challenge, destinations=destinations)

@app.route('/admin/delete-challenge/<int:challenge_id>', methods=['POST'])
@login_required
def delete_challenge(challenge_id):
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    challenge = Challenge.query.get_or_404(challenge_id)
    challenge_title = challenge.title
    db.session.delete(challenge)
    db.session.commit()
    
    flash(f'Challenge "{challenge_title}" deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/make-admin/<int:user_id>', methods=['POST'])
@login_required
def make_admin(user_id):
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    user.is_admin = True
    db.session.commit()
    
    flash(f'User {user.username} is now an admin!', 'success')
    return redirect(url_for('admin_dashboard'))

# Challenge Submission Routes
@app.route('/challenge/<int:challenge_id>/submit', methods=['GET', 'POST'])
@login_required
def submit_challenge(challenge_id):
    challenge = Challenge.query.get_or_404(challenge_id)
    destination = challenge.destination
    
    # Check if user already submitted this challenge
    existing_submission = ChallengeSubmission.query.filter_by(
        user_id=current_user.id,
        challenge_id=challenge_id
    ).first()
    
    if existing_submission and existing_submission.verification_status == 'verified':
        flash('You have already completed this challenge!', 'info')
        return redirect(url_for('destination_detail', destination_id=destination.id))
    
    if request.method == 'POST':
        # Check if file is present
        if 'image' not in request.files:
            flash('No image file provided', 'error')
            return redirect(url_for('submit_challenge', challenge_id=challenge_id))
        
        file = request.files['image']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('submit_challenge', challenge_id=challenge_id))
        
        if not allowed_file(file.filename):
            flash('Only PNG, JPG, JPEG, and GIF files are allowed', 'error')
            return redirect(url_for('submit_challenge', challenge_id=challenge_id))
        
        # Save file
        filename = save_uploaded_file(file)
        if not filename:
            flash('Failed to save image', 'error')
            return redirect(url_for('submit_challenge', challenge_id=challenge_id))
        
        # Get geolocation data
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        
        # Create submission record
        submission = ChallengeSubmission(
            user_id=current_user.id,
            challenge_id=challenge_id,
            destination_id=destination.id,
            image_filename=filename,
            latitude=latitude,
            longitude=longitude,
            verification_status='pending'
        )
        db.session.add(submission)
        db.session.commit()
        
        # Perform automatic verification
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        verification_result = comprehensive_verification(
            image_path,
            latitude,
            longitude,
            destination.name,
            destination.location,
            destination.latitude,
            destination.longitude,
            challenge.description
        )
        
        # Update submission with verification results
        submission.verification_status = 'verified' if verification_result['verified'] else 'rejected'
        submission.ai_confidence_score = verification_result['overall_confidence']
        submission.verification_notes = verification_result['final_notes']
        submission.verified_at = datetime.utcnow()
        
        # Award points if verified
        if verification_result['verified']:
            submission.points_awarded = challenge.points
            current_user.points += challenge.points
            current_user.level = calculate_level(current_user.points)
            flash(f'✓ Challenge verified! You earned {challenge.points} points!', 'success')
        else:
            flash('✗ Challenge verification failed. Please try again with a better photo and location.', 'error')
        
        db.session.commit()
        
        # Check for new achievements
        check_and_award_achievements(current_user)
        
        return redirect(url_for('destination_detail', destination_id=destination.id))
    
    return render_template('submit_challenge.html', challenge=challenge, destination=destination)

@app.route('/submissions')
@login_required
def my_submissions():
    submissions = ChallengeSubmission.query.filter_by(user_id=current_user.id).order_by(ChallengeSubmission.submitted_at.desc()).all()
    return render_template('my_submissions.html', submissions=submissions)

@app.route('/admin/submissions')
@login_required
def admin_submissions():
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    # Get all pending submissions
    pending_submissions = ChallengeSubmission.query.filter_by(verification_status='pending').all()
    verified_submissions = ChallengeSubmission.query.filter_by(verification_status='verified').all()
    rejected_submissions = ChallengeSubmission.query.filter_by(verification_status='rejected').all()
    
    return render_template('admin_submissions.html',
                         pending=pending_submissions,
                         verified=verified_submissions,
                         rejected=rejected_submissions)

@app.route('/admin/submission/<int:submission_id>/verify', methods=['POST'])
@login_required
def verify_submission(submission_id):
    if not current_user.is_admin:
        flash('Access denied. Admin only.', 'error')
        return redirect(url_for('index'))
    
    submission = ChallengeSubmission.query.get_or_404(submission_id)
    action = request.form.get('action')  # 'approve' or 'reject'
    notes = request.form.get('notes', '')
    
    if action == 'approve':
        submission.verification_status = 'verified'
        submission.verification_notes = notes or submission.verification_notes
        submission.verified_at = datetime.utcnow()
        
        # Award points
        if submission.points_awarded == 0:
            submission.points_awarded = submission.challenge.points
            submission.user.points += submission.challenge.points
            submission.user.level = calculate_level(submission.user.points)
        
        flash(f'Submission approved! Points awarded to {submission.user.username}', 'success')
    
    elif action == 'reject':
        submission.verification_status = 'rejected'
        submission.verification_notes = notes or 'Rejected by admin'
        submission.verified_at = datetime.utcnow()
        flash(f'Submission rejected', 'info')
    
    db.session.commit()
    return redirect(url_for('admin_submissions'))

# Initialize database with sample data
def init_sample_data():
    # Create admin user if it doesn't exist
    if User.query.filter_by(username='admin').first() is None:
        admin_user = User(
            username='admin',
            email='admin@travelquest.com',
            password_hash=generate_password_hash('admin123', method='sha256'),
            is_admin=True,
            points=0,
            level=1
        )
        db.session.add(admin_user)
        db.session.commit()
        print("Admin user created successfully!")
    
    if Destination.query.count() == 0:
        sample_destinations = [
            # ASIA - India
            {'name': 'Spiti Valley', 'description': 'A cold desert mountain valley located high in the Himalayas. Experience pristine landscapes and ancient monasteries.', 'location': 'Himachal Pradesh, India', 'latitude': 32.2432, 'longitude': 78.0414, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800', 'points_reward': 200, 'is_offbeat': True},
            {'name': 'Hampi', 'description': 'Ancient village with magnificent ruins, temples, and boulder-strewn landscapes.', 'location': 'Karnataka, India', 'latitude': 15.3350, 'longitude': 76.4600, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1609920658906-8223bd289001?w=800', 'points_reward': 150, 'is_offbeat': True},
            {'name': 'Ziro Valley', 'description': 'Picturesque valley known for rice fields and Apatani tribal culture.', 'location': 'Arunachal Pradesh, India', 'latitude': 27.5450, 'longitude': 93.8300, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 180, 'is_offbeat': True},
            {'name': 'Gokarna', 'description': 'Serene beach town with pristine beaches and spiritual vibes.', 'location': 'Karnataka, India', 'latitude': 14.5426, 'longitude': 74.3190, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 120, 'is_offbeat': True},
            {'name': 'Tawang', 'description': 'Beautiful monastery town nestled in the Eastern Himalayas.', 'location': 'Arunachal Pradesh, India', 'latitude': 27.5860, 'longitude': 91.8570, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 190, 'is_offbeat': True},
            {'name': 'Khajjiar', 'description': 'Mini Switzerland of India with lush meadows and dense forests.', 'location': 'Himachal Pradesh, India', 'latitude': 32.5500, 'longitude': 76.0500, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': True},
            {'name': 'Taj Mahal', 'description': 'Iconic white marble mausoleum and symbol of eternal love.', 'location': 'Agra, India', 'latitude': 27.1751, 'longitude': 78.0421, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Jaipur', 'description': 'The Pink City with magnificent palaces and forts.', 'location': 'Rajasthan, India', 'latitude': 26.9124, 'longitude': 75.7873, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Kerala Backwaters', 'description': 'Serene network of lagoons and lakes with houseboat cruises.', 'location': 'Kerala, India', 'latitude': 9.2827, 'longitude': 76.2752, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1537225228614-b4fad34a0b60?w=800', 'points_reward': 140, 'is_offbeat': False},
            {'name': 'Manali', 'description': 'Mountain resort town surrounded by snow-capped peaks.', 'location': 'Himachal Pradesh, India', 'latitude': 32.2396, 'longitude': 77.1887, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Dr. Lankapalli Bullayya College of Engineering', 'description': 'College', 'location': 'Visakhapatnam, India', 'latitude': 17.6869, 'longitude': 83.2185, 'category': 'cultural', 'image_url': 'https://i.ytimg.com/vi/mSDXQ9VN6bU/hq720.jpg?sqp=-oaymwEhCK4FEIIDSFryq4qpAxMIARUAAAAAGAElAADIQj0AgKJD&rs=AOn4CLBEizuXIaTbcs8zrq8q9Aa_fmroqQ', 'points_reward': 100, 'is_offbeat': False},
            
            # ASIA - Southeast
            {'name': 'Bali', 'description': 'Tropical island paradise with temples, beaches, and rice terraces.', 'location': 'Indonesia', 'latitude': -8.6705, 'longitude': 115.2126, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1537225228614-b4fad34a0b60?w=800', 'points_reward': 120, 'is_offbeat': False},
            {'name': 'Angkor Wat', 'description': 'Largest religious monument in the world, ancient Khmer temple complex.', 'location': 'Cambodia', 'latitude': 13.3667, 'longitude': 103.8667, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 150, 'is_offbeat': False},
            {'name': 'Phuket', 'description': 'Thailand\'s largest island with stunning beaches and nightlife.', 'location': 'Thailand', 'latitude': 7.8804, 'longitude': 98.3923, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Hanoi', 'description': 'Vibrant capital with ancient temples and bustling street markets.', 'location': 'Vietnam', 'latitude': 21.0285, 'longitude': 105.8542, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Ha Long Bay', 'description': 'UNESCO World Heritage site with limestone karsts and emerald waters.', 'location': 'Vietnam', 'latitude': 20.8054, 'longitude': 107.1839, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 140, 'is_offbeat': False},
            {'name': 'Bangkok', 'description': 'Bustling metropolis with ornate temples and vibrant street food.', 'location': 'Thailand', 'latitude': 13.7563, 'longitude': 100.5018, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Boracay', 'description': 'Stunning island with white sand beaches and water sports.', 'location': 'Philippines', 'latitude': 11.9673, 'longitude': 121.9247, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 120, 'is_offbeat': False},
            
            # ASIA - East
            {'name': 'Tokyo', 'description': 'Modern metropolis blending ancient temples with cutting-edge technology.', 'location': 'Japan', 'latitude': 35.6762, 'longitude': 139.6503, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Kyoto', 'description': 'Ancient capital with thousands of temples and traditional gardens.', 'location': 'Japan', 'latitude': 35.0116, 'longitude': 135.7681, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Great Wall of China', 'description': 'Iconic ancient wall stretching across northern China.', 'location': 'China', 'latitude': 40.4319, 'longitude': 116.5704, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 150, 'is_offbeat': False},
            {'name': 'Beijing', 'description': 'Capital city with imperial palaces, temples, and museums.', 'location': 'China', 'latitude': 39.9042, 'longitude': 116.4074, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Seoul', 'description': 'Dynamic Korean capital with palaces, temples, and modern attractions.', 'location': 'South Korea', 'latitude': 37.5665, 'longitude': 126.9780, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            
            # EUROPE - Western
            {'name': 'Paris', 'description': 'City of light with iconic landmarks like the Eiffel Tower.', 'location': 'France', 'latitude': 48.8566, 'longitude': 2.3522, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'London', 'description': 'Historic capital with Big Ben, Tower Bridge, and royal palaces.', 'location': 'United Kingdom', 'latitude': 51.5074, 'longitude': -0.1278, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Barcelona', 'description': 'Vibrant city with Gaudí\'s architecture and Mediterranean beaches.', 'location': 'Spain', 'latitude': 41.3851, 'longitude': 2.1734, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1562883676-8c6fbf063613?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Rome', 'description': 'Ancient capital with Colosseum, Vatican, and historic ruins.', 'location': 'Italy', 'latitude': 41.9028, 'longitude': 12.4964, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1552832860-cfde47f1835d?w=800', 'points_reward': 120, 'is_offbeat': False},
            {'name': 'Venice', 'description': 'Romantic city built on water with canals and historic bridges.', 'location': 'Italy', 'latitude': 45.4408, 'longitude': 12.3155, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1514565131-fce0801e5785?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Amsterdam', 'description': 'Canal-lined city with museums, galleries, and cycling culture.', 'location': 'Netherlands', 'latitude': 52.3676, 'longitude': 4.9041, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Madeira', 'description': 'Cristiano Ronaldo\'s hometown with stunning cliffs, gardens, and tropical landscapes.', 'location': 'Madeira, Portugal', 'latitude': 32.7607, 'longitude': -16.9595, 'category': 'island', 'image_url': 'https://www.travelandleisure.com/thmb/8yAnq6-DViRA_kPSVmZrkQtNHbg=/1500x0/filters:no_upscale():max_bytes(150000):strip_icc()/TAL-seixal-madeira-portugal-BESTEUROISLE1124-52832045e78e44a7b86ae984edb55b4f.jpg', 'points_reward': 200, 'is_offbeat': True},
            
            # EUROPE - Central & Eastern
            {'name': 'Prague', 'description': 'Medieval city with Charles Bridge and Prague Castle.', 'location': 'Czech Republic', 'latitude': 50.0755, 'longitude': 14.4378, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Budapest', 'description': 'Thermal baths, Danube views, and historic architecture.', 'location': 'Hungary', 'latitude': 47.4979, 'longitude': 19.0402, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Krakow', 'description': 'Historic city with medieval architecture and Jewish heritage.', 'location': 'Poland', 'latitude': 50.0647, 'longitude': 19.9450, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Vienna', 'description': 'Imperial capital with palaces, museums, and classical music.', 'location': 'Austria', 'latitude': 48.2082, 'longitude': 16.3738, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            
            # EUROPE - Northern
            {'name': 'Stockholm', 'description': 'Nordic capital built on 14 islands with modern and historic charm.', 'location': 'Sweden', 'latitude': 59.3293, 'longitude': 18.0686, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Copenhagen', 'description': 'Danish capital with colorful buildings and hygge lifestyle.', 'location': 'Denmark', 'latitude': 55.6761, 'longitude': 12.5683, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Reykjavik', 'description': 'Colorful capital with geysers, waterfalls, and Northern Lights.', 'location': 'Iceland', 'latitude': 64.1466, 'longitude': -21.9426, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 140, 'is_offbeat': False},
            
            # EUROPE - Southern
            {'name': 'Athens', 'description': 'Ancient capital with Acropolis and classical ruins.', 'location': 'Greece', 'latitude': 37.9838, 'longitude': 23.7275, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Santorini', 'description': 'Stunning Greek island with white buildings and blue domes.', 'location': 'Greece', 'latitude': 36.3932, 'longitude': 25.4615, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Lisbon', 'description': 'Hilly capital with historic tiles, pastéis de nata, and riverside views.', 'location': 'Portugal', 'latitude': 38.7223, 'longitude': -9.1393, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            
            # AMERICAS - North
            {'name': 'New York City', 'description': 'The city that never sleeps with iconic skyline and diverse culture.', 'location': 'USA', 'latitude': 40.7128, 'longitude': -74.0060, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Grand Canyon', 'description': 'Massive canyon carved by the Colorado River with stunning views.', 'location': 'Arizona, USA', 'latitude': 36.1069, 'longitude': -112.1129, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 140, 'is_offbeat': False},
            {'name': 'Niagara Falls', 'description': 'Powerful waterfalls on the border between USA and Canada.', 'location': 'Canada', 'latitude': 43.0896, 'longitude': -79.0849, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Los Angeles', 'description': 'City of angels with beaches, Hollywood, and entertainment.', 'location': 'USA', 'latitude': 34.0522, 'longitude': -118.2437, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            
            # AMERICAS - Central & South
            {'name': 'Machu Picchu', 'description': 'Ancient Incan citadel set high in the Andes Mountains.', 'location': 'Peru', 'latitude': -13.1631, 'longitude': -72.5450, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 150, 'is_offbeat': False},
            {'name': 'Rio de Janeiro', 'description': 'Vibrant city with Christ the Redeemer statue and Copacabana Beach.', 'location': 'Brazil', 'latitude': -22.9068, 'longitude': -43.1729, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 120, 'is_offbeat': False},
            {'name': 'Cancun', 'description': 'Caribbean resort destination with beaches and Mayan ruins.', 'location': 'Mexico', 'latitude': 21.1619, 'longitude': -86.8515, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 110, 'is_offbeat': False},
            {'name': 'Mexico City', 'description': 'Historic capital with ancient temples and colonial architecture.', 'location': 'Mexico', 'latitude': 19.4326, 'longitude': -99.1332, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 100, 'is_offbeat': False},
            {'name': 'Cartagena', 'description': 'Colorful colonial city with Caribbean charm and historic walls.', 'location': 'Colombia', 'latitude': 10.3910, 'longitude': -75.5140, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': True},
            
            # AFRICA
            {'name': 'Cairo', 'description': 'Ancient capital with pyramids, sphinx, and Egyptian museums.', 'location': 'Egypt', 'latitude': 30.0444, 'longitude': 31.2357, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'Serengeti', 'description': 'Vast wildlife reserve known for the great migration.', 'location': 'Tanzania', 'latitude': -2.3333, 'longitude': 34.8888, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 150, 'is_offbeat': False},
            {'name': 'Cape Town', 'description': 'Coastal city with Table Mountain and stunning beaches.', 'location': 'South Africa', 'latitude': -33.9249, 'longitude': 18.4241, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 120, 'is_offbeat': False},
            {'name': 'Marrakech', 'description': 'Moroccan city with medinas, palaces, and desert nearby.', 'location': 'Morocco', 'latitude': 31.6295, 'longitude': -8.0088, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 110, 'is_offbeat': False},
            
            # OCEANIA
            {'name': 'Sydney', 'description': 'Iconic Australian city with Opera House and Bondi Beach.', 'location': 'Australia', 'latitude': -33.8688, 'longitude': 151.2093, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 120, 'is_offbeat': False},
            {'name': 'Great Barrier Reef', 'description': 'World\'s largest coral reef system with incredible marine life.', 'location': 'Australia', 'latitude': -16.2859, 'longitude': 145.7781, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 150, 'is_offbeat': False},
            {'name': 'Fiji', 'description': 'Tropical island paradise with pristine beaches and coral reefs.', 'location': 'Fiji', 'latitude': -17.7134, 'longitude': 178.0650, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 130, 'is_offbeat': False},
            {'name': 'New Zealand', 'description': 'Land of adventure with mountains, fjords, and adventure sports.', 'location': 'New Zealand', 'latitude': -41.2865, 'longitude': 174.8860, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 140, 'is_offbeat': False},
        ]
        
        for dest_data in sample_destinations:
            destination = Destination(**dest_data)
            db.session.add(destination)
        
        # Add sample challenges
        challenges_data = [
            {'destination_id': 1, 'title': 'Visit Key Monastery', 'description': 'Take a photo at the iconic Key Monastery', 'points': 50, 'challenge_type': 'photo'},
            {'destination_id': 1, 'title': 'Reach Chandratal Lake', 'description': 'Trek to the beautiful moon lake', 'points': 100, 'challenge_type': 'activity'},
            {'destination_id': 2, 'title': 'Explore Virupaksha Temple', 'description': 'Visit the ancient temple complex', 'points': 50, 'challenge_type': 'checkin'},
            {'destination_id': 3, 'title': 'Attend Ziro Music Festival', 'description': 'Experience local culture and music', 'points': 80, 'challenge_type': 'activity'},
        ]
        
        for challenge_data in challenges_data:
            challenge = Challenge(**challenge_data)
            db.session.add(challenge)
        
        # Add sample achievements
        achievements_data = [
            {'name': 'First Steps', 'description': 'Complete your first destination visit', 'icon': 'trophy', 'points_required': 0, 'badge_type': 'bronze'},
            {'name': 'Explorer', 'description': 'Visit 5 different destinations', 'icon': 'map', 'points_required': 500, 'badge_type': 'silver'},
            {'name': 'Adventurer', 'description': 'Visit 10 different destinations', 'icon': 'compass', 'points_required': 1000, 'badge_type': 'gold'},
            {'name': 'Offbeat Pioneer', 'description': 'Visit 5 offbeat locations', 'icon': 'star', 'points_required': 750, 'badge_type': 'gold'},
            {'name': 'Master Traveler', 'description': 'Reach level 10', 'icon': 'crown', 'points_required': 5000, 'badge_type': 'platinum'},
        ]
        
        for achievement_data in achievements_data:
            achievement = Achievement(**achievement_data)
            db.session.add(achievement)
        
        db.session.commit()
        print("Sample data initialized successfully!")

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        init_sample_data()
    app.run(debug=True, port=5003)
