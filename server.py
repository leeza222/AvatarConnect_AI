from flask import Flask, render_template, request, jsonify
from livekit import api
import os
import json
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import uuid

load_dotenv()

app = Flask(__name__)

# Configuration
LIVEKIT_URL = os.getenv('LIVEKIT_URL')
LIVEKIT_API_KEY = os.getenv('LIVEKIT_API_KEY')
LIVEKIT_API_SECRET = os.getenv('LIVEKIT_API_SECRET')

# Upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Serve the main UI"""
    return render_template('index.html')


@app.route('/upload-image', methods=['POST'])
def upload_image():
    """
    Handle avatar image upload for Anam
    """
    try:
        if 'avatar_image' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['avatar_image']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Use PNG, JPG, or GIF'}), 400
        
        # Save with unique filename
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        
        file.save(filepath)
        
        return jsonify({
            'success': True,
            'filename': unique_filename,
            'filepath': filepath,
            'message': 'Image uploaded successfully'
        })
        
    except Exception as e:
        print(f"Error uploading image: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/get-token', methods=['POST'])
def get_token():
    try:
        data = request.get_json()
        
        # Extract values without defaults - user must provide them
        user_name = data.get('user_name', '').strip() or 'User'
        avatar_name = data.get('avatar_name', '').strip() or 'Alex'
        relationship = data.get('relationship', '').strip()
        gender = data.get('gender', '').strip()
        age_value = data.get('age', '').strip() if isinstance(data.get('age'), str) else data.get('age', '')
        
        # Validate required fields
        validation_errors = []
        
        if not relationship:
            validation_errors.append("Relationship is required")
        
        if not gender:
            validation_errors.append("Gender is required")
        
        if not age_value or age_value == '':
            validation_errors.append("Age is required")
        else:
            try:
                age = int(age_value)
                if age < 1 or age > 120:
                    validation_errors.append("Age must be between 1 and 120")
            except (ValueError, TypeError):
                validation_errors.append(f"Invalid age value: {age_value}")
        
        if validation_errors:
            error_message = "; ".join(validation_errors)
            print(f" VALIDATION ERROR: {error_message}")
            return jsonify({'error': error_message}), 400
        
        # Convert age to int after validation
        age = int(age_value)
        
        print(f"\n{'='*60}")
        print(f" SERVER RECEIVED:")
        print(f"   User: {user_name}")
        print(f"   Avatar: {avatar_name}")
        print(f"   Relationship: {relationship}")
        print(f"   Gender: {gender}")
        print(f"   Age: {age}")
        print(f"{'='*60}\n")
        
        # Validate avatar configuration based on relationship
        avatar_warnings = []
        
        if relationship in ['mother', 'father', 'son', 'daughter']:
            # Check Beyond Presence configuration
            bey_api_key = os.getenv('BEY_API_KEY')
            avatar_id_key = f'BEY_{relationship.upper()}_AVATAR_ID'
            avatar_id = os.getenv(avatar_id_key)
            
            if not bey_api_key:
                avatar_warnings.append(f"BEY_API_KEY not configured in .env")
            if not avatar_id:
                avatar_warnings.append(f"{avatar_id_key} not configured in .env")
                
            if avatar_warnings:
                print(f"  Avatar warnings for {relationship}:")
                for warning in avatar_warnings:
                    print(f"   - {warning}")
                print(f"   → Avatar will run in voice-only mode")
        
        elif relationship == 'create_avatar':
            # Check Anam configuration
            anam_api_key = os.getenv('ANAM_API_KEY')
            anam_avatar_id = os.getenv('ANAM_AVATAR_ID')
            
            if not anam_api_key:
                avatar_warnings.append("ANAM_API_KEY not configured in .env")
            if not anam_avatar_id:
                avatar_warnings.append("ANAM_AVATAR_ID not configured in .env")
                
            if avatar_warnings:
                print(f"  Avatar warnings for custom avatar:")
                for warning in avatar_warnings:
                    print(f"   - {warning}")
                print(f"   → Avatar will run in voice-only mode")
        
        else:
            # Invalid relationship type
            print(f" ERROR: Invalid relationship type '{relationship}'")
            print(f"   Valid options: mother, father, son, daughter, create_avatar")
            return jsonify({'error': f'Invalid relationship type: {relationship}'}), 400
        
        # Generate unique room name
        room_name = f"avatar-{uuid.uuid4()}"
        
        # Create room metadata (this is what the agent will read)
        room_metadata = {
            "user_name": user_name,
            "avatar_name": avatar_name,
            "relationship": relationship,
            "gender": gender,
            "age": age
        }
        
        print(f" ROOM METADATA CREATED:")
        print(f"   {json.dumps(room_metadata, indent=2)}\n")
        
        # Create access token with attributes that the agent can read
        token = api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        token.with_identity(user_name)
        token.with_name(user_name)
        
        # Grant permissions
        token.with_grants(api.VideoGrants(
            room_join=True,
            room=room_name,
            room_create=True,
            can_publish=True,
            can_subscribe=True,
        ))
        
        # Set attributes that will be available to the agent
        # The agent can read these from participant attributes
        token.with_attributes({
            "user_name": user_name,
            "avatar_name": avatar_name,
            "relationship": relationship,
            "gender": gender,
            "age": str(age)
        })
        
        jwt_token = token.to_jwt()
        
        print(f" Token created with attributes\n")
        
        response_data = {
            'token': jwt_token,
            'url': LIVEKIT_URL,
            'room_name': room_name,
            'metadata': room_metadata
        }
        
        if avatar_warnings:
            response_data['warnings'] = avatar_warnings
        
        return jsonify(response_data)
        
    except Exception as e:
        print(f" Error generating token: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/check-avatar-config', methods=['GET'])
def check_avatar_config():
    """Check which avatar services are configured"""
    config_status = {
        'beyond_presence': {
            'configured': bool(os.getenv('BEY_API_KEY')),
            'avatars': {
                'mother': bool(os.getenv('BEY_MOTHER_AVATAR_ID')),
                'father': bool(os.getenv('BEY_FATHER_AVATAR_ID')),
                'son': bool(os.getenv('BEY_SON_AVATAR_ID')),
                'daughter': bool(os.getenv('BEY_DAUGHTER_AVATAR_ID'))
            }
        },
        'anam': {
            'configured': bool(os.getenv('ANAM_API_KEY') and os.getenv('ANAM_AVATAR_ID'))
        }
    }
    
    return jsonify(config_status)


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'livekit_configured': bool(LIVEKIT_URL and LIVEKIT_API_KEY and LIVEKIT_API_SECRET)
    })


if __name__ == '__main__':
    print("\n" + "="*60)
    print(" AI Avatar Chat Server")
    print("="*60)
    
    # Check LiveKit configuration
    if not all([LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET]):
        print(" ERROR: LiveKit credentials not configured")
        print("   Please set in .env:")
        print("   - LIVEKIT_URL")
        print("   - LIVEKIT_API_KEY")
        print("   - LIVEKIT_API_SECRET")
    else:
        print(" LiveKit configured")
        print(f"   URL: {LIVEKIT_URL}")
    
    # Check avatar configurations
    print("\n Avatar Configuration Status:")
    
    # Beyond Presence
    bey_configured = bool(os.getenv('BEY_API_KEY'))
    print(f"\n   Beyond Presence (Family Members):")
    print(f"   {'' if bey_configured else ''} BEY_API_KEY: {'Set' if bey_configured else 'Not set'}")
    
    for role in ['mother', 'father', 'son', 'daughter']:
        key = f'BEY_{role.upper()}_AVATAR_ID'
        configured = bool(os.getenv(key))
        print(f"   {'' if configured else ''} {key}: {'Set' if configured else 'Not set'}")
    
    # Anam
    anam_configured = bool(os.getenv('ANAM_API_KEY') and os.getenv('ANAM_AVATAR_ID'))
    print(f"\n   Anam (Custom Avatars):")
    print(f"   {'' if os.getenv('ANAM_API_KEY') else ''} ANAM_API_KEY: {'Set' if os.getenv('ANAM_API_KEY') else 'Not set'}")
    print(f"   {'' if os.getenv('ANAM_AVATAR_ID') else ''} ANAM_AVATAR_ID: {'Set' if os.getenv('ANAM_AVATAR_ID') else 'Not set'}")
    
    if not bey_configured and not anam_configured:
        print("\n  WARNING: No avatar services configured!")
        print("   The app will run in voice-only mode.")
        print("   To enable avatars, configure:")
        print("   - Beyond Presence: BEY_API_KEY + BEY_<ROLE>_AVATAR_ID")
        print("   - OR Anam: ANAM_API_KEY + ANAM_AVATAR_ID")
    
    print("\n" + "="*60)
    print(" Starting Flask server on http://localhost:5000")
    print("="*60)
    print("\n  IMPORTANT: Make sure to run the agent in another terminal:")
    print("   python agent.py dev")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)