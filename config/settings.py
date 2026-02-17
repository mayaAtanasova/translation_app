"""
Configuration settings for the translation workflow app
"""

import os

# Google Cloud Settings
GOOGLE_CREDENTIALS_PATH = os.getenv(
    'GOOGLE_APPLICATION_CREDENTIALS',
    './credentials/translation-app-credentials.json'
)

# Audio Capture Settings
SAMPLE_RATE = 16000  # Google STT requires 16kHz
CHUNK_DURATION_MS = 32  # Duration of each audio chunk in milliseconds (512 samples for Silero VAD)
CHANNELS = 1  # Mono audio
FORMAT = 'int16'  # 16-bit PCM

# Voice Activity Detection Settings
VAD_MODE = 3  # Aggressiveness: 0 (least) to 3 (most aggressive)
VAD_FRAME_DURATION_MS = 30  # Must be 10, 20, or 30 ms
SILENCE_THRESHOLD = 180     # ms of silence before ending speech (lowered for conference audio)
SPEECH_PADDING_MS = 300     # Extra audio before/after speech

# Maximum chunk duration - force split if speaker doesn't pause
# Adjust this to control max translation chunk size (in milliseconds)
# 15000 = 15 seconds, 10000 = 10 seconds
MAX_CHUNK_DURATION_MS = 10000

# Translation Settings
DEFAULT_SOURCE_LANGUAGE = 'en-US'  # English (US)
DEFAULT_TARGET_LANGUAGE = 'es'  # Spanish
DEFAULT_TARGET_LANGUAGE_CODE = 'es-ES'  # Spanish (Spain) for TTS

# Supported Languages
# Format: 'display_name': ('stt_code', 'translate_code', 'tts_code')
SUPPORTED_LANGUAGES = {
    'English (US)': ('en-US', 'en', 'en-US'),
    'Spanish (Spain)': ('es-ES', 'es', 'es-ES'),
    'Spanish (Mexico)': ('es-MX', 'es', 'es-MX'),
    'French (France)': ('fr-FR', 'fr', 'fr-FR'),
    'German': ('de-DE', 'de', 'de-DE'),
    'Italian': ('it-IT', 'it', 'it-IT'),
    'Portuguese (Brazil)': ('pt-BR', 'pt', 'pt-BR'),
    'Japanese': ('ja-JP', 'ja', 'ja-JP'),
    'Chinese (Mandarin)': ('zh-CN', 'zh-CN', 'zh-CN'),
    'Norwegian': ('no-NO', 'no', 'nb-NO'),
    'Swedish': ('sv-SE', 'sv', 'sv-SE'),
}

# Output Settings
OUTPUT_DIR = './output'
LOGS_DIR = './logs'

# Create directories if they don't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOGS_DIR, exist_ok=True)

# Streaming Settings
STREAMING_LIMIT = 240000  # 4 minutes in ms (Google STT streaming limit)

# Performance Settings
ENABLE_INTERIM_RESULTS = True  # Show partial transcriptions
ENABLE_PROFANITY_FILTER = False  # Filter profanity in transcriptions
