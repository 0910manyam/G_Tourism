# 🚀 Quick Setup Guide

## Installation & Running

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python app.py
```

### 3. Access the Application
Open your browser and go to: **http://localhost:5000**

## First Time Setup

The application will automatically:
- Create the SQLite database (`gamified_tourism.db`)
- Initialize sample destinations
- Set up challenges and achievements

## Quick Test

1. **Register a new account**
   - Click "Get Started" on the homepage
   - Create username, email, and password

2. **Explore destinations**
   - Use the search bar to find places
   - Filter by category (Adventure, Cultural, Nature, Beach)

3. **Check in at a destination**
   - Click on any destination card
   - Click "Check In Now" button
   - Earn points instantly!

4. **View your progress**
   - Click "Profile" to see your stats
   - Check "Leaderboard" to see rankings

## Sample Credentials (for testing)

After running the app, you can create test accounts:
- Username: `traveler1`
- Email: `traveler1@example.com`
- Password: `password123`

## Troubleshooting

### Port Already in Use
If port 5000 is busy, modify `app.py`:
```python
app.run(debug=True, port=5001)
```

### Database Issues
Delete `gamified_tourism.db` and restart the app to recreate the database.

### Missing Dependencies
```bash
pip install --upgrade -r requirements.txt
```

## Project Structure
```
splitwise/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # Full documentation
├── SETUP.md              # This file
├── gamified_tourism.db   # SQLite database (auto-created)
└── templates/            # HTML templates
    ├── base.html         # Base template with navigation
    ├── index.html        # Homepage with search
    ├── explore.html      # Destination search/browse
    ├── destination.html  # Destination details
    ├── leaderboard.html  # User rankings
    ├── profile.html      # User profile
    ├── login.html        # Login page
    └── register.html     # Registration page
```

## Key Features to Test

✅ **Search Engine**
- Search by destination name, location, or description
- Filter by category
- Real-time results

✅ **Gamification**
- Check-in to earn points
- Level up every 500 points
- View leaderboard rankings

✅ **User Experience**
- Responsive design (mobile-friendly)
- Smooth animations and transitions
- Interactive cards with hover effects

## Next Steps

1. **Customize Destinations**: Edit sample data in `app.py` (line 337)
2. **Add Google Maps**: Integrate Maps API for real location tracking
3. **Deploy**: Use platforms like Heroku, Railway, or PythonAnywhere

## Support

For issues, refer to the main README.md or check the Flask documentation.

---
**Happy Coding! 🎉**
