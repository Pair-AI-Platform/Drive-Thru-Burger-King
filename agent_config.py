"""Configuration for drive-thru agent."""

from database import COMMON_INSTRUCTIONS, menu_instructions

from livekit.plugins import elevenlabs, openai, silero


def build_instructions(userdata):
    """Build agent instructions from menu items."""
    instructions = COMMON_INSTRUCTIONS
    
    # Add drinks section
    if userdata.drink_items:
        instructions += "\n\n" + menu_instructions("drinks", items=userdata.drink_items)
    
    # Add combo meals section
    if userdata.combo_items:
        instructions += "\n\n" + menu_instructions("combo_meals", items=userdata.combo_items)
    
    # Add kids meals section
    if userdata.happy_items:
        instructions += "\n\n" + menu_instructions("kids_meals", items=userdata.happy_items)
    
    # Add regular items section
    if userdata.regular_items:
        instructions += "\n\n" + menu_instructions("regular_items", items=userdata.regular_items)
    
    # Add sauces section
    if userdata.sauce_items:
        instructions += "\n\n" + menu_instructions("sauces", items=userdata.sauce_items)
    
    return instructions


def get_stt_config():
    """Get STT configuration."""
    return openai.STT(model="gpt-4o-transcribe", detect_language=False, language="ar")  # Arabic language code


def get_llm_config():
    """Get LLM configuration."""
    return openai.LLM(model="gpt-4.1", parallel_tool_calls=False, temperature=0.2)


def get_tts_config():
    """Get TTS configuration."""
    return elevenlabs.TTS(
        model="eleven_multilingual_v2",
        voice_id="nU39tgunJTx5rQiBJfzc",
        voice_settings=elevenlabs.VoiceSettings(
            speed=1.15, stability=0.5, similarity_boost=0.75
        ),
    )


def get_vad_config():
    """Get VAD configuration."""
    return silero.VAD.load(
        min_speech_duration=0.1,  # Minimum duration of speech to trigger detection (seconds)
        min_silence_duration=0.5,  # Minimum silence before considering speech ended (seconds)
        padding_duration=0.1,  # Padding around detected speech (seconds)
        activation_threshold=0.5,  # Lower threshold = more sensitive to speech
    )
