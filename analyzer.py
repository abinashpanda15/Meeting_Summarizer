# ─────────────────────────────────────────────
# analyzer.py
# Sends the diarized transcript to Groq's LLM
# and extracts structured meeting insights.
# ─────────────────────────────────────────────

import json
from groq import Groq
from config import GROQ_LLM_MODEL

# Max characters to send to Groq — avoids rate limit on long transcripts
# ~6000 chars ≈ ~1500 tokens, well within free tier limits
MAX_TRANSCRIPT_CHARS = 6000

ANALYSIS_PROMPT = """You are a professional meeting analyst.

The transcript below has speaker labels (e.g. "Speaker A: ...", "Speaker B: ...").
Use those labels when assigning action item owners.

Respond ONLY with a valid JSON object. No explanation, no markdown fences.

JSON structure:
{{
  "summary": "2-4 sentence executive summary of the meeting.",
  "key_decisions": ["decision 1", "decision 2"],
  "action_items": [
    {{
      "task"     : "Clear description of what needs to be done",
      "owner"    : "Speaker X (or Unassigned if unclear)",
      "deadline" : "Deadline if mentioned, else Not specified",
      "priority" : "High or Medium or Low"
    }}
  ],
  "participants"         : ["Speaker A", "Speaker B"],
  "topics_discussed"     : ["Topic 1", "Topic 2"],
  "follow_up_questions"  : ["Open question or blocker 1"]
}}

TRANSCRIPT:
{transcript}
"""


def analyze_transcript(transcript: str, api_key: str) -> dict:
    """
    Sends the transcript to Groq LLM and returns structured insights.

    For long transcripts (29+ min meetings), we truncate to MAX_TRANSCRIPT_CHARS
    to stay within Groq free tier token limits. The first portion of a meeting
    usually contains all key decisions and action items.
    """
    client = Groq(api_key=api_key)

    # Truncate if transcript is too long for free tier
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        transcript = transcript[:MAX_TRANSCRIPT_CHARS] + "\n\n[Transcript truncated for length]"

    response = client.chat.completions.create(
        model=GROQ_LLM_MODEL,
        messages=[
            {
                "role"   : "user",
                "content": ANALYSIS_PROMPT.format(transcript=transcript),
            }
        ],
        temperature=0.3,
        max_tokens=1024,
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown fences if model adds them
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw.strip())