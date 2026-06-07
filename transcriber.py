# ─────────────────────────────────────────────
# transcriber.py
# Handles audio transcription + speaker diarization
# using AssemblyAI's free tier API.
# ─────────────────────────────────────────────

import os
import tempfile
import assemblyai as aai
from config import ASSEMBLYAI_SPEAKERS_EXPECTED


def transcribe_with_diarization(audio_bytes: bytes, filename: str, api_key: str) -> dict:
    """
    Uploads audio to AssemblyAI and returns a transcript
    with speaker labels for each segment (diarization).
    """
    aai.settings.api_key = api_key

    # speech_model must be explicitly set in newer AssemblyAI SDK versions
    config = aai.TranscriptionConfig(
        speaker_labels=True,
        speakers_expected=ASSEMBLYAI_SPEAKERS_EXPECTED,
        speech_models=["universal-2"],   # "universal-2" — highest accuracy
    )

    # Save to temp file — avoids timeout on large audio files
    suffix = "." + filename.rsplit(".", 1)[-1] if "." in filename else ".mp3"
    tmp_path = None

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        transcriber = aai.Transcriber()
        transcript = transcriber.transcribe(tmp_path, config=config)

    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    if transcript.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"AssemblyAI transcription failed: {transcript.error}")

    # Build utterances list
    utterances = []
    speakers_seen = set()

    for utt in transcript.utterances:
        label = f"Speaker {utt.speaker}"
        speakers_seen.add(label)
        utterances.append({
            "speaker"  : label,
            "text"     : utt.text,
            "start_ms" : utt.start,
            "end_ms"   : utt.end,
        })

    full_text = "\n".join(
        f"{u['speaker']}: {u['text']}" for u in utterances
    )

    return {
        "full_text"     : full_text,
        "utterances"    : utterances,
        "speaker_count" : len(speakers_seen),
    }