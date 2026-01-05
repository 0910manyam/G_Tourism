"""
Rarity Scoring Algorithm for Gamified Tourism
Rewards users more for visiting rare or less popular destinations
"""

import math

# Tuning weights
WEIGHTS = {
    'visits_count': 0.4,      # α: Lower visit count = higher rarity
    'distance': 0.2,          # β: Greater distance = higher rewards
    'rating': 0.2,            # γ: Lower rating (niche appeal) = higher rarity
    'category': 0.2           # δ: Category-specific weights
}

# Category weights (higher = more rewarding)
CATEGORY_WEIGHTS = {
    'adventure': 1.0,
    'cultural': 0.9,
    'nature': 0.95,
    'beach': 0.7,
    'island': 0.8,
    'historical': 1.0,
    'offbeat': 1.2,
    'default': 0.8
}


def normalize(value, min_val, max_val):
    """
    Normalize a value to 0-1 range
    Handles edge cases where min_val == max_val
    """
    if max_val <= min_val:
        return 0.5  # Default to middle value if no range
    return (value - min_val) / (max_val - min_val)


def get_category_weight(category):
    """Get weight multiplier for a destination category"""
    return CATEGORY_WEIGHTS.get(category, CATEGORY_WEIGHTS['default'])


def calculate_rarity_score(destination, all_visits_count, all_ratings, user_distance=None):
    """
    Calculate rarity score for a destination (0-1 scale)
    
    Args:
        destination: Destination model instance
        all_visits_count: List of visit counts from all destinations (for normalization)
        all_ratings: List of ratings from all destinations (for normalization)
        user_distance: Optional distance from user to destination (in km)
    
    Returns:
        float: Rarity score between 0 and 1
    """
    
    # Get destination metrics
    visits_count = len(destination.visits) if destination.visits else 0
    
    # Calculate average rating (default 3.5 if no visits)
    if destination.bookings and len(destination.bookings) > 0:
        rating_avg = sum(b.user_rating for b in destination.bookings if b.user_rating) / len([b for b in destination.bookings if b.user_rating])
    else:
        rating_avg = 3.5
    
    # Get min/max for normalization
    min_visits = min(all_visits_count) if all_visits_count else 0
    max_visits = max(all_visits_count) if all_visits_count else 1
    min_rating = min(all_ratings) if all_ratings else 1.0
    max_rating = max(all_ratings) if all_ratings else 5.0
    
    # Normalize visit count (lower visits = higher rarity)
    normalized_visits = normalize(visits_count, min_visits, max_visits)
    rarity_from_visits = 1 - normalized_visits  # Inverse: fewer visits = higher score
    
    # Normalize distance (higher distance = higher rarity bonus)
    if user_distance and user_distance > 0:
        # Assume max realistic distance is 10000 km
        normalized_distance = min(user_distance / 10000, 1.0)
    else:
        normalized_distance = 0.5  # Default middle value if no distance data
    
    # Normalize rating (lower rating = more niche/rare appeal)
    normalized_rating = normalize(rating_avg, min_rating, max_rating)
    rarity_from_rating = 1 - normalized_rating  # Inverse: niche appeal = higher
    
    # Category weight
    category_weight = get_category_weight(destination.category)
    normalized_category = min(category_weight / 1.2, 1.0)  # Normalize to 0-1
    
    # Calculate weighted rarity score
    rarity_score = (
        WEIGHTS['visits_count'] * rarity_from_visits +
        WEIGHTS['distance'] * normalized_distance +
        WEIGHTS['rating'] * rarity_from_rating +
        WEIGHTS['category'] * normalized_category
    )
    
    # Ensure score is between 0 and 1
    rarity_score = max(0, min(1, rarity_score))
    
    return rarity_score


def calculate_points_reward(destination, rarity_score, base_points=100, max_points=500):
    """
    Convert rarity score to points reward
    
    Args:
        destination: Destination model instance
        rarity_score: Rarity score (0-1)
        base_points: Minimum points (default 100)
        max_points: Maximum points (default 500)
    
    Returns:
        int: Points to reward user
    """
    
    # Apply offbeat bonus
    offbeat_multiplier = 1.5 if destination.is_offbeat else 1.0
    
    # Linear interpolation between base and max points
    points = base_points + (rarity_score * (max_points - base_points))
    
    # Apply offbeat bonus
    points = int(points * offbeat_multiplier)
    
    return min(points, max_points * 1.5)  # Cap at 1.5x max for offbeat destinations


def get_all_destinations_metrics(destinations):
    """
    Get normalized metrics for all destinations
    
    Args:
        destinations: List of Destination model instances
    
    Returns:
        dict: Contains all_visits_count and all_ratings lists
    """
    
    all_visits_count = [len(d.visits) if d.visits else 0 for d in destinations]
    
    all_ratings = []
    for d in destinations:
        if d.bookings and len(d.bookings) > 0:
            ratings = [b.user_rating for b in d.bookings if b.user_rating]
            if ratings:
                avg_rating = sum(ratings) / len(ratings)
                all_ratings.append(avg_rating)
            else:
                all_ratings.append(3.5)
        else:
            all_ratings.append(3.5)
    
    return {
        'all_visits_count': all_visits_count,
        'all_ratings': all_ratings
    }
