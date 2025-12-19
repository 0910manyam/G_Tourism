# How to Refresh the Database

When you add new destinations or make changes to sample data, you need to reset the database so it reinitializes with the new data.

## Quick Steps

### Option 1: Delete Database File (Recommended)

1. **Stop the Flask app** (press Ctrl+C in terminal)

2. **Delete the database file:**
   ```bash
   rm gamified_tourism.db
   ```

3. **Restart the app:**
   ```bash
   python3 app.py
   ```

The app will automatically create a new database and populate it with all sample data including your new destination.

### Option 2: Using Python Shell

```bash
python3 -c "
import os
from app import app, db
with app.app_context():
    db.drop_all()
    db.create_all()
    from app import init_sample_data
    init_sample_data()
"
```

## What Happens When You Refresh

1. ✅ All old data is deleted
2. ✅ Database schema is recreated
3. ✅ All 49 destinations are loaded (including Madeira)
4. ✅ Sample challenges are created
5. ✅ Achievements are initialized
6. ✅ All users are deleted (fresh start)

## Important Notes

- **You will lose all user data** (accounts, visits, points, achievements)
- **Only do this during development**, not in production
- **Sample challenges** are only added for destinations 1-3
- **To add more challenges**, edit the `challenges_data` list in `init_sample_data()`

## Verifying Changes

After refreshing:

1. Go to http://127.0.0.1:5003
2. Click "Explore"
3. Filter by "Beach" category
4. **Madeira** should appear in the list
5. Click on it to see:
   - Name: Madeira
   - Location: Madeira, Portugal
   - Points: 200
   - Category: Beach
   - Offbeat: Yes (marked as hidden gem)

## Troubleshooting

### Changes Still Not Showing

**Problem:** Database file still exists
**Solution:** Make sure you deleted `gamified_tourism.db` before restarting

### "Database is locked" Error

**Problem:** App is still running
**Solution:** Stop the app first (Ctrl+C), then delete the database

### Madeira Not Appearing

**Problem:** Syntax error in destination entry
**Solution:** Check that the entry has:
- Proper quotes around all strings
- Commas between all fields
- Correct latitude/longitude format

## Adding More Destinations

To add more destinations:

1. Edit `app.py` in the `init_sample_data()` function
2. Add your destination to the `sample_destinations` list
3. Delete the database file
4. Restart the app

Example format:
```python
{
    'name': 'Your Destination',
    'description': 'Description here',
    'location': 'City, Country',
    'latitude': 0.0000,
    'longitude': 0.0000,
    'category': 'adventure|cultural|nature|beach',
    'image_url': 'https://images.unsplash.com/...',
    'points_reward': 100,
    'is_offbeat': False
}
```
