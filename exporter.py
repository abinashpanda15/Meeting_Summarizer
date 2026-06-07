# ─────────────────────────────────────────────
# exporter.py
# Builds downloadable reports from analysis results.
#
# Formats supported:
#   - Markdown (.md)  : human-readable report with timestamps
#   - JSON    (.json) : raw structured data with timestamps
# ─────────────────────────────────────────────

import json
from datetime import datetime


def ms_to_timestamp(ms: int) -> str:
    """Converts milliseconds to MM:SS format. e.g. 90000ms → 01:30"""
    seconds = ms // 1000
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}"


def build_markdown_report(transcript: str, analysis: dict, filename: str, utterances: list = None) -> str:
    """
    Builds a clean Markdown report combining the analysis and transcript.
    If utterances are provided, transcript section shows speaker + timestamp per line.
    """
    now = datetime.now().strftime("%B %d, %Y %H:%M")

    lines = [
        f"# Meeting Report — {now}",
        f"**Source file:** `{filename}`\n",
        "---",

        "## Executive Summary",
        analysis.get("summary", "N/A"),

        "\n## Participants",
        ", ".join(analysis.get("participants", ["Unknown"])),

        "\n## Topics Discussed",
        *[f"- {t}" for t in analysis.get("topics_discussed", [])],

        "\n## Key Decisions",
        *[f"- {d}" for d in analysis.get("key_decisions", [])],

        "\n## Action Items",
        "| # | Task | Owner | Deadline | Priority |",
        "|---|------|-------|----------|----------|",
        *[
            f"| {i+1} | {item['task']} | {item['owner']} | {item['deadline']} | {item['priority']} |"
            for i, item in enumerate(analysis.get("action_items", []))
        ],

        "\n## Open Questions / Blockers",
        *[f"- {q}" for q in analysis.get("follow_up_questions", [])],

        "\n---\n## Full Transcript",
    ]

    # If utterances exist, show each line with speaker + timestamp
    if utterances:
        lines.append("")
        for utt in utterances:
            ts = ms_to_timestamp(utt["start_ms"])
            lines.append(f"**[{ts}] {utt['speaker']}:** {utt['text']}\n")
    else:
        lines.append(f"```\n{transcript}\n```")

    return "\n".join(lines)


def build_json_export(transcript: str, analysis: dict, utterances: list = None) -> str:
    """
    Packages transcript + analysis + timestamped utterances into JSON.

    Utterances format:
    [
        {
            "timestamp" : "00:03",
            "speaker"   : "Speaker A",
            "text"      : "Let's finalize the budget by Friday."
        },
        ...
    ]
    """
    # Build timestamped utterances for the JSON
    timestamped = []
    if utterances:
        for utt in utterances:
            timestamped.append({
                "timestamp" : ms_to_timestamp(utt["start_ms"]),
                "speaker"   : utt["speaker"],
                "text"      : utt["text"],
            })

    return json.dumps(
        {
            "transcript" : transcript,
            "utterances" : timestamped,   # ← each line has speaker + timestamp
            "analysis"   : analysis,
        },
        indent=2
    )
