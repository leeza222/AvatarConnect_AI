"""
Verify Beyond Presence Avatar IDs
This script checks if the avatar IDs in .env are correctly mapped to genders
"""

import os
from dotenv import load_dotenv

load_dotenv()

print("\n" + "="*70)
print(" BEYOND PRESENCE AVATAR ID VERIFICATION")
print("="*70)

EXPECTED_MAPPING = {
    "BEY_MOTHER_AVATAR_ID": {
        "relationship": "mother",
        "expected_gender": "female",
        "value": os.getenv("BEY_MOTHER_AVATAR_ID", "")
    },
    "BEY_FATHER_AVATAR_ID": {
        "relationship": "father",
        "expected_gender": "male",
        "value": os.getenv("BEY_FATHER_AVATAR_ID", "")
    },
    "BEY_SON_AVATAR_ID": {
        "relationship": "son",
        "expected_gender": "male",
        "value": os.getenv("BEY_SON_AVATAR_ID", "")
    },
    "BEY_DAUGHTER_AVATAR_ID": {
        "relationship": "daughter",
        "expected_gender": "female",
        "value": os.getenv("BEY_DAUGHTER_AVATAR_ID", "")
    }
}

print("\n Current Avatar ID Configuration:\n")

all_correct = True
for key, info in EXPECTED_MAPPING.items():
    status = "" if info["value"] else ""
    print(f"{status} {key}")
    print(f"   Relationship: {info['relationship']}")
    print(f"   Expected Gender: {info['expected_gender']}")
    print(f"   Avatar ID: {info['value'] if info['value'] else 'NOT SET'}")
    print()
    
    if not info["value"]:
        all_correct = False

print("="*70)

if all_correct:
    print(" All avatar IDs are configured!")
    print("\n IMPORTANT: Verify each avatar ID matches the correct gender:")
    print("   - Go to Beyond Presence dashboard")
    print("   - Check each avatar ID to confirm gender")
    print("   - If Father shows female face, the ID is WRONG!")
    print("\n If you see wrong gender for any role:")
    print("   1. Log in to Beyond Presence")
    print("   2. Find the CORRECT avatar ID for that gender/role")
    print("   3. Update .env with the correct ID")
    print("   4. Restart both server and agent")
else:
    print(" Some avatar IDs are missing!")
    print("   Please set all avatar IDs in .env file")

print("\n" + "="*70)
print(" Example .env configuration:")
print("="*70)
print("""
BEY_API_KEY=your_bey_api_key_here
BEY_MOTHER_AVATAR_ID=<female-avatar-id-from-dashboard>
BEY_FATHER_AVATAR_ID=<male-avatar-id-from-dashboard>
BEY_SON_AVATAR_ID=<male-avatar-id-from-dashboard>
BEY_DAUGHTER_AVATAR_ID=<female-avatar-id-from-dashboard>
""")
print("="*70)

print("\n THE ISSUE:")
print("   If Father relationship shows female face, the BEY_FATHER_AVATAR_ID")
print("   in your .env is pointing to a FEMALE avatar in Beyond Presence.")
print("\n THE FIX:")
print("   1. Go to your Beyond Presence dashboard")
print("   2. Find or create a MALE avatar")
print("   3. Copy that avatar's ID")
print("   4. Update BEY_FATHER_AVATAR_ID=<that-male-avatar-id>")
print("   5. Restart server.py and agent.py")
print("\n" + "="*70 + "\n")