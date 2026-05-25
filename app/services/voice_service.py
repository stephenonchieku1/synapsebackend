import os
import edge_tts
import asyncio

class VoiceService:
    # We choose a calm, reassuring, professional US English voice
    # AvaNeural is generally very high quality and fits the medical domain well
    DEFAULT_VOICE = "en-US-AvaNeural"

    @staticmethod
    async def generate_speech(text: str, output_path: str, voice: str = DEFAULT_VOICE) -> bool:
        """
        Synthesizes text into speech and saves it as an MP3 file using edge-tts.
        This is free, requires no API keys, and sounds remarkably natural.
        """
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Create Communicate object and save it
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(output_path)
            return True
        except Exception as e:
            print(f"Error generating speech with edge-tts: {e}")
            return False
