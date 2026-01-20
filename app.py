# ...existing code...
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, current_app, send_from_directory, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import json
import random
import razorpay
from functools import wraps
from sqlalchemy import func, desc, or_
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
import logging
import requests
from PIL import Image
import io
import base64

from dotenv import load_dotenv
from flask_migrate import Migrate

# Load environment variables from .env if present (MUST be before importing verification_service)
load_dotenv()

from verification_service import comprehensive_verification
from rarity_scoring import calculate_rarity_score, calculate_points_reward, get_all_destinations_metrics

app = Flask(__name__)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gamified_tourism.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['TEMPLATES_AUTO_RELOAD'] = True  # Auto-reload templates in development
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'my_super_secret_jwt_key')
app.config['RAZORPAY_KEY_ID'] = os.environ.get('RAZORPAY_KEY_ID')
app.config['RAZORPAY_KEY_SECRET'] = os.environ.get('RAZORPAY_KEY_SECRET')

# Email configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', '587'))
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME')  # Use username as default sender

# Create upload folder if it doesn't exist (after app is defined)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def _get_mock_transport_data(travel_date, destination=None, origin_city=None):
    origin_city = (origin_city or 'Mumbai').strip() or 'Mumbai'
    origin_code = origin_city.split()[0][:3].upper() if origin_city else 'BOM'
    if destination:
        dest_city = destination.name
        dest_location = destination.location
        # Try to extract city/airport code from location string
        dest_code = dest_city.split()[0][:3].upper() if dest_city else 'XXX'
    else:
        dest_city = 'Goa'
        dest_location = 'Goa, India'
        dest_code = 'GOI'

    route_code = f'{origin_code}-{dest_code}'
    
    # Get day of week for dynamic pricing and scheduling
    day_of_week = _travel_date_to_day_of_week(travel_date) if travel_date else 'monday'
    is_weekend = day_of_week in ['friday', 'saturday', 'sunday']
    
    # Base price multiplier based on destination popularity and weekend
    base_price_multiplier = 1.2 if is_weekend else 1.0
    if destination and hasattr(destination, 'popularity_score'):
        base_price_multiplier *= (1 + (destination.popularity_score or 0) * 0.1)

    # Generate flight options for different times of day
    flight_options = [
        # Morning Flights
        {
            'id': f'flt-{route_code}-101',
            'airline': 'IndiGo',
            'flightNumber': f'6E-{random.randint(100, 999)}',
            'departure': {'time': '06:30', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '08:30', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 0m',
            'price': int(4500 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Meal', 'Cabin Baggage', 'Check-in Baggage']
        },
        {
            'id': f'flt-{route_code}-102',
            'airline': 'Air India',
            'flightNumber': f'AI-{random.randint(100, 999)}',
            'departure': {'time': '09:15', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '11:30', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 15m',
            'price': int(5200 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Meal', 'Cabin Baggage', 'Check-in Baggage', 'Extra Legroom']
        },
        # Afternoon Flights
        {
            'id': f'flt-{route_code}-201',
            'airline': 'Vistara',
            'flightNumber': f'UK-{random.randint(100, 999)}',
            'departure': {'time': '12:45', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '14:45', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 0m',
            'price': int(4800 * base_price_multiplier),
            'stops': 1,
            'amenities': ['Cabin Baggage', 'Check-in Baggage', 'Snack']
        },
        {
            'id': f'flt-{route_code}-202',
            'airline': 'SpiceJet',
            'flightNumber': f'SG-{random.randint(100, 999)}',
            'departure': {'time': '15:30', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '17:45', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 15m',
            'price': int(4600 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Snack', 'Cabin Baggage']
        },
        # Evening Flights
        {
            'id': f'flt-{route_code}-301',
            'airline': 'AirAsia',
            'flightNumber': f'I5-{random.randint(100, 999)}',
            'departure': {'time': '18:15', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '20:30', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 15m',
            'price': int(4900 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Meal', 'Cabin Baggage']
        },
        # Night Flights
        {
            'id': f'flt-{route_code}-401',
            'airline': 'IndiGo',
            'flightNumber': f'6E-{random.randint(100, 999)}',
            'departure': {'time': '21:45', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '23:55', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 10m',
            'price': int(5100 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Snack', 'Cabin Baggage']
        },
        {
            'id': f'flt-{route_code}-402',
            'airline': 'Vistara',
            'flightNumber': f'UK-{random.randint(100, 999)}',
            'departure': {'time': '23:30', 'location': f'{origin_city} ({origin_code})'},
            'arrival': {'time': '01:45', 'location': f'{dest_city} ({dest_code})'},
            'duration': '2h 15m',
            'price': int(4700 * base_price_multiplier),
            'stops': 0,
            'amenities': ['Meal', 'Cabin Baggage', 'Check-in Baggage']
        }
    ]

    # Generate train options for different times of day
    train_options = [
        # Morning Trains
        {
            'id': f'trn-{route_code}-101',
            'name': 'Shatabdi Express',
            'number': f'120{random.randint(10, 99)}',
            'departure': {'time': '06:00', 'location': origin_city},
            'arrival': {'time': '12:00', 'location': dest_city},
            'duration': '6h 0m',
            'price': int(1800 * base_price_multiplier * 0.8),  # Trains are generally cheaper
            'type': 'CC',
            'amenities': ['Meal', 'WiFi', 'Charging Points'],
            'stops': 5
        },
        # Afternoon Trains
        {
            'id': f'trn-{route_code}-201',
            'name': 'Duronto Express',
            'number': f'122{random.randint(10, 99)}',
            'departure': {'time': '12:30', 'location': origin_city},
            'arrival': {'time': '20:30', 'location': dest_city},
            'duration': '8h 0m',
            'price': int(2100 * base_price_multiplier * 0.8),
            'type': '3A AC',
            'amenities': ['Food Included', 'Bedding', 'Charging Points'],
            'stops': 2
        },
        # Evening Trains
        {
            'id': f'trn-{route_code}-301',
            'name': 'Rajdhani Express',
            'number': f'129{random.randint(10, 99)}',
            'departure': {'time': '16:55', 'location': origin_city},
            'arrival': {'time': '08:30', 'location': dest_city},
            'duration': '15h 35m',
            'price': int(3500 * base_price_multiplier * 0.8),
            'type': '2A AC',
            'amenities': ['Food Included', 'Bedding', 'Charging Points', 'Pantry Car'],
            'stops': 3
        },
        # Night Trains
        {
            'id': f'trn-{route_code}-401',
            'name': 'Garib Rath',
            'number': f'229{random.randint(10, 99)}',
            'departure': {'time': '22:30', 'location': origin_city},
            'arrival': {'time': '07:15', 'location': dest_city},
            'duration': '8h 45m',
            'price': int(1200 * base_price_multiplier * 0.8),
            'type': '3A AC',
            'amenities': ['Charging Points', 'Pantry Car'],
            'stops': 8
        }
    ]

    # Generate bus options for different times of day
    bus_operators = ['Neeta Travels', 'SRS Travels', 'KPN Travels', 'VRL Travels', 'Orange Travels',
                    'Sahara Travels', 'Humsafar Travels', 'SRS SCANIA', 'Kallada Travels', 'Kaveri Travels']
    
    bus_options = [
        # Morning Buses
        {
            'id': f'bus-{route_code}-101',
            'operator': random.choice(bus_operators),
            'departure': {'time': '05:00', 'location': origin_city},
            'arrival': {'time': '15:00', 'location': dest_city},
            'duration': '10h 0m',
            'price': int(1200 * base_price_multiplier * 0.7),  # Buses are the cheapest
            'type': 'AC Sleeper',
            'amenities': ['AC', 'Water Bottle', 'Blanket', 'Charging Points'],
            'stops': 2
        },
        # Afternoon Buses
        {
            'id': f'bus-{route_code}-201',
            'operator': random.choice(bus_operators),
            'departure': {'time': '12:00', 'location': origin_city},
            'arrival': {'time': '22:00', 'location': dest_city},
            'duration': '10h 0m',
            'price': int(1100 * base_price_multiplier * 0.7),
            'type': 'Non-AC Seater',
            'amenities': ['Water Bottle'],
            'stops': 3
        },
        # Evening Buses
        {
            'id': f'bus-{route_code}-301',
            'operator': random.choice(bus_operators),
            'departure': {'time': '18:00', 'location': origin_city},
            'arrival': {'time': '04:00', 'location': dest_city},
            'duration': '10h 0m',
            'price': int(1300 * base_price_multiplier * 0.7),
            'type': 'AC Sleeper',
            'amenities': ['AC', 'Blanket', 'Charging Points'],
            'stops': 1
        },
        # Night Buses
        {
            'id': f'bus-{route_code}-401',
            'operator': random.choice(bus_operators),
            'departure': {'time': '22:30', 'location': origin_city},
            'arrival': {'time': '08:30', 'location': dest_city},
            'duration': '10h 0m',
            'price': int(1400 * base_price_multiplier * 0.7),
            'type': 'AC Sleeper (2+1)',
            'amenities': ['AC', 'Blanket', 'Charging Points', 'Snacks'],
            'stops': 0
        },
        # Additional bus options for more variety
        {
            'id': f'bus-{route_code}-501',
            'operator': random.choice(bus_operators),
            'departure': {'time': '20:00', 'location': origin_city},
            'arrival': {'time': '06:00', 'location': dest_city},
            'duration': '10h 0m',
            'price': int(1500 * base_price_multiplier * 0.7),
            'type': 'AC Sleeper (Luxury)',
            'amenities': ['AC', 'Blanket', 'Pillow', 'Charging Points', 'Dinner', 'Breakfast'],
            'stops': 0
        }
    ]

    mock_data = {
        'flight': flight_options,
        'train': train_options,
        'bus': bus_options
    }

    # Price adjustments are now handled in the individual option generation
    # This allows for more granular control over pricing

    return mock_data

def _get_razorpay_client():
    key_id = app.config.get('RAZORPAY_KEY_ID')
    key_secret = app.config.get('RAZORPAY_KEY_SECRET')
    if not key_id or not key_secret:
        return None
    return razorpay.Client(auth=(key_id, key_secret))

def _calculate_booking_amounts(booking):
    tax_amount = (booking.base_amount + booking.transport_amount) * 0.18
    total_amount = (booking.base_amount + booking.transport_amount + tax_amount) - booking.discount_applied
    total_amount = max(0, float(total_amount))

    booking.tax_amount = float(tax_amount)
    booking.total_amount = float(total_amount)
    return tax_amount, total_amount

    # ...existing code...



# (already created above)

# Import extensions
from extensions import db as extensions_db, login_manager as extensions_login_manager
from extensions import mail as extensions_mail
extensions_db.init_app(app)
extensions_login_manager.init_app(app)
extensions_mail.init_app(app)
extensions_login_manager.login_view = 'auth.login'

# Initialize OAuth in auth blueprint
from auth import init_oauth
init_oauth(app)

# Use the extensions db and login_manager
db = extensions_db
login_manager = extensions_login_manager

# Initialize Flask-Migrate
migrate = Migrate(app, db)

# Import models (they use extensions.db)
from models import User, Destination, Challenge, Visit, Achievement, UserAchievement, Booking, ChallengeSubmission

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


# Favicon route
@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path, 'static'),
                             'favicon.ico', mimetype='image/vnd.microsoft.icon')

# Route to serve uploaded files
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """Serve uploaded challenge submission images"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Register blueprints
from auth import auth_bp
app.register_blueprint(auth_bp, url_prefix='/auth')

# Redirect /user/<int:user_id> to the blueprint endpoint for user profile view
@app.route('/user/<int:user_id>')
def user_profile_redirect(user_id):
    return redirect(url_for('auth.view_user_profile', user_id=user_id))

# Routes
@app.route('/')
def index():
    # Get featured destinations, fall back to regular ones if none are featured
    featured_destinations = Destination.query.filter_by(is_featured=True).limit(6).all()
    if not featured_destinations:
        featured_destinations = Destination.query.order_by(Destination.id).limit(6).all()
    
    # Get upcoming events (mock data for now)
    upcoming_events = [
        {'name': 'Monsoon Trek', 'date': '2023-07-15', 'location': 'Western Ghats'},
        {'name': 'Heritage Walk', 'date': '2023-07-22', 'location': 'Old Delhi'},
        {'name': 'Beach Cleanup', 'date': '2023-08-05', 'location': 'Goa'}
    ]
    
    # Get top users for leaderboard preview
    top_users = User.query.order_by(User.points.desc()).limit(5).all()
    
    # Prepare user data for the template
    user_data = None
    if current_user.is_authenticated:
        # Check for pending rewards
        has_pending_rewards = any(booking.status == 'completed' and not booking.reward_claimed 
                                for booking in current_user.bookings)
        
        # Get user stats
        user_data = {
            'points': current_user.points,
            'level': current_user.level,
            'visits_count': Visit.query.filter_by(user_id=current_user.id).count(),
            'achievements_count': UserAchievement.query.filter_by(user_id=current_user.id).count()
        }
    else:
        has_pending_rewards = False
    
    # Get popular destinations (top 6 by number of visits, excluding featured ones)
    popular_destinations = db.session.query(
        Destination,
        db.func.count(Visit.id).label('visit_count')
    ).outerjoin(Visit)
    
    # If we have featured destinations, exclude them from popular
    if featured_destinations:
        featured_ids = [d.id for d in featured_destinations]
        popular_destinations = popular_destinations.filter(~Destination.id.in_(featured_ids))
    
    popular_destinations = popular_destinations.group_by(Destination.id)
    popular_destinations = popular_destinations.order_by(db.desc('visit_count')).limit(6).all()
    
    # Extract just the destination objects
    popular_destinations = [dest for dest, _ in popular_destinations] if popular_destinations else []
    
    # If we don't have enough popular destinations, add some more non-featured ones
    if len(popular_destinations) < 6:
        additional_needed = 6 - len(popular_destinations)
        additional_query = Destination.query
        
        if featured_destinations:
            featured_ids = [d.id for d in featured_destinations]
            additional_query = additional_query.filter(~Destination.id.in_(featured_ids))
        if popular_destinations:
            popular_ids = [d.id for d in popular_destinations]
            additional_query = additional_query.filter(~Destination.id.in_(popular_ids))
            
        additional_destinations = additional_query.limit(additional_needed).all()
        popular_destinations.extend(additional_destinations)
    
    return render_template('index.html', 
                         featured=featured_destinations,
                         popular=popular_destinations,
                         upcoming_events=upcoming_events,
                         top_users=top_users,
                         has_pending_rewards=has_pending_rewards,
                         user_data=user_data)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/help-center')
def help_center():
    return render_template('help_center.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/privacy-policy')
def privacy_policy():
    return render_template('privacy_policy.html')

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
    # Calculate rarity points for each destination
    all_dests = Destination.query.all()
    metrics = get_all_destinations_metrics(all_dests)
    rarity_destinations = []
    for d in destinations:
        rarity = calculate_rarity_score(d, metrics['all_visits_count'], metrics['all_ratings'])
        points = calculate_points_reward(d, rarity, base_points=100, max_points=500)
        rarity_destinations.append({
            'id': d.id,
            'name': d.name,
            'location': d.location,
            'category': d.category,
            'image_url': d.image_url,
            'rarity_points': points,
            'rarity_score': round(rarity, 3),
            'is_offbeat': d.is_offbeat
        })
    return render_template('explore.html', 
                         destinations=rarity_destinations,
                         category=category,
                         search_query=search_query)

@app.route('/destination/<int:destination_id>')
def destination_detail(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    challenges = Challenge.query.filter_by(destination_id=destination_id, is_active=True).all()
    
    user_visited = False
    completed_challenge_ids = set()
    if current_user.is_authenticated:
        user_visited = Visit.query.filter_by(
            user_id=current_user.id,
            destination_id=destination_id
        ).first() is not None
        
        # Get completed challenge IDs for this user
        completed_submissions = ChallengeSubmission.query.filter_by(
            user_id=current_user.id,
            verification_status='verified'
        ).all()
        completed_challenge_ids = {sub.challenge_id for sub in completed_submissions}
    
    # Calculate rarity points for this destination
    all_dests = Destination.query.all()
    metrics = get_all_destinations_metrics(all_dests)
    rarity = calculate_rarity_score(destination, metrics['all_visits_count'], metrics['all_ratings'])
    points = calculate_points_reward(destination, rarity, base_points=100, max_points=500)
    return render_template('destination.html',
                         destination=destination,
                         rarity_points=points,
                         rarity_score=round(rarity, 3),
                         challenges=challenges,
                         user_visited=user_visited,
                         completed_challenge_ids=completed_challenge_ids)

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
    
    # Calculate rarity score and points using algorithm
    all_destinations = Destination.query.all()
    metrics = get_all_destinations_metrics(all_destinations)
    
    rarity_score = calculate_rarity_score(
        destination,
        metrics['all_visits_count'],
        metrics['all_ratings'],
        user_distance=None  # Can be enhanced with user location later
    )
    
    # Convert rarity score to points (0-1 scale to 100-500 points)
    points_awarded = calculate_points_reward(destination, rarity_score, base_points=100, max_points=500)
    
    # Create visit record
    visit = Visit(
        user_id=current_user.id,
        destination_id=destination_id,
        points_earned=points_awarded,
        verified=True
    )
    db.session.add(visit)
    
    # Update user points and level
    current_user.points += points_awarded
    current_user.level = calculate_level(current_user.points)
    
    # Update destination popularity
    destination.popularity_score += 1
    
    db.session.commit()
    
    # Check for new achievements
    check_and_award_achievements(current_user)
    
    return jsonify({
        'success': True,
        'points_earned': points_awarded,
        'total_points': current_user.points,
        'level': current_user.level,
        'rarity_score': round(rarity_score, 3)
    })

@app.route('/register', methods=['GET', 'POST'])
def register():
    return redirect(url_for('auth.register'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    return redirect(url_for('auth.login'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/leaderboard')
def leaderboard():
    query = request.args.get('q', '').strip()
    if query:
        top_users = User.query.filter(
            (User.username.ilike(f'%{query}%')) | (User.email.ilike(f'%{query}%'))
        ).order_by(User.points.desc()).limit(50).all()
    else:
        top_users = User.query.order_by(User.points.desc()).limit(50).all()
    return render_template('leaderboard.html', users=top_users)

@app.route('/profile', methods=['GET', 'POST'])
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
                from werkzeug.utils import secure_filename
                import os
                filename = secure_filename(image.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
                os.makedirs(upload_folder, exist_ok=True)
                image_path = os.path.join(upload_folder, filename)
                image.save(image_path)
                user.profile_image = f'uploads/profiles/{filename}'
        from models import db
        db.session.commit()
        from flask import flash
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))
    user_visits = Visit.query.filter_by(user_id=user.id).order_by(Visit.visit_date.desc()).all()
    user_achievements = UserAchievement.query.filter_by(user_id=user.id).all()
    user_bookings = Booking.query.filter_by(user_id=user.id).order_by(Booking.booking_date.desc()).all()
    # Get completed challenges (verified submissions)
    completed_challenges = ChallengeSubmission.query.filter_by(
        user_id=user.id,
        verification_status='verified'
    ).order_by(ChallengeSubmission.verified_at.desc()).all()
    return render_template('profile.html',
                         user=user,
                         visits=user_visits,
                         achievements=user_achievements,
                         bookings=user_bookings,
                         completed_challenges=completed_challenges)

# Booking Routes
@app.route('/book/<int:destination_id>', methods=['GET'])
@login_required
def book_destination(destination_id):
    """Render the booking page with date selection"""
    destination = Destination.query.get_or_404(destination_id)
    default_transport = request.args.get('transport', '').strip().lower()
    if default_transport not in ['flight', 'train', 'bus']:
        default_transport = ''
    from_city = request.args.get('from_city', '').strip()
    return render_template('booking_date_select.html', destination=destination, default_transport=default_transport, from_city=from_city)

def _travel_date_to_day_of_week(travel_date):
    if not travel_date:
        return None

    if isinstance(travel_date, datetime):
        return travel_date.strftime('%A').lower()

    try:
        return datetime.strptime(travel_date, '%Y-%m-%d').strftime('%A').lower()
    except Exception:
        return None

@app.route('/book/<int:destination_id>/transport-options', methods=['GET'])
@login_required
def book_transport_options(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    travel_date = request.args.get('date')
    default_transport = request.args.get('transport', '').strip().lower()
    if default_transport not in ['flight', 'train', 'bus']:
        default_transport = ''
    from_city = request.args.get('from_city', '').strip()
    return render_template('booking.html', destination=destination, travel_date=travel_date, default_transport=default_transport, from_city=from_city)

@app.route('/book/transport-options', methods=['GET'])
@login_required
def get_transport_options():
    """Get transport options (flight, train, bus) for the booking"""
    transport_type = request.args.get('type', '').lower()
    travel_date = request.args.get('date')
    destination_id = request.args.get('destination_id')
    from_city = request.args.get('from_city', '').strip()
    
    # Validate required parameters
    if not transport_type or not travel_date or not destination_id:
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    # Get destination
    try:
        destination = Destination.query.get(int(destination_id))
        if not destination:
            return jsonify({'success': False, 'message': 'Destination not found'}), 404
    except (ValueError, Exception):
        return jsonify({'success': False, 'message': 'Invalid destination ID'}), 400
    
    # Get transport data
    mock_data = _get_mock_transport_data(travel_date, destination, from_city)
    
    # Filter by transport type if specified
    if transport_type not in mock_data:
        return jsonify({'success': False, 'message': 'Invalid transport type'}), 400
    
    # Get options for the requested transport type
    options = mock_data.get(transport_type, [])
    
    # Apply weekend pricing if needed
    day_of_week = _travel_date_to_day_of_week(travel_date)
    if day_of_week in ['friday', 'saturday', 'sunday']:
        for option in options:
            if 'price' in option:
                option['price'] = int(option['price'] * 1.2)
    
    return jsonify({
        'success': True,
        'options': options,
        'destination': destination.name,
        'from_city': from_city or 'Mumbai',
        'travel_date': travel_date
    })

@app.route('/api/bookings', methods=['POST'])
@login_required
def create_booking():
    data = request.get_json(silent=True) or {}

    try:
        destination_id = int(data.get('destination_id'))
    except Exception:
        return jsonify({'success': False, 'message': 'Invalid destination'}), 400

    destination = Destination.query.get_or_404(destination_id)

    transport_type = data.get('transport_type')
    transport_id = data.get('transport_id')
    travel_date = data.get('travel_date')
    num_people = int(data.get('num_people') or 1)
    use_points = bool(data.get('use_points'))
    from_city = (data.get('from_city') or '').strip()

    if transport_type not in ['flight', 'train', 'bus']:
        return jsonify({'success': False, 'message': 'Invalid transport type'}), 400

    if not travel_date:
        return jsonify({'success': False, 'message': 'Travel date is required'}), 400

    if num_people < 1 or num_people > 10:
        return jsonify({'success': False, 'message': 'Invalid number of people'}), 400

    all_options = _get_mock_transport_data(travel_date, destination, from_city)
    selected_option = None
    for option in all_options.get(transport_type, []):
        if option.get('id') == transport_id:
            selected_option = option
            break

    if not selected_option:
        return jsonify({'success': False, 'message': 'Selected transport option not found'}), 400

    base_price_per_person = (destination.points_reward or 100) * 10
    base_amount = float(base_price_per_person * num_people)
    transport_amount = float((selected_option.get('price') or 0) * num_people)

    subtotal = base_amount + transport_amount
    max_discount = subtotal * 0.30

    points_used = 0
    discount_amount = 0.0
    if use_points and current_user.points > 0:
        max_points = (current_user.points // 100) * 100
        max_discount_from_points = max_points * 0.5
        discount_amount = min(max_discount, max_discount_from_points)
        points_used = int((discount_amount / 0.5) // 100 * 100)
        discount_amount = float(points_used * 0.5)

    booking = Booking(
        user_id=current_user.id,
        destination_id=destination.id,
        transport_type=transport_type,
        travel_date=datetime.strptime(travel_date, '%Y-%m-%d'),
        transport_details=json.dumps(selected_option),
        num_people=num_people,
        base_amount=base_amount,
        transport_amount=transport_amount,
        discount_applied=discount_amount,
        points_used=points_used,
        status='pending_payment',
        payment_status='pending'
    )

    db.session.add(booking)
    db.session.commit()

    return jsonify({
        'success': True,
        'payment_url': url_for('payment', booking_id=booking.id)
    })

@app.route('/payment/<int:booking_id>', methods=['GET'])
@login_required
def payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        return redirect(url_for('index'))

    if booking.payment_status == 'completed':
        return redirect(url_for('profile'))

    destination = booking.destination
    tax_amount, total_amount = _calculate_booking_amounts(booking)

    client = _get_razorpay_client()
    razorpay_enabled = client is not None
    razorpay_order_id = None
    razorpay_amount = None
    razorpay_currency = 'INR'

    if razorpay_enabled:
        razorpay_amount = int(round(total_amount * 100))

        if booking.razorpay_order_id and booking.payment_status != 'completed':
            razorpay_order_id = booking.razorpay_order_id
        else:
            order = client.order.create({
                'amount': razorpay_amount,
                'currency': razorpay_currency,
                'receipt': f'booking_{booking.id}',
                'payment_capture': 1
            })
            razorpay_order_id = order.get('id')
            booking.razorpay_order_id = razorpay_order_id

    db.session.commit()

    return render_template(
        'payment.html',
        booking=booking,
        destination=destination,
        tax_amount=tax_amount,
        total_amount=total_amount,
        razorpay_enabled=razorpay_enabled,
        razorpay_key_id=app.config.get('RAZORPAY_KEY_ID'),
        razorpay_order_id=razorpay_order_id,
        razorpay_amount=razorpay_amount,
        razorpay_currency=razorpay_currency
    )

@app.route('/payment/verify', methods=['POST'])
@login_required
def verify_payment():
    data = request.get_json(silent=True) or {}

    booking_id = data.get('booking_id')
    razorpay_order_id = data.get('razorpay_order_id')
    razorpay_payment_id = data.get('razorpay_payment_id')
    razorpay_signature = data.get('razorpay_signature')

    if not booking_id or not razorpay_order_id or not razorpay_payment_id or not razorpay_signature:
        return jsonify({'success': False, 'message': 'Missing payment details'}), 400

    booking = Booking.query.get_or_404(int(booking_id))
    if booking.user_id != current_user.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    if booking.payment_status == 'completed':
        return jsonify({'success': True, 'redirect_url': url_for('profile')})

    client = _get_razorpay_client()
    if not client:
        return jsonify({'success': False, 'message': 'Razorpay is not configured on the server'}), 500

    if booking.razorpay_order_id and booking.razorpay_order_id != razorpay_order_id:
        return jsonify({'success': False, 'message': 'Order mismatch'}), 400

    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })
    except Exception:
        return jsonify({'success': False, 'message': 'Payment verification failed'}), 400

    _calculate_booking_amounts(booking)

    if booking.points_used > 0:
        current_user.points = max(0, current_user.points - booking.points_used)

    all_destinations = Destination.query.all()
    metrics = get_all_destinations_metrics(all_destinations)
    rarity_score = calculate_rarity_score(
        booking.destination,
        metrics['all_visits_count'],
        metrics['all_ratings'],
        user_distance=None
    )
    base_points = calculate_points_reward(booking.destination, rarity_score, base_points=50, max_points=300)
    points_earned = int(base_points * booking.num_people * 0.8)

    booking.points_earned = points_earned
    current_user.points += points_earned

    booking.payment_status = 'completed'
    booking.status = 'confirmed'
    booking.payment_date = datetime.utcnow()
    booking.razorpay_order_id = razorpay_order_id
    booking.razorpay_payment_id = razorpay_payment_id
    booking.razorpay_signature = razorpay_signature

    db.session.commit()

    return jsonify({'success': True, 'redirect_url': url_for('booking_confirmation', booking_id=booking.id)})

@app.route('/booking/confirmation/<int:booking_id>')
@login_required
def booking_confirmation(booking_id):
    """Display booking confirmation page after successful payment"""
    booking = Booking.query.get_or_404(booking_id)
    
    # Verify booking belongs to current user
    if booking.user_id != current_user.id:
        flash('Unauthorized access', 'error')
        return redirect(url_for('index'))
    
    # Calculate amounts
    tax_amount, total_amount = _calculate_booking_amounts(booking)
    
    return render_template('booking_confirmation.html', 
                         booking=booking,
                         tax_amount=tax_amount,
                         total_amount=total_amount)

@app.route('/payment/success/<int:booking_id>', methods=['POST'])
@login_required
def payment_success(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        return redirect(url_for('index'))

    if booking.payment_status == 'completed':
        return redirect(url_for('profile'))

    if booking.points_used > 0:
        current_user.points = max(0, current_user.points - booking.points_used)

    points_earned_per_person = int((booking.destination.points_reward or 0) * 0.5)
    
    # Apply rarity scoring to booking points
    all_destinations = Destination.query.all()
    metrics = get_all_destinations_metrics(all_destinations)
    
    rarity_score = calculate_rarity_score(
        booking.destination,
        metrics['all_visits_count'],
        metrics['all_ratings'],
        user_distance=None
    )
    
    # Enhanced points based on rarity and number of people
    base_points = calculate_points_reward(booking.destination, rarity_score, base_points=50, max_points=300)
    points_earned = int(base_points * booking.num_people * 0.8)  # 80% of per-person rarity score
    
    booking.points_earned = points_earned
    current_user.points += points_earned

    booking.payment_status = 'completed'
    booking.status = 'confirmed'
    db.session.commit()

    flash('Payment successful! Your booking is confirmed.', 'success')
    return redirect(url_for('profile'))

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
    
    # Calculate rarity scores for display
    all_dests = Destination.query.all()
    metrics = get_all_destinations_metrics(all_dests)
    
    result = []
    for d in destinations:
        rarity = calculate_rarity_score(d, metrics['all_visits_count'], metrics['all_ratings'])
        points = calculate_points_reward(d, rarity, base_points=100, max_points=500)
        result.append({
            'id': d.id,
            'name': d.name,
            'location': d.location,
            'category': d.category,
            'image_url': d.image_url,
            'points_reward': points,  # Now showing dynamic rarity points
            'rarity_score': round(rarity, 3),
            'is_offbeat': d.is_offbeat
        })
    
    return jsonify(result)

@app.route('/api/destinations/<int:destination_id>')
def api_destination(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    
    # Calculate rarity score for display
    all_dests = Destination.query.all()
    metrics = get_all_destinations_metrics(all_dests)
    rarity = calculate_rarity_score(destination, metrics['all_visits_count'], metrics['all_ratings'])
    points = calculate_points_reward(destination, rarity, base_points=100, max_points=500)
    
    return jsonify({
        'id': destination.id,
        'name': destination.name,
        'description': destination.description,
        'location': destination.location,
        'latitude': destination.latitude,
        'longitude': destination.longitude,
        'category': destination.category,
        'image_url': destination.image_url,
        'points_reward': points,  # Now showing dynamic rarity points
        'rarity_score': round(rarity, 3),
        'rating_avg': destination.rating_avg,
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

@app.route('/admin/destinations/coords')
@login_required
def admin_dest_coords():
    if not current_user.is_admin:
        return "Access denied", 403
    from models import Destination
    destinations = Destination.query.all()
    coords = [
        {
            'id': d.id,
            'name': d.name,
            'latitude': d.latitude,
            'longitude': d.longitude
        } for d in destinations
    ]
    return jsonify(coords)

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
            # Provide more detailed error message
            image_verification = verification_result.get('image_verification', {})
            geo_verification = verification_result.get('geolocation_verification', {})
            
            error_parts = []
            if not image_verification.get('verified', False):
                confidence = image_verification.get('confidence_score', 0)
                error_parts.append(f"Image verification failed (confidence: {confidence}%)")
            if not geo_verification.get('verified', False):
                distance = geo_verification.get('distance_km', 'unknown')
                error_parts.append(f"Location verification failed (distance: {distance}km)")
            
            error_msg = '✗ Challenge verification failed. ' + '. '.join(error_parts) if error_parts else '✗ Challenge verification failed. Please try again with a better photo and location.'
            flash(error_msg, 'error')
        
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
            email='subbumanyam0407@gmail.com',
            password_hash=generate_password_hash('admin123', method='sha256'),
            is_admin=True,
            is_verified=True,  # Allow admin login without email verification
            points=0,
            level=1
        )
        db.session.add(admin_user)
        db.session.commit()
        print("Admin user created successfully!")
    
    if Destination.query.count() == 0:
        sample_destinations = [
            # ASIA - India
            {'name': 'Spiti Valley', 'description': 'A cold desert mountain valley located high in the Himalayas. Experience pristine landscapes and ancient monasteries.', 'location': 'Himachal Pradesh, India', 'latitude': 32.2432, 'longitude': 78.0414, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?w=800', 'points_reward': 200, 'is_offbeat': True, 'rating_avg': 3.2},
            {'name': 'Hampi', 'description': 'Ancient village with magnificent ruins, temples, and boulder-strewn landscapes.', 'location': 'Karnataka, India', 'latitude': 15.3350, 'longitude': 76.4600, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1609920658906-8223bd289001?w=800', 'points_reward': 150, 'is_offbeat': True, 'rating_avg': 3.8},
            {'name': 'Ziro Valley', 'description': 'Picturesque valley known for rice fields and Apatani tribal culture.', 'location': 'Arunachal Pradesh, India', 'latitude': 27.5450, 'longitude': 93.8300, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 180, 'is_offbeat': True, 'rating_avg': 3.5},
            {'name': 'Gokarna', 'description': 'Serene beach town with pristine beaches and spiritual vibes.', 'location': 'Karnataka, India', 'latitude': 14.5426, 'longitude': 74.3190, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 120, 'is_offbeat': True, 'rating_avg': 3.9},
            {'name': 'Tawang', 'description': 'Beautiful monastery town nestled in the Eastern Himalayas.', 'location': 'Arunachal Pradesh, India', 'latitude': 27.5860, 'longitude': 91.8570, 'category': 'cultural', 'image_url': 'https://easternroutes.com/wp-content/uploads/2017/12/Sela_Pass_Gate-Tawang-Arunachal_Pradesh.jpg', 'points_reward': 190, 'is_offbeat': True, 'rating_avg': 3.3},
            {'name': 'Khajjiar', 'description': 'Mini Switzerland of India with lush meadows and dense forests.', 'location': 'Himachal Pradesh, India', 'latitude': 32.5500, 'longitude': 76.0500, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': True, 'rating_avg': 3.6},
            {'name': 'Taj Mahal', 'description': 'Iconic white marble mausoleum and symbol of eternal love.', 'location': 'Agra, India', 'latitude': 27.1751, 'longitude': 78.0421, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1564507592333-c60657eea523?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.8},
            {'name': 'Jaipur', 'description': 'The Pink City with magnificent palaces and forts.', 'location': 'Rajasthan, India', 'latitude': 26.9124, 'longitude': 75.7873, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1599661046289-e31897846e41?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.5},
            {'name': 'Kerala Backwaters', 'description': 'Serene network of lagoons and lakes with houseboat cruises.', 'location': 'Kerala, India', 'latitude': 9.2827, 'longitude': 76.2752, 'category': 'nature', 'image_url': '/static/uploads/destinations/kerala_backwaters.jpg', 'points_reward': 140, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Manali', 'description': 'Mountain resort town surrounded by snow-capped peaks.', 'location': 'Himachal Pradesh, India', 'latitude': 32.2396, 'longitude': 77.1887, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.3},
            {'name': 'Dr. Lankapalli Bullayya College of Engineering', 'description': 'College', 'location': 'Visakhapatnam, India', 'latitude': 17.731478, 'longitude': 83.31295740492523, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1523580494863-6f3031224c94?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 3.0},
            
            # ASIA - Southeast
            {'name': 'Bali', 'description': 'Tropical island paradise with temples, beaches, and rice terraces.', 'location': 'Indonesia', 'latitude': -8.6705, 'longitude': 115.2126, 'category': 'beach', 'image_url': '/static/uploads/destinations/bali.jpg', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.6},
            {'name': 'Angkor Wat', 'description': 'Largest religious monument in the world, ancient Khmer temple complex.', 'location': 'Cambodia', 'latitude': 13.3667, 'longitude': 103.8667, 'category': 'cultural', 'image_url': '/static/uploads/destinations/angkor_wat.jpg', 'points_reward': 150, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Phuket', 'description': 'Thailand\'s largest island with stunning beaches and nightlife.', 'location': 'Thailand', 'latitude': 7.8804, 'longitude': 98.3923, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.2},
            {'name': 'Hanoi', 'description': 'Vibrant capital with ancient temples and bustling street markets.', 'location': 'Vietnam', 'latitude': 21.0285, 'longitude': 105.8542, 'category': 'cultural', 'image_url': '/static/uploads/destinations/hanoi.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.0},
            {'name': 'Ha Long Bay', 'description': 'UNESCO World Heritage site with limestone karsts and emerald waters.', 'location': 'Vietnam', 'latitude': 20.8054, 'longitude': 107.1839, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1511884642898-4c92249e20b6?w=800', 'points_reward': 140, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Bangkok', 'description': 'Bustling metropolis with ornate temples and vibrant street food.', 'location': 'Thailand', 'latitude': 13.7563, 'longitude': 100.5018, 'category': 'cultural', 'image_url': '/static/uploads/destinations/bangkok.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.1},
            {'name': 'Boracay', 'description': 'Stunning island with white sand beaches and water sports.', 'location': 'Philippines', 'latitude': 11.9673, 'longitude': 121.9247, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.5},
            
            # ASIA - East
            {'name': 'Tokyo', 'description': 'Modern metropolis blending ancient temples with cutting-edge technology.', 'location': 'Japan', 'latitude': 35.6762, 'longitude': 139.6503, 'category': 'cultural', 'image_url': '/static/uploads/destinations/tokyo.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.6},
            {'name': 'Kyoto', 'description': 'Ancient capital with thousands of temples and traditional gardens.', 'location': 'Japan', 'latitude': 35.0116, 'longitude': 135.7681, 'category': 'cultural', 'image_url': '/static/uploads/destinations/kyoto.jpg', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Great Wall of China', 'description': 'Iconic ancient wall stretching across northern China.', 'location': 'China', 'latitude': 40.4319, 'longitude': 116.5704, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1508804185872-d7badad00f7d?w=800', 'points_reward': 150, 'is_offbeat': False, 'rating_avg': 4.8},
            {'name': 'Beijing', 'description': 'Capital city with imperial palaces, temples, and museums.', 'location': 'China', 'latitude': 39.9042, 'longitude': 116.4074, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Seoul', 'description': 'Dynamic Korean capital with palaces, temples, and modern attractions.', 'location': 'South Korea', 'latitude': 37.5665, 'longitude': 126.9780, 'category': 'cultural', 'image_url': '/static/uploads/destinations/seoul.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.3},
            
            # EUROPE - Western
            {'name': 'Paris', 'description': 'City of light with iconic landmarks like the Eiffel Tower.', 'location': 'France', 'latitude': 48.8566, 'longitude': 2.3522, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.5},
            {'name': 'London', 'description': 'Historic capital with Big Ben, Tower Bridge, and royal palaces.', 'location': 'United Kingdom', 'latitude': 51.5074, 'longitude': -0.1278, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Barcelona', 'description': 'Vibrant city with Gaudí\'s architecture and Mediterranean beaches.', 'location': 'Spain', 'latitude': 41.3851, 'longitude': 2.1734, 'category': 'cultural', 'image_url': '/static/uploads/destinations/barcelona.jpg', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Rome', 'description': 'Ancient capital with Colosseum, Vatican, and historic ruins.', 'location': 'Italy', 'latitude': 41.9028, 'longitude': 12.4964, 'category': 'cultural', 'image_url': '/static/uploads/destinations/rome.jpg', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Venice', 'description': 'Romantic city built on water with canals and historic bridges.', 'location': 'Italy', 'latitude': 45.4408, 'longitude': 12.3155, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1514565131-fce0801e5785?w=800', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.6},
            {'name': 'Amsterdam', 'description': 'Canal-lined city with museums, galleries, and cycling culture.', 'location': 'Netherlands', 'latitude': 52.3676, 'longitude': 4.9041, 'category': 'cultural', 'image_url': '/static/uploads/destinations/amsterdam.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.3},
            {'name': 'Madeira', 'description': 'Cristiano Ronaldo\'s hometown with stunning cliffs, gardens, and tropical landscapes.', 'location': 'Madeira, Portugal', 'latitude': 32.7607, 'longitude': -16.9595, 'category': 'island', 'image_url': 'https://www.google.com/url?sa=t&source=web&rct=j&url=https%3A%2F%2Fwww.travelandleisure.com%2Fmadeira-portugal-is-europes-leading-island-destination-for-2024-8739098&ved=0CBUQjRxqFwoTCPD4p7L8zpEDFQAAAAAdAAAAABAI&opi=89978449', 'points_reward': 200, 'is_offbeat': True, 'rating_avg': 4.2},
            
            # EUROPE - Central & Eastern
            {'name': 'Prague', 'description': 'Medieval city with Charles Bridge and Prague Castle.', 'location': 'Czech Republic', 'latitude': 50.0755, 'longitude': 14.4378, 'category': 'cultural', 'image_url': '/static/uploads/destinations/prague.jpg', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.5},
            {'name': 'Budapest', 'description': 'Thermal baths, Danube views, and historic architecture.', 'location': 'Hungary', 'latitude': 47.4979, 'longitude': 19.0402, 'category': 'cultural', 'image_url': '/static/uploads/destinations/budapest.jpg', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Krakow', 'description': 'Historic city with medieval architecture and Jewish heritage.', 'location': 'Poland', 'latitude': 50.0647, 'longitude': 19.9450, 'category': 'cultural', 'image_url': '/static/uploads/destinations/krakow.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.3},
            {'name': 'Vienna', 'description': 'Imperial capital with palaces, museums, and classical music.', 'location': 'Austria', 'latitude': 48.2082, 'longitude': 16.3738, 'category': 'cultural', 'image_url': '/static/uploads/destinations/vienna.jpg', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.4},
            
            # EUROPE - Northern
            {'name': 'Stockholm', 'description': 'Nordic capital built on 14 islands with modern and historic charm.', 'location': 'Sweden', 'latitude': 59.3293, 'longitude': 18.0686, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.2},
            {'name': 'Copenhagen', 'description': 'Danish capital with colorful buildings and hygge lifestyle.', 'location': 'Denmark', 'latitude': 55.6761, 'longitude': 12.5683, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.1},
            {'name': 'Reykjavik', 'description': 'Colorful capital with geysers, waterfalls, and Northern Lights.', 'location': 'Iceland', 'latitude': 64.1466, 'longitude': -21.9426, 'category': 'nature', 'image_url': '/static/uploads/destinations/reykjavik.jpg', 'points_reward': 140, 'is_offbeat': False, 'rating_avg': 4.6},
            
            # EUROPE - Southern
            {'name': 'Athens', 'description': 'Ancient capital with Acropolis and classical ruins.', 'location': 'Greece', 'latitude': 37.9838, 'longitude': 23.7275, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1483389127117-b6a2102724ae?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.1},
            {'name': 'Santorini', 'description': 'Stunning Greek island with white buildings and blue domes.', 'location': 'Greece', 'latitude': 36.3932, 'longitude': 25.4615, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?w=800', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.6},
            {'name': 'Lisbon', 'description': 'Hilly capital with historic tiles, pastéis de nata, and riverside views.', 'location': 'Portugal', 'latitude': 38.7223, 'longitude': -9.1393, 'category': 'cultural', 'image_url': '/static/uploads/destinations/lisbon.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.2},
            
            # AMERICAS - North
            {'name': 'New York City', 'description': 'The city that never sleeps with iconic skyline and diverse culture.', 'location': 'USA', 'latitude': 40.7128, 'longitude': -74.0060, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.3},
            {'name': 'Grand Canyon', 'description': 'Massive canyon carved by the Colorado River with stunning views.', 'location': 'Arizona, USA', 'latitude': 36.1069, 'longitude': -112.1129, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1474044159687-1ee9f3a51722?w=800', 'points_reward': 140, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Niagara Falls', 'description': 'Powerful waterfalls on the border between USA and Canada.', 'location': 'Canada', 'latitude': 43.0896, 'longitude': -79.0849, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.5},
            {'name': 'Los Angeles', 'description': 'City of angels with beaches, Hollywood, and entertainment.', 'location': 'USA', 'latitude': 34.0522, 'longitude': -118.2437, 'category': 'cultural', 'image_url': '/static/uploads/destinations/los_angeles.jpg', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.0},
            
            # AMERICAS - Central & South
            {'name': 'Machu Picchu', 'description': 'Ancient Incan citadel set high in the Andes Mountains.', 'location': 'Peru', 'latitude': -13.1631, 'longitude': -72.5450, 'category': 'cultural', 'image_url': '/static/uploads/destinations/machu_picchu.jpg', 'points_reward': 150, 'is_offbeat': False, 'rating_avg': 4.8},
            {'name': 'Rio de Janeiro', 'description': 'Vibrant city with Christ the Redeemer statue and Copacabana Beach.', 'location': 'Brazil', 'latitude': -22.9068, 'longitude': -43.1729, 'category': 'beach', 'image_url': '/static/uploads/destinations/rio_de_janeiro.jpg', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.2},
            {'name': 'Cancun', 'description': 'Caribbean resort destination with beaches and Mayan ruins.', 'location': 'Mexico', 'latitude': 21.1619, 'longitude': -86.8515, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 3.9},
            {'name': 'Mexico City', 'description': 'Historic capital with ancient temples and colonial architecture.', 'location': 'Mexico', 'latitude': 19.4326, 'longitude': -99.1332, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1518895949257-7621c3c786d7?w=800', 'points_reward': 100, 'is_offbeat': False, 'rating_avg': 4.1},
            {'name': 'Cartagena', 'description': 'Colorful colonial city with Caribbean charm and historic walls.', 'location': 'Colombia', 'latitude': 10.3910, 'longitude': -75.5140, 'category': 'cultural', 'image_url': '/static/uploads/destinations/cartagena.jpg', 'points_reward': 110, 'is_offbeat': True, 'rating_avg': 4.3},
            
            # AFRICA
            {'name': 'Cairo', 'description': 'Ancient capital with pyramids, sphinx, and Egyptian museums.', 'location': 'Egypt', 'latitude': 30.0444, 'longitude': 31.2357, 'category': 'cultural', 'image_url': '/static/uploads/destinations/cairo.jpg', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 3.9},
            {'name': 'Serengeti', 'description': 'Vast wildlife reserve known for the great migration.', 'location': 'Tanzania', 'latitude': -2.3333, 'longitude': 34.8888, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1547471080-7cc2caa01a7e?w=800', 'points_reward': 150, 'is_offbeat': False, 'rating_avg': 4.7},
            {'name': 'Cape Town', 'description': 'Coastal city with Table Mountain and stunning beaches.', 'location': 'South Africa', 'latitude': -33.9249, 'longitude': 18.4241, 'category': 'beach', 'image_url': '/static/uploads/destinations/cape_town.jpg', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.5},
            {'name': 'Marrakech', 'description': 'Moroccan city with medinas, palaces, and desert nearby.', 'location': 'Morocco', 'latitude': 31.6295, 'longitude': -8.0088, 'category': 'cultural', 'image_url': 'https://images.unsplash.com/photo-1488646953014-85cb44e25828?w=800', 'points_reward': 110, 'is_offbeat': False, 'rating_avg': 4.2},
            
            # OCEANIA
            {'name': 'Sydney', 'description': 'Iconic Australian city with Opera House and Bondi Beach.', 'location': 'Australia', 'latitude': -33.8688, 'longitude': 151.2093, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800', 'points_reward': 120, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'Great Barrier Reef', 'description': 'World\'s largest coral reef system with incredible marine life.', 'location': 'Australia', 'latitude': -16.2859, 'longitude': 145.7781, 'category': 'nature', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 150, 'is_offbeat': False, 'rating_avg': 4.8},
            {'name': 'Fiji', 'description': 'Tropical island paradise with pristine beaches and coral reefs.', 'location': 'Fiji', 'latitude': -17.7134, 'longitude': 178.0650, 'category': 'beach', 'image_url': 'https://images.unsplash.com/photo-1559827260-dc66d52bef19?w=800', 'points_reward': 130, 'is_offbeat': False, 'rating_avg': 4.4},
            {'name': 'New Zealand', 'description': 'Land of adventure with mountains, fjords, and adventure sports.', 'location': 'New Zealand', 'latitude': -41.2865, 'longitude': 174.8860, 'category': 'adventure', 'image_url': 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?w=800', 'points_reward': 140, 'is_offbeat': False, 'rating_avg': 4.7},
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
    import os
    port = int(os.environ.get('FLASK_PORT', 5003))
    debug_flag = bool(int(os.environ.get('FLASK_DEBUG', '1')))
    app.run(debug=debug_flag, port=port)
