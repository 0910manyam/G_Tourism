# 🏗️ TravelQuest - Architecture & System Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                             │
│                      (Web Browser)                               │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  HTML Templates (TailwindCSS + JavaScript)              │   │
│  │  - index.html (Homepage)                                │   │
│  │  - explore.html (Search)                                │   │
│  │  - destination.html (Details)                           │   │
│  │  - leaderboard.html (Rankings)                          │   │
│  │  - profile.html (Dashboard)                             │   │
│  │  - login.html / register.html (Auth)                    │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓ HTTP/AJAX
┌─────────────────────────────────────────────────────────────────┐
│                      APPLICATION LAYER                           │
│                    (Flask Web Framework)                         │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Routes & Views                                         │   │
│  │  ├── GET /                    (Homepage)                │   │
│  │  ├── GET /explore             (Search)                  │   │
│  │  ├── GET /destination/<id>    (Details)                │   │
│  │  ├── POST /checkin/<id>       (Check-in)               │   │
│  │  ├── GET /leaderboard         (Rankings)               │   │
│  │  ├── GET /profile             (Dashboard)              │   │
│  │  ├── GET/POST /login          (Auth)                   │   │
│  │  ├── GET/POST /register       (Auth)                   │   │
│  │  └── GET /api/*               (API Endpoints)          │   │
│  └──────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Business Logic                                         │   │
│  │  ├── Authentication (Flask-Login)                      │   │
│  │  ├── Points Calculation                                │   │
│  │  ├── Level Progression                                 │   │
│  │  ├── Search & Filtering                                │   │
│  │  └── Achievement Tracking                              │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓ ORM
┌─────────────────────────────────────────────────────────────────┐
│                      DATA ACCESS LAYER                           │
│                    (SQLAlchemy ORM)                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Models                                                 │   │
│  │  ├── User (Authentication)                             │   │
│  │  ├── Destination (Places)                              │   │
│  │  ├── Challenge (Activities)                            │   │
│  │  ├── Visit (Check-ins)                                 │   │
│  │  ├── Achievement (Badges)                              │   │
│  │  ├── UserAchievement (Tracking)                        │   │
│  │  └── Booking (Reservations)                            │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↓ SQL
┌─────────────────────────────────────────────────────────────────┐
│                      DATABASE LAYER                              │
│                    (SQLite Database)                             │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  gamified_tourism.db                                    │   │
│  │  ├── users (8 columns)                                  │   │
│  │  ├── destinations (11 columns)                          │   │
│  │  ├── challenges (7 columns)                             │   │
│  │  ├── visits (5 columns)                                 │   │
│  │  ├── achievements (5 columns)                           │   │
│  │  ├── user_achievements (3 columns)                      │   │
│  │  └── bookings (8 columns)                               │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Database Schema

### User Table
```
users
├── id (PK)
├── username (UNIQUE)
├── email (UNIQUE)
├── password_hash
├── points (DEFAULT: 0)
├── level (DEFAULT: 1)
├── created_at
├── visits (FK relationship)
├── achievements (FK relationship)
└── bookings (FK relationship)
```

### Destination Table
```
destinations
├── id (PK)
├── name
├── description
├── location
├── latitude
├── longitude
├── category (adventure, cultural, nature, beach)
├── image_url
├── popularity_score
├── points_reward
├── is_offbeat (BOOLEAN)
├── created_at
├── challenges (FK relationship)
└── visits (FK relationship)
```

### Challenge Table
```
challenges
├── id (PK)
├── destination_id (FK)
├── title
├── description
├── points
├── challenge_type (photo, checkin, quiz, activity)
└── is_active (BOOLEAN)
```

### Visit Table
```
visits
├── id (PK)
├── user_id (FK)
├── destination_id (FK)
├── visit_date
├── points_earned
└── verified (BOOLEAN)
```

### Achievement Table
```
achievements
├── id (PK)
├── name
├── description
├── icon
├── points_required
└── badge_type (bronze, silver, gold, platinum)
```

### UserAchievement Table
```
user_achievements
├── id (PK)
├── user_id (FK)
├── achievement_id (FK)
└── earned_at
```

### Booking Table
```
bookings
├── id (PK)
├── user_id (FK)
├── destination_id (FK)
├── booking_type (hotel, activity, dining)
├── booking_date
├── travel_date
├── discount_applied
├── points_used
└── status (pending, confirmed, cancelled)
```

---

## Data Flow Diagrams

### User Registration Flow
```
User Input (Register Form)
    ↓
Validate Input
    ↓
Check Username/Email Exists
    ↓
Hash Password
    ↓
Create User Record
    ↓
Redirect to Login
```

### Check-in Flow
```
User Clicks "Check In Now"
    ↓
Verify User Authenticated
    ↓
Check if Already Visited
    ↓
Create Visit Record
    ↓
Calculate Points
    ↓
Update User Points
    ↓
Update User Level
    ↓
Update Destination Popularity
    ↓
Return Success Response
    ↓
Update UI with Points
```

### Search Flow
```
User Enters Search Query
    ↓
Get Query Parameters (q, category)
    ↓
Query Database
    ├── Filter by Name (ILIKE)
    ├── Filter by Location (ILIKE)
    ├── Filter by Description (ILIKE)
    └── Filter by Category (=)
    ↓
Return Results
    ↓
Render Results Page
    ↓
Display Destination Cards
```

### Leaderboard Flow
```
User Visits Leaderboard
    ↓
Query All Users
    ↓
Order by Points (DESC)
    ↓
Limit to 50 Users
    ↓
Calculate Rank
    ↓
Format Response
    ↓
Render Leaderboard Page
    ├── Top 3 Podium
    └── Full Rankings Table
```

---

## API Endpoints

### Public Endpoints
```
GET /
  Returns: Homepage with featured destinations

GET /explore
  Params: q (search), category (filter)
  Returns: Search results page

GET /destination/<id>
  Returns: Destination detail page

GET /leaderboard
  Returns: Leaderboard page

GET /api/search
  Params: q (search), category (filter)
  Returns: JSON array of destinations

GET /api/leaderboard
  Returns: JSON array of top 10 users

GET /api/destinations/<id>
  Returns: JSON destination object
```

### Authenticated Endpoints
```
POST /checkin/<id>
  Auth: Required
  Returns: JSON {success, points_earned, total_points, level}

GET /profile
  Auth: Required
  Returns: User profile page

GET /api/user/stats
  Auth: Required
  Returns: JSON user statistics
```

### Authentication Endpoints
```
GET /register
  Returns: Registration form

POST /register
  Params: username, email, password
  Returns: Redirect to login

GET /login
  Returns: Login form

POST /login
  Params: username, password
  Returns: Redirect to homepage

GET /logout
  Auth: Required
  Returns: Redirect to homepage
```

---

## Request/Response Examples

### Search Request
```
GET /api/search?q=valley&category=nature

Response:
[
  {
    "id": 3,
    "name": "Ziro Valley",
    "location": "Arunachal Pradesh, India",
    "category": "nature",
    "image_url": "...",
    "points_reward": 180,
    "is_offbeat": true
  },
  ...
]
```

### Check-in Request
```
POST /checkin/1

Response:
{
  "success": true,
  "points_earned": 200,
  "total_points": 250,
  "level": 1
}
```

### User Stats Request
```
GET /api/user/stats

Response:
{
  "username": "traveler1",
  "points": 450,
  "level": 1,
  "visits_count": 3,
  "achievements_count": 1
}
```

---

## Frontend Architecture

### Component Structure
```
base.html (Layout)
├── Navigation Bar
│   ├── Logo
│   ├── Nav Links
│   ├── User Stats (if logged in)
│   └── Mobile Menu
├── Main Content
│   └── {% block content %}
└── Footer
    ├── Links
    ├── Social
    └── Copyright

index.html (Homepage)
├── Hero Section
│   ├── Search Bar
│   └── Category Filters
├── User Stats Cards (if logged in)
├── Featured Destinations
├── Popular Destinations
├── How It Works
└── CTA Section

explore.html (Search)
├── Search Bar
├── Category Filters
├── Results Grid
└── Empty State

destination.html (Details)
├── Hero Image
├── Badges
├── Description
├── Challenges List
├── Points Card
├── Stats
└── Location Map

leaderboard.html (Rankings)
├── Top 3 Podium
└── Full Rankings Table

profile.html (Dashboard)
├── User Header
├── Recent Visits
├── Achievements
├── Level Progress
└── Quick Stats
```

---

## Technology Stack

### Backend
```
Flask 2.3.3
├── Web Framework
├── Request Handling
├── Template Rendering
└── Session Management

Flask-SQLAlchemy 3.0.5
├── ORM
├── Database Abstraction
└── Model Definition

Flask-Login 0.6.2
├── User Sessions
├── Authentication
└── Authorization

Werkzeug 2.3.7
├── Password Hashing
├── Security Utilities
└── WSGI Utilities

SQLAlchemy 2.0.20
├── Database Toolkit
├── Query Building
└── Relationship Management
```

### Frontend
```
TailwindCSS
├── Utility CSS
├── Responsive Design
└── Component Styling

Font Awesome 6.4.0
├── Icons
└── Symbols

Google Fonts (Poppins)
├── Typography
└── Font Rendering

Vanilla JavaScript
├── DOM Manipulation
├── Event Handling
└── AJAX Requests
```

### Database
```
SQLite
├── File-based Database
├── No Server Required
└── Easy Development
```

---

## Performance Considerations

### Database Optimization
- Indexed columns: id, user_id, destination_id
- Efficient queries with ORM
- Lazy loading for relationships
- Query result caching

### Frontend Optimization
- TailwindCSS for minimal CSS
- Minimal JavaScript
- Responsive images
- Smooth animations

### Caching Strategy
- Browser caching for static assets
- Session caching for user data
- Database query optimization

---

## Security Architecture

### Authentication
```
User Input (Password)
    ↓
Hash with Werkzeug
    ↓
Compare with Stored Hash
    ↓
Create Session (Flask-Login)
    ↓
Set Session Cookie
    ↓
Verify on Each Request
```

### Authorization
```
Check current_user.is_authenticated
    ↓
If False: Redirect to Login
    ↓
If True: Allow Access
```

### Data Protection
- Password hashing (Werkzeug)
- SQL injection prevention (SQLAlchemy ORM)
- CSRF protection (Flask)
- Secure session management

---

## Deployment Architecture

### Development
```
Local Machine
├── Python 3.8+
├── Flask Development Server
├── SQLite Database
└── Hot Reload Enabled
```

### Production
```
Production Server
├── Python 3.8+
├── Gunicorn/uWSGI
├── PostgreSQL Database
├── Nginx Reverse Proxy
├── SSL/TLS Certificate
└── Environment Variables
```

---

## Scalability Considerations

### Current Limitations
- SQLite (single file)
- Single server
- No caching layer
- No load balancing

### Scaling Path
1. Replace SQLite with PostgreSQL
2. Add Redis for caching
3. Use Gunicorn with multiple workers
4. Add Nginx load balancer
5. Implement CDN for static assets
6. Add monitoring and logging

---

## Error Handling

### Application Level
```
Try-Except Blocks
├── Database Errors
├── Validation Errors
├── Authentication Errors
└── Business Logic Errors

Flash Messages
├── Success Messages
├── Error Messages
└── Warning Messages
```

### User Level
```
Error Pages
├── 404 (Not Found)
├── 500 (Server Error)
└── Custom Error Messages

Form Validation
├── Client-side (HTML5)
└── Server-side (Python)
```

---

## Testing Considerations

### Unit Tests
- Model validation
- Business logic
- Helper functions

### Integration Tests
- Route handlers
- Database operations
- Authentication flow

### End-to-End Tests
- User registration
- Search functionality
- Check-in system
- Leaderboard updates

---

**This architecture ensures scalability, maintainability, and performance! 🚀**
