# 🚀 START HERE - TravelQuest Setup

## ⚡ Quick Start (2 minutes)

### 1️⃣ Install Dependencies
```bash
cd /Users/subbu/CascadeProjects/Gamified-Tourism/CascadeProjects/splitwise
pip install -r requirements.txt
```

### 2️⃣ Run the App
```bash
python app.py
```

### 3️⃣ Open Browser
```
http://localhost:5000
```

**That's it! Your app is running! 🎉**

---

## 📚 Documentation Files

Read these in order:

1. **START_HERE.md** ← You are here
2. **SETUP.md** - Detailed setup instructions
3. **FEATURES.md** - Complete feature guide
4. **README.md** - Full documentation
5. **PROJECT_SUMMARY.md** - Technical overview

---

## 🎮 First Time User Guide

### Step 1: Register
1. Click "Get Started" button
2. Enter username, email, password
3. Click "Create Account"

### Step 2: Explore
1. Use the search bar to find destinations
2. Or click "Explore" in navigation
3. Filter by category if you want

### Step 3: Check In
1. Click on any destination card
2. Read about it
3. Click "Check In Now"
4. Confirm the check-in
5. **Boom! You earned points! 🎯**

### Step 4: Track Progress
1. Click "Profile" to see your stats
2. Click "Leaderboard" to see rankings
3. Keep exploring to level up!

---

## 🎯 What You Can Do

✅ **Search Destinations**
- Search by name, location, or description
- Filter by category (Adventure, Cultural, Nature, Beach)
- See real-time results

✅ **Earn Points**
- Visit destinations: 100-200 points
- Complete challenges: 50-100 points
- Level up every 500 points

✅ **Track Progress**
- View your profile with stats
- See your visit history
- Unlock achievements
- Check your leaderboard rank

✅ **Compete**
- See top 3 travelers on podium
- View full leaderboard
- Climb the rankings

---

## 🗺️ Sample Destinations (Pre-loaded)

You can immediately check in to these:

1. **Spiti Valley** - Adventure - 200 pts
2. **Hampi** - Cultural - 150 pts
3. **Ziro Valley** - Nature - 180 pts
4. **Gokarna** - Beach - 120 pts
5. **Tawang** - Cultural - 190 pts
6. **Khajjiar** - Nature - 130 pts

---

## 🎨 Features Highlights

### 🔍 Advanced Search (Like MakeMyTrip)
- Text search across name, location, description
- Category filters
- Real-time results
- Responsive design

### 🎮 Gamification
- Points system
- Level progression
- Achievement badges
- Leaderboard rankings

### 👤 User Management
- Secure login/registration
- Profile with statistics
- Visit history tracking
- Achievement unlocking

### 📱 Modern UI
- Beautiful gradient design
- Smooth animations
- Responsive layout
- Mobile-friendly

---

## 🔧 Troubleshooting

### ❌ "Port 5000 already in use"
Edit `app.py` line 444:
```python
app.run(debug=True, port=5001)
```
Then open: `http://localhost:5001`

### ❌ "ModuleNotFoundError"
Run:
```bash
pip install --upgrade -r requirements.txt
```

### ❌ "Database error"
Delete `gamified_tourism.db` and restart app

### ❌ "Template not found"
Make sure all files are in `templates/` folder

---

## 📁 Project Structure

```
splitwise/
├── app.py                    ← Main application
├── requirements.txt          ← Dependencies
├── gamified_tourism.db       ← Database (auto-created)
│
├── START_HERE.md            ← Quick start (this file)
├── SETUP.md                 ← Detailed setup
├── FEATURES.md              ← Feature guide
├── README.md                ← Full docs
├── PROJECT_SUMMARY.md       ← Technical summary
│
└── templates/               ← HTML pages
    ├── base.html            ← Navigation & layout
    ├── index.html           ← Homepage
    ├── explore.html         ← Search & browse
    ├── destination.html     ← Destination details
    ├── leaderboard.html     ← Rankings
    ├── profile.html         ← User dashboard
    ├── login.html           ← Login page
    └── register.html        ← Registration
```

---

## 🎯 Test Scenarios

### Scenario 1: New User Journey
1. Register new account
2. Browse destinations
3. Check in at 3 places
4. View profile
5. Check leaderboard

### Scenario 2: Search Testing
1. Search "Spiti"
2. Filter by "Adventure"
3. Search "Valley"
4. Filter by "Nature"
5. View results

### Scenario 3: Gamification
1. Check in at destination (earn 100-200 pts)
2. View profile (see points updated)
3. Check level progress
4. View achievements
5. Check leaderboard rank

---

## 🌟 Key Features to Try

### 🔍 Search Engine
- Try searching "Valley"
- Try searching "Himachal"
- Try filtering by "Adventure"
- Try combining search + filter

### 📍 Check-in System
- Visit a destination
- Click "Check In Now"
- See points added instantly
- Watch level progress update

### 🏆 Leaderboard
- See top 3 on podium
- View full rankings
- Find your rank
- See your stats

### 👤 Profile
- View visit history
- See achievements
- Check level progress
- See total points

---

## 💡 Tips & Tricks

1. **Offbeat destinations give more points** (150-200 vs 100-150)
2. **Level up every 500 points** - Track progress in profile
3. **Challenges give bonus points** - Complete them for extra rewards
4. **Leaderboard updates in real-time** - Your rank changes as you earn points
5. **Search is powerful** - Try different keywords and filters

---

## 🚀 Next Steps

After you've explored the app:

1. **Customize**: Add your own destinations in `app.py`
2. **Deploy**: Use Heroku, Railway, or PythonAnywhere
3. **Enhance**: Add Google Maps, photo uploads, etc.
4. **Share**: Show it to friends and get feedback

---

## 📞 Need Help?

1. Check **SETUP.md** for detailed instructions
2. Check **FEATURES.md** for feature explanations
3. Check **README.md** for full documentation
4. Check **PROJECT_SUMMARY.md** for technical details

---

## ✅ Checklist Before Running

- [ ] Python 3.8+ installed
- [ ] In correct directory
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Port 5000 is free (or change it)
- [ ] All template files present

---

## 🎉 You're Ready!

Everything is set up and ready to go!

### Run this command:
```bash
python app.py
```

### Then open:
```
http://localhost:5000
```

### And start exploring! 🌍✈️🎒

---

**Happy Traveling! 🚀**

Questions? Check the documentation files or review the code in `app.py`
