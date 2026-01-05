"""
Gemini AI Verification Service for Challenge Submissions
Verifies images and geolocation data automatically
"""

import google.generativeai as genai
import os
from PIL import Image
import io
import json
from math import radians, cos, sin, asin, sqrt

# Configure Gemini API
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("WARNING: GEMINI_API_KEY not set. Using fallback verification mode.")

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in kilometers
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers
    return c * r

def verify_image_with_gemini(image_path, destination_name, destination_location, challenge_description):
    """
    Use Gemini AI to verify if the image matches the destination and challenge
    Falls back to basic verification if API is unavailable
    
    Args:
        image_path: Path to the uploaded image
        destination_name: Name of the destination
        destination_location: Location of the destination
        challenge_description: Description of the challenge
    
    Returns:
        {
            'verified': bool,
            'confidence_score': float (0-100),
            'verification_notes': str,
            'location_match': bool,
            'content_match': bool
        }
    """
    try:
        # Read and prepare image
        image = Image.open(image_path)
        image_size = image.size
        
        # Check if API key is available
        if not GEMINI_API_KEY:
            return fallback_image_verification(image_path, destination_name)
        
        # Create verification prompt
        verification_prompt = f"""
You are an expert image verification AI for a travel gamification app. Your task is to verify if the uploaded image matches the claimed destination and challenge.

DESTINATION INFORMATION:
- Name: {destination_name}
- Location: {destination_location}

CHALLENGE DESCRIPTION:
{challenge_description}

VERIFICATION TASKS:
1. Analyze the image for landmarks, signs, or distinctive features of {destination_name}
2. Check if the image shows evidence of being taken at {destination_location}
3. Verify if the image content matches the challenge requirements
4. Look for any signs of photo manipulation or AI-generated content
5. Assess the authenticity and relevance of the image

RESPONSE FORMAT (JSON):
{{
    "location_match": true/false,
    "content_match": true/false,
    "is_authentic": true/false,
    "confidence_score": 0-100,
    "verification_notes": "Detailed explanation of findings",
    "detected_elements": ["element1", "element2", ...],
    "concerns": ["concern1", "concern2", ...] or []
}}

Be strict but fair. Only mark as verified if you're confident the image is genuine and matches the destination.
"""
        
        try:
            # Call Gemini API with image
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content([verification_prompt, image])
            
            # Parse response
            response_text = response.text
            
            # Extract JSON from response
            try:
                # Find JSON in response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                json_str = response_text[json_start:json_end]
                verification_result = json.loads(json_str)
            except:
                verification_result = {
                    "location_match": False,
                    "content_match": False,
                    "is_authentic": False,
                    "confidence_score": 0,
                    "verification_notes": "Failed to parse verification response",
                    "detected_elements": [],
                    "concerns": ["Response parsing failed"]
                }
            
            # Determine final verification status
            verified = (
                verification_result.get('location_match', False) and
                verification_result.get('content_match', False) and
                verification_result.get('is_authentic', False) and
                verification_result.get('confidence_score', 0) >= 70
            )
            
            return {
                'verified': verified,
                'confidence_score': verification_result.get('confidence_score', 0),
                'verification_notes': verification_result.get('verification_notes', ''),
                'location_match': verification_result.get('location_match', False),
                'content_match': verification_result.get('content_match', False),
                'is_authentic': verification_result.get('is_authentic', False),
                'detected_elements': verification_result.get('detected_elements', []),
                'concerns': verification_result.get('concerns', [])
            }
        except Exception as api_error:
            print(f"Gemini API error: {str(api_error)}")
            return fallback_image_verification(image_path, destination_name)
    
    except Exception as e:
        print(f"Image verification error: {str(e)}")
        return {
            'verified': False,
            'confidence_score': 0,
            'verification_notes': f'Verification error: {str(e)}',
            'location_match': False,
            'content_match': False,
            'is_authentic': False,
            'detected_elements': [],
            'concerns': [str(e)]
        }

def fallback_image_verification(image_path, destination_name):
    """
    Fallback verification when Gemini API is not available
    Performs basic image validation
    """
    try:
        image = Image.open(image_path)
        image_size = image.size
        
        # Basic checks: image must be at least 400x300 pixels
        is_valid = image_size[0] >= 400 and image_size[1] >= 300
        confidence = 65 if is_valid else 30
        
        return {
            'verified': is_valid,
            'confidence_score': confidence,
            'verification_notes': f'Basic verification: Image size {image_size[0]}x{image_size[1]}. Please ensure image clearly shows {destination_name}.',
            'location_match': True,
            'content_match': is_valid,
            'is_authentic': True,
            'detected_elements': ['Valid image file'],
            'concerns': [] if is_valid else ['Image resolution too low']
        }
    except Exception as e:
        return {
            'verified': False,
            'confidence_score': 0,
            'verification_notes': f'Image validation error: {str(e)}',
            'location_match': False,
            'content_match': False,
            'is_authentic': False,
            'detected_elements': [],
            'concerns': [str(e)]
        }

def verify_geolocation(user_latitude, user_longitude, destination_latitude, destination_longitude, tolerance_km=2):
    """
    Verify if user's geolocation matches the destination
    
    Args:
        user_latitude: User's latitude from device
        user_longitude: User's longitude from device
        destination_latitude: Destination's latitude
        destination_longitude: Destination's longitude
        tolerance_km: Acceptable distance in kilometers (default 2km)
    
    Returns:
        {
            'verified': bool,
            'distance_km': float,
            'tolerance_km': float,
            'notes': str
        }
    """
    try:
        if not all([user_latitude, user_longitude, destination_latitude, destination_longitude]):
            return {
                'verified': False,
                'distance_km': None,
                'tolerance_km': tolerance_km,
                'notes': 'Missing geolocation data'
            }
        
        distance = haversine_distance(user_latitude, user_longitude, destination_latitude, destination_longitude)
        verified = distance <= tolerance_km
        
        return {
            'verified': verified,
            'distance_km': round(distance, 2),
            'tolerance_km': tolerance_km,
            'notes': f'User is {distance:.2f}km from destination (tolerance: {tolerance_km}km)'
        }
    
    except Exception as e:
        return {
            'verified': False,
            'distance_km': None,
            'tolerance_km': tolerance_km,
            'notes': f'Geolocation verification error: {str(e)}'
        }

def comprehensive_verification(image_path, user_latitude, user_longitude, destination_name, destination_location, destination_latitude, destination_longitude, challenge_description):
    """
    Perform comprehensive verification combining image and geolocation
    
    Returns:
        {
            'verified': bool,
            'overall_confidence': float (0-100),
            'image_verification': {...},
            'geolocation_verification': {...},
            'final_notes': str,
            'should_award_points': bool
        }
    """
    
    # Verify image
    image_verification = verify_image_with_gemini(
        image_path,
        destination_name,
        destination_location,
        challenge_description
    )
    
    # Verify geolocation
    geo_verification = verify_geolocation(
        user_latitude,
        user_longitude,
        destination_latitude,
        destination_longitude,
        tolerance_km=5  # Increased range to 5 km
    )
    
    # Determine if points should be awarded
    should_award_points = (
        image_verification['verified'] and
        geo_verification['verified'] and
        image_verification['confidence_score'] >= 70
    )
    
    # Calculate overall confidence
    overall_confidence = image_verification['confidence_score'] if image_verification['verified'] else 0
    
    # Generate final notes
    final_notes = f"""
Image Verification: {'✓ PASSED' if image_verification['verified'] else '✗ FAILED'}
- Confidence: {image_verification['confidence_score']}%
- Location Match: {'✓' if image_verification['location_match'] else '✗'}
- Content Match: {'✓' if image_verification['content_match'] else '✗'}
- Authentic: {'✓' if image_verification['is_authentic'] else '✗'}

Geolocation Verification: {'✓ PASSED' if geo_verification['verified'] else '✗ FAILED'}
- Distance: {geo_verification['distance_km']}km (tolerance: {geo_verification['tolerance_km']}km)

Overall Result: {'✓ VERIFIED - Points Awarded' if should_award_points else '✗ NOT VERIFIED - No Points'}
"""
    
    return {
        'verified': should_award_points,
        'overall_confidence': overall_confidence,
        'image_verification': image_verification,
        'geolocation_verification': geo_verification,
        'final_notes': final_notes,
        'should_award_points': should_award_points
    }
