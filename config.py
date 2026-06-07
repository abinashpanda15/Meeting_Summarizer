# ─────────────────────────────────────────────
# config.py
# All constants and settings in one place.
# Change model names or settings here only.
# ─────────────────────────────────────────────

# Groq model used for summarization and action item extraction
GROQ_LLM_MODEL = "llama-3.1-8b-instant"

# AssemblyAI settings
ASSEMBLYAI_SPEAKERS_EXPECTED = None  # Set to int (e.g. 3) if you know speaker count

# Supported audio formats for upload
SUPPORTED_AUDIO_FORMATS = ["mp3", "wav", "m4a", "ogg", "flac", "webm"]

# Max file size label shown to user (AssemblyAI limit is much higher)
MAX_FILE_SIZE_LABEL = "200 MB"