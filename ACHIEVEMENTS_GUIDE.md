# Achievements System Guide

## Overview
The achievement system is now fully implemented and automatically awards badges to users as they progress through the app.

## How It Works

### Automatic Award System
- Achievements are checked **after every check-in** and **challenge submission**
- Users automatically receive achievements when they meet the criteria
- Each achievement can only be awarded once per user
- Achievements are displayed on the user's profile page

### Achievement Tiers

#### 🥉 Bronze Tier
**First Steps** - Visit 1 destination
- Awarded on your first destination check-in
- Entry-level achievement to get started

#### 🥈 Silver Tier
1. **Explorer** - Visit 5 different destinations
   - Encourages exploration across the map
   
2. **Challenge Master** - Complete 5 challenges successfully
   - Requires 5 verified challenge submissions
   
3. **Point Collector** - Earn 2000 points
   - Milestone for consistent engagement

#### 🥇 Gold Tier
1. **Adventurer** - Visit 10 different destinations
   - For dedicated explorers
   
2. **Offbeat Pioneer** - Visit 5 offbeat locations
   - Encourages discovering hidden gems
   - Only counts destinations marked as `is_offbeat`

#### 💎 Platinum Tier
**Master Traveler** - Reach level 10
- Highest achievement
- Requires 5000+ points (10 levels × 500 points)
- Shows ultimate commitment to the platform

## Achievement Conditions

| Achievement | Condition | Points | Badge |
|---|---|---|---|
| First Steps | 1+ visits | 0 | 🥉 |
| Explorer | 5+ visits | 500 | 🥈 |
| Adventurer | 10+ visits | 1000 | 🥇 |
| Offbeat Pioneer | 5+ offbeat visits | 750 | 🥇 |
| Master Traveler | Level 10+ | 5000 | 💎 |
| Challenge Master | 5+ verified challenges | 500 | 🥈 |
| Point Collector | 2000+ points | 2000 | 🥈 |

## How to Earn Achievements

### Strategy 1: Quick Start
1. Check in to 1 destination → **First Steps** 🥉
2. Check in to 5 destinations → **Explorer** 🥈
3. Continue exploring...

### Strategy 2: Challenge Focused
1. Submit and verify 5 challenges → **Challenge Master** 🥈
2. Each challenge gives points
3. Accumulate 2000 points → **Point Collector** 🥈

### Strategy 3: Offbeat Explorer
1. Filter for offbeat destinations
2. Visit 5 of them → **Offbeat Pioneer** 🥇
3. Combine with regular visits for other achievements

### Strategy 4: Ultimate Master
1. Combine all strategies
2. Reach 10 levels (5000 points) → **Master Traveler** 💎

## Technical Details

### Achievement Check Function
```python
check_and_award_achievements(user)
```

This function:
- Checks all 7 achievement conditions
- Creates achievements if they don't exist
- Awards achievements to users who qualify
- Prevents duplicate awards
- Is called automatically after:
  - Destination check-in
  - Challenge submission

### Database Schema
- **Achievement** table: Stores achievement definitions
- **UserAchievement** table: Tracks which users have earned which achievements
- Each record includes `earned_at` timestamp

### Adding New Achievements
To add a new achievement, edit the `check_and_award_achievements()` function in `app.py`:

```python
{
    'name': 'Achievement Name',
    'condition': lambda u: <condition>,
    'description': 'Description',
    'icon': 'icon-name',
    'points_required': 0,
    'badge_type': 'bronze|silver|gold|platinum'
}
```

## Viewing Achievements

### On Profile Page
- Navigate to `/profile`
- Scroll to "Achievements" section
- See all earned achievements with:
  - Badge emoji (🥉 🥈 🥇 💎)
  - Achievement name
  - Description
  - Date earned

### Achievement Counter
- Profile header shows total achievements count
- Quick stats sidebar displays achievement count

## Testing Achievements

### Test Scenario 1: First Steps
1. Create a new user
2. Check in to any destination
3. Go to profile → Should see "First Steps" achievement

### Test Scenario 2: Explorer
1. Check in to 5 different destinations
2. Go to profile → Should see "Explorer" achievement

### Test Scenario 3: Challenge Master
1. Submit and verify 5 challenges
2. Go to profile → Should see "Challenge Master" achievement

### Test Scenario 4: Master Traveler
1. Accumulate 5000 points (10 levels)
2. Go to profile → Should see "Master Traveler" achievement

## Troubleshooting

### Achievements Not Appearing
- **Check:** User has completed the required action
- **Verify:** Database has Achievement records
- **Reload:** Refresh profile page
- **Debug:** Check Flask console for errors

### Duplicate Achievements
- **Should not happen:** System prevents duplicates
- **If occurs:** Delete duplicate UserAchievement records manually

### Missing Achievement Definitions
- **Auto-created:** Achievements are created on first check
- **If missing:** Run app once to initialize

## Future Enhancements

Potential achievements to add:
- **Speed Racer** - Complete 3 challenges in one day
- **Social Butterfly** - Get 10 friends to join
- **Photographer** - Submit 20 photos
- **Globetrotter** - Visit destinations on 5 continents
- **Night Owl** - Check in between 10 PM - 6 AM
- **Early Bird** - Check in between 6 AM - 9 AM
- **Seasonal Explorer** - Visit destinations in all 4 seasons
