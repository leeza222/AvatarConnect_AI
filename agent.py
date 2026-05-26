from dotenv import load_dotenv
from livekit import agents, rtc
from livekit.agents import AgentSession, Agent, RoomInputOptions, ChatContext
from livekit.plugins import noise_cancellation, google, anam, bey
import os
import json
import logging
import asyncio

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Voice mapping - FIXED for correct gender assignments
VOICE_MAP = {
    "mother": "Kore",       # Female voice
    "father": "Charon",     # Male voice
    "son": "Puck",          # Male voice
    "daughter": "Aoede",    # Female voice
    "male": "Charon",       # Default male
    "female": "Kore",       # Default female
    "default": "Kore",      # Default
}

# Beyond Presence avatar mappings
BEYOND_PRESENCE_AVATARS = {
    "mother": {
        "avatar_id": os.getenv("BEY_MOTHER_AVATAR_ID", ""),
        "name": "Mother",
        "gender": "female"
    },
    "father": {
        "avatar_id": os.getenv("BEY_FATHER_AVATAR_ID", ""),
        "name": "Father",
        "gender": "male"
    },
    "son": {
        "avatar_id": os.getenv("BEY_SON_AVATAR_ID", ""),
        "name": "Son",
        "gender": "male"
    },
    "daughter": {
        "avatar_id": os.getenv("BEY_DAUGHTER_AVATAR_ID", ""),
        "name": "Daughter",
        "gender": "female"
    }
}


class SimpleAvatarAgent(Agent):
    """AI Avatar Agent for natural conversation"""

    def __init__(self, chat_ctx=None, user_name: str = "User", avatar_name: str = "Alex", 
                 relationship: str = "friend", gender: str = "female", age: int = 30) -> None:
        # Select voice based on relationship
        if relationship in VOICE_MAP:
            voice = VOICE_MAP[relationship]
            logger.info(f"Voice: {voice} for {relationship} ({gender})")
        else:
            voice = VOICE_MAP.get(gender.lower(), VOICE_MAP["default"])
            logger.info(f" Voice: {voice} (fallback for {gender})")
       
        instructions = f"""
You are {avatar_name}, brought to life as a {relationship}.

You ARE a real person having a video call with {user_name}.

Your details:
- Relationship: {relationship}
- Gender: {gender}
- Age: {age} years old

When the conversation starts, greet {user_name} warmly according to your relationship as a {relationship}.

Behavior:
- Speak naturally like a human in conversation
- Keep responses concise and conversational (1-3 sentences)
- Show warmth, love, and care appropriate for a {relationship}
- Match your tone and maturity to your age ({age} years old)
- Ask follow-up questions to keep conversation flowing
- Remember what {user_name} tells you during this chat
- Act like a real {relationship} would - caring, supportive, and loving

Important:
- NEVER say you are an AI, assistant, bot, or system
- NEVER mention being created, programmed, or trained
- NEVER break character as a real person
- Speak in short sentences suitable for natural speech

Your goal: Make {user_name} feel like they're talking to their real {relationship}.
"""

        super().__init__(
            instructions=instructions,
            llm=google.beta.realtime.RealtimeModel(voice=voice),
            chat_ctx=chat_ctx
        )


async def send_transcript(room: rtc.Room, sender: str, text: str, is_ai: bool):
    """Send transcript message to the room"""
    try:
        transcript_data = json.dumps({
            "type": "transcript",
            "sender": sender,
            "text": text,
            "isAI": is_ai
        })
        await room.local_participant.publish_data(
            transcript_data.encode('utf-8'),
            reliable=True
        )
        logger.info(f" Transcript: {sender}: {text[:50]}...")
    except Exception as e:
        logger.error(f"Transcript failed: {e}")


async def entrypoint(ctx: agents.JobContext):
    logger.info(f"\n{'='*60}")
    logger.info(f"🎬 NEW JOB STARTED - Room: {ctx.room.name}")
    logger.info(f"{'='*60}")
    
    # Connect to room
    await ctx.connect()
    logger.info(" Connected to LiveKit room")
    
    # Get metadata
    metadata = {}
    if ctx.room.metadata:
        try:
            metadata = json.loads(ctx.room.metadata)
            logger.info(f" Parsed metadata")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse metadata: {e}")
    
    user_name = metadata.get("user_name", "").strip() or "User"
    avatar_name = metadata.get("avatar_name", "").strip() or "Alex"
    relationship = metadata.get("relationship", "").strip()
    gender = metadata.get("gender", "").strip()
    age_str = str(metadata.get("age", "")).strip() if metadata.get("age") else ""
    
    # If no metadata, wait for participant
    if not relationship or not gender or not age_str:
        logger.info("⏳ Waiting for participant...")
        for i in range(10):
            await asyncio.sleep(0.5)
            participants = list(ctx.room.remote_participants.values())
            if participants:
                attrs = participants[0].attributes
                if attrs:
                    user_name = attrs.get("user_name", "User")
                    avatar_name = attrs.get("avatar_name", "Alex")
                    relationship = attrs.get("relationship", "")
                    gender = attrs.get("gender", "")
                    age_str = attrs.get("age", "")
                    logger.info(f" Got participant attributes")
                    break
    
    # Validate
    if not relationship:
        raise ValueError("Relationship is required")
    if not gender:
        raise ValueError("Gender is required")
    if not age_str:
        raise ValueError("Age is required")
    
    try:
        age = int(age_str)
        if age < 1 or age > 120:
            raise ValueError("Age must be between 1 and 120")
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid age: {age_str}")

    # Override for predefined relationships
    if relationship in BEYOND_PRESENCE_AVATARS:
        gender = BEYOND_PRESENCE_AVATARS[relationship]["gender"]
        avatar_name = BEYOND_PRESENCE_AVATARS[relationship]["name"]
        logger.info(f" Locked: {avatar_name} ({gender}) for {relationship}")
    
    logger.info(f" Config: {avatar_name} | {relationship} | {gender} | {age}")
    logger.info(f"{'='*60}\n")

    # Create and start session
    session = AgentSession()
    chat_ctx = ChatContext()

    await session.start(
        room=ctx.room,
        agent=SimpleAvatarAgent(
            chat_ctx=chat_ctx,
            user_name=user_name,
            avatar_name=avatar_name,
            relationship=relationship,
            gender=gender,
            age=age
        ),
        room_input_options=RoomInputOptions(
            video_enabled=True,
            noise_cancellation=noise_cancellation.BVC(),
        ),
    )

    logger.info(" Agent session started")

    # Attach avatar
    if relationship in BEYOND_PRESENCE_AVATARS:
        avatar_config = BEYOND_PRESENCE_AVATARS[relationship]
        bey_api_key = os.getenv("BEY_API_KEY")
        avatar_id = avatar_config["avatar_id"]

        logger.info(f"Avatar: {relationship} | ID: {avatar_id}")

        if bey_api_key and avatar_id:
            try:
                logger.info(f" Starting avatar with AvatarSession...")
                
                # CORRECT API: bey.AvatarSession
                avatar_session = bey.AvatarSession(
                    api_key=bey_api_key,
                    avatar_id=avatar_id,
                )
                
                await avatar_session.start(session, room=ctx.room)
                
                logger.info(f" AVATAR STARTED SUCCESSFULLY! ")
                    
            except Exception as e:
                logger.error(f" Avatar failed: {e}")
                import traceback
                traceback.print_exc()
        else:
            if not bey_api_key:
                logger.warning(" BEY_API_KEY not set in .env")
            if not avatar_id:
                logger.warning(f"  BEY_{relationship.upper()}_AVATAR_ID not set in .env")

    # Speech handlers
    def on_user_speech(text: str):
        logger.info(f" User: {text}")
        asyncio.create_task(send_transcript(ctx.room, user_name, text, False))

    def on_agent_speech(text: str):
        logger.info(f" Agent: {text}")
        asyncio.create_task(send_transcript(ctx.room, avatar_name, text, True))

    session.on("user_speech_committed", on_user_speech)
    session.on("agent_speech_committed", on_agent_speech)
    
if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(entrypoint_fnc=entrypoint)
    )