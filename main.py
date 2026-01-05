from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify
from flask_login import login_required, current_user
from models import Destination, Booking, db
from forms import BookingForm
from datetime import datetime, timedelta
import os

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    # Get featured destinations
    featured_destinations = Destination.query.filter_by(is_featured=True).limit(4).all()
    return render_template('index.html', 
                         featured_destinations=featured_destinations,
                         title='Home')

@main_bp.route('/destinations')
def destinations():
    # Get all active destinations
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    # Get filter parameters
    category = request.args.get('category')
    search = request.args.get('search', '').strip()
    
    # Build query
    query = Destination.query.filter_by(is_active=True)
    
    if category:
        query = query.filter_by(category=category)
    
    if search:
        search = f"%{search}%"
        query = query.filter(Destination.name.ilike(search) | 
                           Destination.description.ilike(search) |
                           Destination.location.ilike(search))
    
    # Get paginated results
    destinations = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('destinations.html',
                         destinations=destinations,
                         title='Destinations',
                         search=search,
                         category=category)

@main_bp.route('/destinations/<int:destination_id>')
def destination_detail(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    return render_template('destination_detail.html',
                         destination=destination,
                         title=destination.name)

@main_bp.route('/book/<int:destination_id>', methods=['GET', 'POST'])
@login_required
def book_destination(destination_id):
    destination = Destination.query.get_or_404(destination_id)
    form = BookingForm()
    
    if form.validate_on_submit():
        # Calculate total amount
        base_price = destination.base_price * form.num_people.data
        
        # Create booking
        booking = Booking(
            user_id=current_user.id,
            destination_id=destination.id,
            travel_date=form.travel_date.data,
            num_people=form.num_people.data,
            transport_type=form.transport_type.data,
            base_amount=base_price,
            total_amount=base_price,  # Will be updated with transport and discounts
            status='pending_payment'
        )
        
        db.session.add(booking)
        db.session.commit()
        
        # Redirect to payment
        return redirect(url_for('main.payment', booking_id=booking.id))
    
    return render_template('book.html',
                         destination=destination,
                         form=form,
                         title=f'Book {destination.name}')

@main_bp.route('/payment/<int:booking_id>', methods=['GET', 'POST'])
@login_required
def payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    # Verify booking belongs to current user
    if booking.user_id != current_user.id:
        flash('You are not authorized to view this booking', 'danger')
        return redirect(url_for('main.index'))
    
    # Create Razorpay order
    razorpay_order = current_app.razorpay_client.order.create({
        'amount': int(booking.total_amount * 100),  # Convert to paise
        'currency': 'INR',
        'receipt': f'booking_{booking.id}',
        'payment_capture': '1'  # Auto-capture payment
    })
    
    # Update booking with Razorpay order ID
    booking.razorpay_order_id = razorpay_order['id']
    db.session.commit()
    
    return render_template('payment.html',
                         booking=booking,
                         razorpay_key=current_app.config['RAZORPAY_KEY_ID'],
                         order=razorpay_order,
                         title='Complete Payment')

@main_bp.route('/payment/verify', methods=['POST'])
@login_required
def verify_payment():
    # Verify payment signature
    data = request.get_json()
    params_dict = {
        'razorpay_order_id': data['razorpay_order_id'],
        'razorpay_payment_id': data['razorpay_payment_id'],
        'razorpay_signature': data['razorpay_signature']
    }
    
    try:
        current_app.razorpay_client.utility.verify_payment_signature(params_dict)
        
        # Update booking status
        booking = Booking.query.filter_by(razorpay_order_id=data['razorpay_order_id']).first()
        if booking:
            booking.payment_status = 'completed'
            booking.status = 'confirmed'
            booking.payment_date = datetime.utcnow()
            booking.razorpay_payment_id = data['razorpay_payment_id']
            booking.razorpay_signature = data['razorpay_signature']
            
            # Add points to user
            if booking.destination.points_reward:
                current_user.points += booking.destination.points_reward
            
            db.session.commit()
            
            return jsonify({'status': 'success'})
    except Exception as e:
        print(f"Payment verification failed: {str(e)}")
    
    return jsonify({'status': 'error', 'message': 'Payment verification failed'}), 400

@main_bp.route('/profile')
@login_required
def profile():
    # Get user's bookings
    bookings = Booking.query.filter_by(user_id=current_user.id)\
                          .order_by(Booking.booking_date.desc())\
                          .all()
    
    return render_template('profile.html',
                         title='My Profile',
                         bookings=bookings)

@main_bp.route('/bookings/<int:booking_id>')
@login_required
def booking_details(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    # Verify booking belongs to current user
    if booking.user_id != current_user.id and not current_user.is_admin:
        flash('You are not authorized to view this booking', 'danger')
        return redirect(url_for('main.index'))
    
    return render_template('booking_details.html',
                         booking=booking,
                         title=f'Booking #{booking.id}')

@main_bp.route('/challenges')
@login_required
def challenges():
    # Get available challenges
    challenges = Challenge.query.filter_by(is_active=True).all()
    
    return render_template('challenges.html',
                         challenges=challenges,
                         title='Challenges')

@main_bp.route('/leaderboard')
def leaderboard():
    # Get top users by points
    top_users = User.query.filter(User.points > 0)\
                        .order_by(User.points.desc())\
                        .limit(50)\
                        .all()
    
    # Get current user's rank
    user_rank = None
    if current_user.is_authenticated:
        # Count users with more points than current user
        user_rank = User.query.filter(User.points > current_user.points).count() + 1
    
    return render_template('leaderboard.html',
                         top_users=top_users,
                         user_rank=user_rank,
                         title='Leaderboard')
