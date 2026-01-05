from flask_wtf import FlaskForm
from wtforms import StringField, DateField, IntegerField, BooleanField, SubmitField, SelectField, PasswordField
from wtforms.validators import DataRequired, NumberRange, Email, Length, EqualTo, ValidationError
from datetime import datetime, timedelta
from flask import current_app

class BookingForm(FlaskForm):
    transport_type = SelectField('Transportation',
                               choices=[
                                   ('train', '🚆 Train'),
                                   ('flight', '✈️ Flight'),
                                   ('bus', '🚌 Bus')
                               ],
                               default='train')
    travel_date = DateField('Travel Date', 
                          validators=[DataRequired()], 
                          default=lambda: datetime.today() + timedelta(days=7))
    num_people = IntegerField('Number of People', 
                             validators=[DataRequired(), 
                                       NumberRange(min=1, max=10)],
                             default=1)
    use_points = BooleanField('Use my points for discount')
    submit = SubmitField('Proceed to Payment')


class RegistrationForm(FlaskForm):
    username = StringField('Username', 
                         validators=[
                             DataRequired(),
                             Length(min=3, max=80, message='Username must be between 3 and 80 characters')
                         ])
    email = StringField('Email',
                       validators=[
                           DataRequired(),
                           Email(message='Please enter a valid email address')
                       ])
    password = PasswordField('Password',
                           validators=[
                               DataRequired(),
                               Length(min=8, message='Password must be at least 8 characters long'),
                               # Custom validator for password strength
                               lambda form, field: (
                                   any(c.isupper() for c in field.data) and 
                                   any(c.islower() for c in field.data) and 
                                   any(c.isdigit() for c in field.data) and 
                                   any(not c.isalnum() for c in field.data)
                               ) or 
                               ValidationError('Password must contain at least one uppercase letter, one lowercase letter, one number, and one special character')
                           ])
    confirm_password = PasswordField('Confirm Password',
                                   validators=[
                                       DataRequired(),
                                       EqualTo('password', message='Passwords must match')
                                   ])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        from models import User  # Lazy import to avoid circular imports
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('This username is already taken. Please choose a different one.')

    def validate_email(self, email):
        from models import User  # Lazy import to avoid circular imports
        user = User.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError('This email is already registered. Please use a different email or login.')


class LoginForm(FlaskForm):
    email = StringField('Email', 
                       validators=[
                           DataRequired(message='Email is required'),
                           Email(message='Please enter a valid email address')
                       ])
    password = PasswordField('Password', 
                           validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Log In')
