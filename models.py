from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from extensions import db
import json

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    is_admin = db.Column(db.Boolean, default=False)
    is_verified = db.Column(db.Boolean, default=False)
    verification_token = db.Column(db.String(120), unique=True, nullable=True)
    verification_token_expiry = db.Column(db.DateTime, nullable=True)
    otp_code = db.Column(db.String(6), nullable=True)
    otp_expiry = db.Column(db.DateTime, nullable=True)
    otp_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    profile_image = db.Column(db.String(256), nullable=True)  # Path to profile image
    bio = db.Column(db.String(300), nullable=True)  # User bio
    visits = db.relationship('Visit', backref='user', lazy=True)
    achievements = db.relationship('UserAchievement', backref='user', lazy=True)
    bookings = db.relationship('Booking', back_populates='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Destination(db.Model):
    __tablename__ = 'destination'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    category = db.Column(db.String(50))
    image_url = db.Column(db.String(500))
    popularity_score = db.Column(db.Integer, default=0)
    points_reward = db.Column(db.Integer, default=100)
    rating_avg = db.Column(db.Float, default=3.5)  # Average user rating (0-5)
    is_offbeat = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    base_price = db.Column(db.Float, default=0.0)
    rarity = db.Column(db.Integer, default=1)
    min_duration = db.Column(db.Integer, default=1)
    max_people = db.Column(db.Integer, default=4)
    is_active = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=False)
    challenges = db.relationship('Challenge', backref='destination', lazy=True)
    visits = db.relationship('Visit', backref='destination', lazy=True)
    bookings = db.relationship('Booking', back_populates='destination', lazy=True)
    
    def calculate_price(self, num_people=1, duration=1):
        return self.base_price * num_people * duration

class Challenge(db.Model):
    __tablename__ = 'challenge'
    
    id = db.Column(db.Integer, primary_key=True)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    points = db.Column(db.Integer, default=50)
    challenge_type = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Visit(db.Model):
    __tablename__ = 'visit'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    visit_date = db.Column(db.DateTime, default=datetime.utcnow)
    points_earned = db.Column(db.Integer, default=0)
    verified = db.Column(db.Boolean, default=False)

class Achievement(db.Model):
    __tablename__ = 'achievement'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(100))
    points_required = db.Column(db.Integer)
    badge_type = db.Column(db.String(50))

class UserAchievement(db.Model):
    __tablename__ = 'user_achievement'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievement.id'), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)
    achievement = db.relationship('Achievement')

class Booking(db.Model):
    __tablename__ = 'booking'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    booking_reference = db.Column(db.String(50), unique=True, nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    travel_date = db.Column(db.DateTime, nullable=False)
    num_people = db.Column(db.Integer, default=1, nullable=False)
    transport_type = db.Column(db.String(50))
    transport_details = db.Column(db.Text)
    base_amount = db.Column(db.Float, default=0.0)
    transport_amount = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    discount_applied = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, default=0.0)
    points_earned = db.Column(db.Integer, default=0)
    points_used = db.Column(db.Integer, default=0)
    payment_id = db.Column(db.String(100))
    payment_date = db.Column(db.DateTime)
    payment_status = db.Column(db.String(50), default='pending')
    razorpay_order_id = db.Column(db.String(100))
    razorpay_payment_id = db.Column(db.String(100))
    razorpay_signature = db.Column(db.String(200))
    status = db.Column(db.String(50), default='pending')
    passenger_name = db.Column(db.String(100))
    passenger_email = db.Column(db.String(120))
    passenger_phone = db.Column(db.String(20))
    
    # Relationships
    user = db.relationship('User', back_populates='bookings')
    destination = db.relationship('Destination', back_populates='bookings')
    
    def __init__(self, **kwargs):
        super(Booking, self).__init__(**kwargs)
        if not self.booking_reference:
            # Generate unique reference using timestamp microseconds
            import random
            timestamp = datetime.utcnow()
            unique_part = f'{timestamp.strftime("%H%M%S")}{random.randint(100, 999)}'
            self.booking_reference = f'GT{timestamp.strftime("%Y%m%d")}{unique_part}'
    
    def calculate_total(self):
        self.total_amount = (self.base_amount + self.transport_amount + self.tax_amount) - self.discount_applied
        return self.total_amount
    
    def transport_info(self):
        if self.transport_details:
            try:
                return json.loads(self.transport_details)
            except:
                return {}
        return {}
    
    def to_dict(self):
        return {
            'id': self.id,
            'booking_reference': self.booking_reference,
            'destination': self.destination.name if self.destination else None,
            'travel_date': self.travel_date.isoformat() if self.travel_date else None,
            'status': self.status,
            'total_amount': self.total_amount,
            'passenger_name': self.passenger_name,
            'passenger_email': self.passenger_email,
            'passenger_phone': self.passenger_phone
        }

class ChallengeSubmission(db.Model):
    __tablename__ = 'challenge_submission'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenge.id'), nullable=False)
    destination_id = db.Column(db.Integer, db.ForeignKey('destination.id'), nullable=False)
    image_filename = db.Column(db.String(500), nullable=False)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    verification_status = db.Column(db.String(50), default='pending')
    verification_notes = db.Column(db.Text)
    ai_confidence_score = db.Column(db.Float)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    verified_at = db.Column(db.DateTime)
    points_awarded = db.Column(db.Integer, default=0)
    
    # Relationships
    user = db.relationship('User', backref='challenge_submissions')
    challenge = db.relationship('Challenge')
    destination = db.relationship('Destination')
