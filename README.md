# 🌍 TravelQuest - Gamified Tourism Platform

An innovative, interactive, and sustainable travel application that integrates tourism with gamification principles. Explore offbeat destinations, complete challenges, earn points, and redeem rewards!

## ✨ Features

### 🎯 Core Features
- **Immersive Search Engine**: Advanced search functionality to discover destinations by name, location, category, and description
- **Gamification System**: Earn points by visiting destinations and completing challenges
- **Level Progression**: Advance through levels as you accumulate points (500 points per level)
- **Leaderboard**: Compete with other travelers and climb the rankings
- **Achievement System**: Unlock badges and achievements for milestones
- **Offbeat Destinations**: Discover hidden gems with bonus point rewards
- **Challenge System**: Complete location-based activities for extra points

### 🎨 Frontend Features
- **Modern UI**: Built with TailwindCSS for a beautiful, responsive design
- **Interactive Cards**: Hover effects and smooth transitions
- **Category Filtering**: Quick filters for Adventure, Cultural, Nature, and Beach destinations
- **User Dashboard**: Track your points, level, visits, and achievements
- **Real-time Updates**: Dynamic point calculations and level progression

### 🔐 User Management
- Secure authentication with Flask-Login
- Password hashing with Werkzeug
- User profiles with statistics
- Visit history tracking

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
   ```bash
   cd /Users/subbu/CascadeProjects/Gamified-Tourism/CascadeProjects/splitwise
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   Open your browser and navigate to: `http://localhost:5000`

## 📊 Database Models

### User
- Username, email, password
- Points, level tracking
- Relationships: visits, achievements, bookings

### Destination
- Name, description, location
- Latitude/longitude for mapping
- Category (adventure, cultural, nature, beach)
- Points reward, popularity score
- Offbeat designation

### Challenge
- Title, description
- Points reward
- Challenge type (photo, checkin, quiz, activity)
- Associated destination

### Visit
- User check-in records
- Points earned
- Verification status

### Achievement
- Badge system (bronze, silver, gold, platinum)
- Points requirements
- User achievement tracking

## 🎮 How to Use

### For Users

1. **Register an Account**
   - Click "Get Started" or "Register"
   - Provide username, email, and password
   - Start at Level 1 with 0 points

2. **Explore Destinations**
   - Use the search bar to find destinations
   - Filter by category (Adventure, Cultural, Nature, Beach)
   - Browse featured offbeat destinations

3. **Visit Destinations**
   - Click on a destination to view details
   - Click "Check In Now" when you visit
   - Earn points instantly (100-200 points per destination)

4. **Complete Challenges**
   - View available challenges at each destination
   - Complete activities for bonus points
   - Unlock achievements

5. **Track Progress**
   - View your profile for statistics
   - Check the leaderboard for rankings
   - Monitor level progression

### Point System
- **Offbeat Destinations**: 150-200 points
- **Popular Destinations**: 100-150 points
- **Challenges**: 50-100 points each
- **Level Up**: Every 500 points = 1 level

## 🗺️ Sample Destinations

The application comes pre-loaded with sample destinations:
- **Spiti Valley** (Himachal Pradesh) - Adventure - 200 pts
- **Hampi** (Karnataka) - Cultural - 150 pts
- **Ziro Valley** (Arunachal Pradesh) - Nature - 180 pts
- **Gokarna** (Karnataka) - Beach - 120 pts
- **Tawang** (Arunachal Pradesh) - Cultural - 190 pts
- **Khajjiar** (Himachal Pradesh) - Nature - 130 pts

## 🔧 Configuration

### Security
⚠️ **Important**: Change the secret key in `app.py` before deploying to production:
```python
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
```

### Database
The application uses SQLite by default. The database file `gamified_tourism.db` will be created automatically on first run.

To use a different database, modify the `SQLALCHEMY_DATABASE_URI` in `app.py`:
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'your-database-uri'
```

## 🌐 API Endpoints

### Public Endpoints
- `GET /api/search?q=query&category=category` - Search destinations
- `GET /api/destinations/<id>` - Get destination details
- `GET /api/leaderboard` - Get top 10 users

### Authenticated Endpoints
- `POST /checkin/<destination_id>` - Check in at a destination
- `GET /api/user/stats` - Get current user statistics

## 🎨 Technology Stack

### Backend
- **Flask**: Web framework
- **Flask-SQLAlchemy**: ORM for database operations
- **Flask-Login**: User session management
- **Werkzeug**: Password hashing and security

### Frontend
- **TailwindCSS**: Utility-first CSS framework
- **Font Awesome**: Icons
- **Google Fonts (Poppins)**: Typography
- **Vanilla JavaScript**: Interactive features

### Database
- **SQLite**: Default database (easily replaceable)

## 📱 Features Roadmap

### Planned Features
- [ ] Google Maps integration for real location tracking
- [ ] Photo upload for challenge completion
- [ ] Social sharing of achievements
- [ ] Booking system integration
- [ ] Points redemption for discounts
- [ ] Mobile app (React Native)
- [ ] Real-time notifications
- [ ] Friend system and social features
- [ ] Travel itinerary planner
- [ ] Review and rating system

## 🤝 Contributing

This is an educational project. Feel free to fork and enhance!

## 📄 License

This project is created for educational purposes.

## 👥 Authors

Created as part of the Gamified Tourism project to promote sustainable and inclusive tourism.

## 🙏 Acknowledgments

- Inspired by the need to promote offbeat destinations
- Built to support local communities and small businesses
- Designed to make travel more engaging and rewarding

## 📞 Support

For issues or questions, please check the documentation or create an issue in the repository.

---

**Happy Traveling! 🌍✈️🎒**
