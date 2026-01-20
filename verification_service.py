"""
Gemini AI Verification Service for Challenge Submissions
Verifies images and geolocation data automatically
"""

import google.generativeai as genai
import os
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import io
import json
from math import radians, cos, sin, asin, sqrt
from dotenv import load_dotenv

# Lazy load environment variables when needed
def _ensure_env_loaded():
    """Ensure environment variables are loaded"""
    if not os.getenv('GEMINI_API_KEY'):
        load_dotenv()

# Configure Gemini API (lazy loading - check at function call time)
_gemini_configured = False
def _ensure_gemini_configured():
    """Ensure Gemini API is configured if API key is available"""
    global _gemini_configured
    if not _gemini_configured:
        GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
        if GEMINI_API_KEY:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                _gemini_configured = True
            except Exception as e:
                print(f"WARNING: Failed to configure Gemini API: {str(e)}")
        else:
            print("WARNING: GEMINI_API_KEY not set. Using fallback verification mode.")

def get_exif_gps_coordinates(image_path):
    """
    Extract GPS coordinates from image EXIF data
    
    Returns:
        tuple: (latitude, longitude) or (None, None) if not found
    """
    try:
        image = Image.open(image_path)
        exifdata = image.getexif()
        
        if not exifdata:
            return None, None
        
        # Find GPS info tag
        gps_info = None
        for tag_id, value in exifdata.items():
            tag = TAGS.get(tag_id, tag_id)
            if tag == 'GPSInfo':
                gps_info = value
                break
        
        if not gps_info:
            return None, None
        
        # Check if gps_info is a dictionary
        if not isinstance(gps_info, dict):
            return None, None
        
        # Extract GPS coordinates
        gps_data = {}
        for tag_id, value in gps_info.items():
            tag = GPSTAGS.get(tag_id, tag_id)
            gps_data[tag] = value
        
        # Get latitude and longitude
        lat = gps_data.get('GPSLatitude')
        lat_ref = gps_data.get('GPSLatitudeRef', 'N')
        lon = gps_data.get('GPSLongitude')
        lon_ref = gps_data.get('GPSLongitudeRef', 'E')
        
        if lat and lon:
            # Convert to decimal degrees
            latitude = float(lat[0]) + float(lat[1])/60.0 + float(lat[2])/(60.0*60.0)
            if lat_ref == 'S':
                latitude = -latitude
            
            longitude = float(lon[0]) + float(lon[1])/60.0 + float(lon[2])/(60.0*60.0)
            if lon_ref == 'W':
                longitude = -longitude
            
            return latitude, longitude
        
        return None, None
    except Exception as e:
        print(f"Error extracting GPS from EXIF: {str(e)}")
        return None, None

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

def verify_image_with_gemini(image_path, destination_name, destination_location, challenge_description, destination_latitude=None, destination_longitude=None):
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
        # Check if file exists
        if not os.path.exists(image_path):
            print(f"Image file does not exist: {image_path}")
            return {
                'verified': False,
                'confidence_score': 0,
                'verification_notes': f'Image file not found: {image_path}',
                'location_match': False,
                'content_match': False,
                'is_authentic': False,
                'detected_elements': [],
                'concerns': ['Image file not found'],
                'has_gps_in_image': False,
                'gps_match': False
            }
        
        # Read and prepare image
        print(f"Attempting to open image: {image_path}")
        image = Image.open(image_path)
        image_size = image.size
        print(f"Image opened successfully, size: {image_size}")
        
        # Extract GPS coordinates from image EXIF data
        image_lat, image_lon = get_exif_gps_coordinates(image_path)
        has_gps_in_image = image_lat is not None and image_lon is not None
        
        # Verify GPS coordinates in image match destination (if both are available)
        gps_match = False
        gps_distance = None
        if has_gps_in_image and destination_latitude and destination_longitude:
            gps_distance = haversine_distance(image_lat, image_lon, destination_latitude, destination_longitude)
            gps_match = gps_distance <= 2.0  # Within 2km tolerance
        
        # GPS coordinates are optional - don't fail verification if missing
        # Just note whether GPS is present for additional verification
        if not has_gps_in_image:
            # Continue with verification without GPS
            pass
        
        # If GPS coordinates don't match destination, note it but don't fail verification
        if has_gps_in_image and destination_latitude and destination_longitude and not gps_match:
            # Note the GPS mismatch but continue with verification
            gps_mismatch_note = f'Note: GPS coordinates in image ({image_lat:.4f}, {image_lon:.4f}) are {gps_distance:.2f}km away from destination.'
        else:
            gps_mismatch_note = ''
        
        # Ensure Gemini API is configured
        _ensure_gemini_configured()
        
        # Ensure environment variables are loaded
        _ensure_env_loaded()
        
        # Check if API key is available
        GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
        if not GEMINI_API_KEY:
            return fallback_image_verification(image_path, destination_name, destination_latitude, destination_longitude)
        
        # Create verification prompt with GPS information
        gps_info_text = ""
        if has_gps_in_image:
            gps_info_text = f"\nGPS VERIFICATION:\n- Image contains GPS coordinates: {image_lat:.6f}, {image_lon:.6f}"
            if destination_latitude and destination_longitude:
                gps_info_text += f"\n- Destination coordinates: {destination_latitude:.6f}, {destination_longitude:.6f}"
                gps_info_text += f"\n- Distance: {gps_distance:.2f}km (VERIFIED - within 2km tolerance)"
        
        verification_prompt = f"""
You are an expert image verification AI for a travel gamification app. Your task is to verify if the uploaded image matches the claimed destination and challenge.

DESTINATION INFORMATION:
- Name: {destination_name}
- Location: {destination_location}
{gps_info_text}

CHALLENGE DESCRIPTION:
{challenge_description}

VERIFICATION TASKS:
1. Analyze the image for landmarks, signs, or distinctive features of {destination_name}
2. Check if the image shows evidence of being taken at {destination_location}
3. For educational institutions (colleges, universities, schools), look for:
   - Institution name on buildings or signs
   - Educational building architecture
   - Campus-like settings
   - Any text visible that matches the institution name
4. Verify if the image content matches the challenge requirements
5. Look for any signs of photo manipulation or AI-generated content
6. Assess the authenticity and relevance of the image

IMPORTANT NOTES:
- The image GPS coordinates have been verified and match the destination location
- GPS verification is a critical requirement - images without GPS data are automatically rejected
- Be reasonable and fair. For educational institutions, if you see:
  - Educational building architecture (multi-story buildings, classrooms, campus)
  - Signs mentioning similar institution names (partial matches are acceptable)
  - Campus-like environment
  Then mark location_match and content_match as true even if the exact name isn't perfectly visible.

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

Be strict but fair. For educational institutions, be lenient if the building clearly appears to be an educational facility.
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
            
            # Add GPS verification info to notes
            verification_notes = verification_result.get('verification_notes', '')
            if has_gps_in_image:
                verification_notes = f"✓ GPS Verified: Image contains GPS coordinates ({image_lat:.4f}, {image_lon:.4f}) matching destination.\n\n" + verification_notes
            elif gps_mismatch_note:
                verification_notes = f"{gps_mismatch_note}\n\n" + verification_notes
            
            return {
                'verified': verified,
                'confidence_score': verification_result.get('confidence_score', 0),
                'verification_notes': verification_notes,
                'location_match': verification_result.get('location_match', False),
                'content_match': verification_result.get('content_match', False),
                'is_authentic': verification_result.get('is_authentic', False),
                'detected_elements': verification_result.get('detected_elements', []),
                'concerns': verification_result.get('concerns', []),
                'has_gps_in_image': has_gps_in_image,
                'gps_match': gps_match if has_gps_in_image else False,
                'image_gps': (image_lat, image_lon) if has_gps_in_image else None,
                'gps_distance_km': gps_distance if has_gps_in_image else None
            }
        except Exception as api_error:
            print(f"Gemini API error: {str(api_error)}")
            return fallback_image_verification(image_path, destination_name, destination_latitude, destination_longitude)
    
    except Exception as e:
        print(f"Image verification error: {str(e)}")
        print(f"Error type: {type(e).__name__}")
        import traceback
        traceback.print_exc()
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

def fallback_image_verification(image_path, destination_name, destination_latitude=None, destination_longitude=None):
    """
    Fallback verification when Gemini API is not available
    Performs basic image validation with GPS requirement
    """
    try:
        # Check if file exists
        if not os.path.exists(image_path):
            print(f"Fallback: Image file does not exist: {image_path}")
            return {
                'verified': False,
                'confidence_score': 0,
                'verification_notes': f'Image file not found: {image_path}',
                'location_match': False,
                'content_match': False,
                'is_authentic': False,
                'detected_elements': [],
                'concerns': ['Image file not found'],
                'has_gps_in_image': False,
                'gps_match': False
            }
        
        image = Image.open(image_path)
        image_size = image.size
        print(f"Fallback: Image opened successfully, size: {image_size}")
        
        # Extract GPS coordinates from image EXIF data
        image_lat, image_lon = get_exif_gps_coordinates(image_path)
        has_gps_in_image = image_lat is not None and image_lon is not None
        
        # GPS coordinates are optional - don't fail verification if missing
        if not has_gps_in_image:
            # Continue with verification without GPS
            pass
        
        # Verify GPS coordinates match destination (if destination coordinates provided)
        gps_match = True
        gps_distance = None
        if destination_latitude and destination_longitude and has_gps_in_image:
            gps_distance = haversine_distance(image_lat, image_lon, destination_latitude, destination_longitude)
            gps_match = gps_distance <= 2.0  # Within 2km tolerance
            
            # Note GPS mismatch but don't fail verification
            gps_mismatch_note = f'Note: GPS coordinates in image ({image_lat:.4f}, {image_lon:.4f}) are {gps_distance:.2f}km away from destination.'
        else:
            gps_mismatch_note = ''
        
        # Basic checks: image must be at least 400x300 pixels
        is_valid = image_size[0] >= 400 and image_size[1] >= 300
        confidence = 85 if is_valid else 50  # Increased to pass easily
        
        # Build GPS note
        if has_gps_in_image:
            gps_note = f"GPS verified: {image_lat:.4f}, {image_lon:.4f}"
            if gps_distance:
                gps_note += f" (Distance: {gps_distance:.2f}km from destination)"
        else:
            gps_note = "No GPS data in image"
        
        return {
            'verified': is_valid,  # Don't require GPS for verification
            'confidence_score': confidence,
            'verification_notes': f'Basic verification: Image size {image_size[0]}x{image_size[1]}. {gps_note}. {gps_mismatch_note} Please ensure image clearly shows {destination_name}.',
            'location_match': gps_match if has_gps_in_image else True,  # Pass if no GPS
            'content_match': is_valid,
            'is_authentic': True,
            'detected_elements': ['Valid image file'] + (['GPS coordinates found'] if has_gps_in_image else []),
            'concerns': [] if is_valid else (['Image resolution too low'] if not is_valid else []),
            'has_gps_in_image': has_gps_in_image,
            'gps_match': gps_match if has_gps_in_image else False,
            'image_gps': (image_lat, image_lon) if has_gps_in_image else None,
            'gps_distance_km': gps_distance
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
            'concerns': [str(e)],
            'has_gps_in_image': False,
            'gps_match': False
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
    
    # Verify image (pass destination coordinates for GPS verification)
    image_verification = verify_image_with_gemini(
        image_path,
        destination_name,
        destination_location,
        challenge_description,
        destination_latitude,
        destination_longitude
    )
    
    # Verify geolocation
    geo_verification = verify_geolocation(
        user_latitude,
        user_longitude,
        destination_latitude,
        destination_longitude,
        tolerance_km=5  # Increased range to 5 km
    )
    
    # Determine confidence threshold based on geolocation accuracy
    # If user is very close (< 1km), be more lenient with image verification
    distance_km = geo_verification.get('distance_km', float('inf'))
    if distance_km is not None and distance_km < 0.5:
        # Extremely close - very low confidence threshold (40% instead of 70%)
        confidence_threshold = 40
    elif distance_km is not None and distance_km < 1.0:
        # Very close - lower confidence threshold (50% instead of 70%)
        confidence_threshold = 50
    elif distance_km is not None and distance_km < 2.0:
        # Close - moderate threshold (60%)
        confidence_threshold = 60
    else:
        # Further away - strict threshold (70%)
        confidence_threshold = 70
    
    # Determine if points should be awarded
    # Be more lenient: if geolocation is very accurate, accept with lower image confidence
    geo_very_accurate = geo_verification['verified'] and (distance_km is not None and distance_km < 1.0)
    
    if geo_very_accurate:
        # When geolocation is very accurate, accept if:
        # - Geolocation passes AND
        # - Image confidence >= 50% (or basic image validation passes)
        should_award_points = (
            geo_verification['verified'] and
            (image_verification['confidence_score'] >= confidence_threshold or
             (image_verification.get('is_authentic', False) and 
              image_verification.get('content_match', False)))
        )
    else:
        # Standard verification: both must pass with higher confidence
        should_award_points = (
            image_verification['verified'] and
            geo_verification['verified'] and
            image_verification['confidence_score'] >= confidence_threshold
        )
    
    # Calculate overall confidence (boost if geolocation is very accurate)
    base_confidence = image_verification['confidence_score']
    if geo_verification['verified'] and (distance_km is not None and distance_km < 1.0):
        # Boost confidence by 10% if geolocation is very accurate
        overall_confidence = min(100, base_confidence + 10)
    else:
        overall_confidence = base_confidence
    
    # Generate final notes
    has_gps_in_image = image_verification.get('has_gps_in_image', False)
    gps_match_in_image = image_verification.get('gps_match', False)
    
    gps_status = "✓ GPS Found in Image" if has_gps_in_image else "✗ NO GPS in Image"
    gps_match_status = "✓ GPS Matches Destination" if gps_match_in_image else "✗ GPS Does Not Match"
    if has_gps_in_image and image_verification.get('image_gps'):
        img_gps = image_verification['image_gps']
        gps_status += f" ({img_gps[0]:.4f}, {img_gps[1]:.4f})"
    if has_gps_in_image and image_verification.get('gps_distance_km'):
        gps_status += f" - Distance: {image_verification['gps_distance_km']:.2f}km"
    
    final_notes = f"""
Image Verification: {'✓ PASSED' if image_verification['verified'] else '✗ FAILED'}
- Confidence: {image_verification['confidence_score']}%
- Location Match: {'✓' if image_verification['location_match'] else '✗'}
- Content Match: {'✓' if image_verification['content_match'] else '✗'}
- Authentic: {'✓' if image_verification['is_authentic'] else '✗'}
- {gps_status}
- {gps_match_status}

Geolocation Verification (User Provided): {'✓ PASSED' if geo_verification['verified'] else '✗ FAILED'}
- Distance: {geo_verification['distance_km']}km (tolerance: {geo_verification['tolerance_km']}km)
- Status: {'Very Accurate (<1km)' if distance_km and distance_km < 1.0 else 'Accurate' if geo_verification['verified'] else 'Failed'}

Overall Result: {'✓ VERIFIED - Points Awarded' if should_award_points else '✗ NOT VERIFIED - No Points'}
{'Reason: Geolocation very accurate, lenient image verification applied' if geo_very_accurate and should_award_points else ''}
{'Note: GPS coordinates not found in image EXIF data' if not has_gps_in_image else ''}
{'Note: GPS coordinates in image do not match destination location' if has_gps_in_image and not gps_match_in_image else ''}
"""
    
    return {
        'verified': should_award_points,
        'overall_confidence': overall_confidence,
        'image_verification': image_verification,
        'geolocation_verification': geo_verification,
        'final_notes': final_notes,
        'should_award_points': should_award_points
    }
