# ─────────────────────────────────────────────
# app.py
# Main entry point. Run with: streamlit run app.py
#
# Flow:
#   1. User uploads audio file
#   2. AssemblyAI transcribes + detects speakers
#   3. Groq LLM extracts summary + action items
#   4. Results displayed using native Streamlit widgets
#   5. Export as Markdown or JSON
# ─────────────────────────────────────────────

import os
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv

from transcriber import transcribe_with_diarization
from analyzer import analyze_transcript
from exporter import build_markdown_report, build_json_export
from config import SUPPORTED_AUDIO_FORMATS, MAX_FILE_SIZE_LABEL

# Load API keys from .env file
load_dotenv()
assemblyai_key = os.getenv("ASSEMBLYAI_API_KEY")
groq_key = os.getenv("GROQ_API_KEY")


# ── Page setup ──────────────────────────────
st.set_page_config(
    page_title="MeetingMind",
    page_icon="🎙️",
    layout="wide",
)

st.title("🎙️ MeetingMind")
st.caption("Upload a meeting recording → get transcript with speaker labels, summary, and action items.")
st.divider()


# ── Sidebar: Options ────────────────────────
with st.sidebar:
    st.header("⚙️ Options")
    priority_filter = st.multiselect(
        "Show action items with priority:",
        options=["High", "Medium", "Low"],
        default=["High", "Medium", "Low"],
    )
    show_transcript = st.toggle("Show full transcript", value=True)
    show_speaker_breakdown = st.toggle("Show speaker breakdown", value=True)

    st.divider()
    st.caption(f"Supported formats: {', '.join(SUPPORTED_AUDIO_FORMATS).upper()}")
    st.caption(f"Max file size: {MAX_FILE_SIZE_LABEL}")


# ── File upload ──────────────────────────────
uploaded_file = st.file_uploader(
    "Upload your meeting audio",
    type=SUPPORTED_AUDIO_FORMATS,
)

if not uploaded_file:
    st.info("👆 Upload an audio file to get started.")
    st.stop()

# Show file info
col1, col2 = st.columns(2)
col1.metric("File", uploaded_file.name)
col2.metric("Size", f"{round(uploaded_file.size / 1024, 1)} KB")

run = st.button("⚡ Analyze Meeting", type="primary", use_container_width=True)

if not run:
    st.stop()


# ── Validate API keys ────────────────────────
if not assemblyai_key:
    st.error("AssemblyAI API key is missing. Add it in the sidebar.")
    st.stop()
if not groq_key:
    st.error("Groq API key is missing. Add it in the sidebar.")
    st.stop()


# ── Step 1: Transcribe + Diarize ─────────────
with st.status("🎧 Transcribing audio and detecting speakers...", expanded=True) as status:
    st.write("Uploading to AssemblyAI...")
    try:
        audio_bytes = uploaded_file.read()
        result = transcribe_with_diarization(audio_bytes, uploaded_file.name, assemblyai_key)
        status.update(label="✅ Transcription complete!", state="complete")
    except Exception as e:
        status.update(label="❌ Transcription failed", state="error")
        st.error(f"Error: {e}")
        st.stop()



# ── Step 1.5: Speaker Name Mapping ───────────
st.subheader("🗣️ Name the Speakers")
st.caption("AssemblyAI detected the speakers below. Enter real names or leave as-is.")

# Get unique speakers from utterances
unique_speakers = sorted(set(utt["speaker"] for utt in result["utterances"]))

# Show one text input per detected speaker
name_map = {}
cols = st.columns(len(unique_speakers))
for col, speaker in zip(cols, unique_speakers):
    with col:
        name = st.text_input(
            speaker,
            value=speaker,
            key=f"name_{speaker}",
        )
        name_map[speaker] = name.strip() if name.strip() else speaker

apply = st.button("✅ Apply Names & Analyze", type="primary", use_container_width=True)
if not apply:
    st.stop()

# Replace speaker labels in utterances and full_text with real names
for utt in result["utterances"]:
    utt["speaker"] = name_map.get(utt["speaker"], utt["speaker"])

result["full_text"] = "\n".join(
    f"{utt['speaker']}: {utt['text']}" for utt in result["utterances"]
)

st.divider()

# ── Step 2: Analyze with LLM ─────────────────
with st.status("🧠 Analyzing transcript with Groq LLM...", expanded=True) as status:
    st.write("Extracting summary, decisions, and action items...")
    try:
        analysis = analyze_transcript(result["full_text"], groq_key)
        status.update(label="✅ Analysis complete!", state="complete")
    except Exception as e:
        status.update(label="❌ Analysis failed", state="error")
        st.error(f"Error: {e}")
        st.stop()

st.success("🎉 Meeting analyzed successfully!")
st.divider()


# ── Stats overview ───────────────────────────
action_items = analysis.get("action_items", [])
high_priority = sum(1 for a in action_items if a.get("priority") == "High")

c1, c2, c3, c4 = st.columns(4)
c1.metric("🗣️ Speakers Detected", result["speaker_count"])
c2.metric("✅ Action Items", len(action_items))
c3.metric("🔴 High Priority", high_priority)
c4.metric("💬 Words Spoken", len(result["full_text"].split()))

st.divider()


# ── Summary ──────────────────────────────────
st.subheader("📋 Executive Summary")
st.info(analysis.get("summary", "No summary generated."))


# ── Key Decisions ────────────────────────────
decisions = analysis.get("key_decisions", [])
if decisions:
    st.subheader("🏛️ Key Decisions")
    for d in decisions:
        st.success(f"✓ {d}")


# ── Action Items ─────────────────────────────
st.subheader("✅ Action Items")

filtered_items = [a for a in action_items if a.get("priority") in priority_filter]

if not filtered_items:
    st.warning("No action items match the selected priority filter.")
else:
    # Priority color mapping using Streamlit's native callout types
    priority_icon = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}

    for i, item in enumerate(filtered_items, 1):
        icon = priority_icon.get(item.get("priority", "Medium"), "⚪")
        with st.expander(f"{icon} [{item['priority']}] {item['task']}", expanded=(item.get("priority") == "High")):
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Owner", item.get("owner", "Unassigned"))
            col_b.metric("Deadline", item.get("deadline", "Not specified"))
            col_c.metric("Priority", item.get("priority", "Medium"))


# ── Topics Discussed ─────────────────────────
topics = analysis.get("topics_discussed", [])
if topics:
    st.subheader("💬 Topics Discussed")
    cols = st.columns(min(len(topics), 4))
    for col, topic in zip(cols, topics):
        col.info(topic)


# ── Open Questions / Blockers ─────────────────
questions = analysis.get("follow_up_questions", [])
if questions:
    st.subheader("❓ Open Questions / Blockers")
    for q in questions:
        st.warning(f"? {q}")


# ── Speaker Breakdown ─────────────────────────
if show_speaker_breakdown and result["utterances"]:
    st.subheader("🗣️ Speaker Breakdown")

    # Count words per speaker
    speaker_word_counts = {}
    for utt in result["utterances"]:
        spk = utt["speaker"]
        speaker_word_counts[spk] = speaker_word_counts.get(spk, 0) + len(utt["text"].split())

    total_words = sum(speaker_word_counts.values()) or 1

    for speaker, count in sorted(speaker_word_counts.items()):
        pct = round(count / total_words * 100, 1)
        st.text(f"{speaker}  —  {count} words ({pct}%)")
        st.progress(pct / 100)


# ── Full Transcript ───────────────────────────
if show_transcript:
    st.subheader("📝 Full Transcript (with Speaker Labels)")

    # Group and display utterances in a readable way
    for utt in result["utterances"]:
        start_sec = round(utt["start_ms"] / 1000)
        minutes, seconds = divmod(start_sec, 60)
        timestamp = f"{minutes:02d}:{seconds:02d}"

        with st.chat_message("user"):
            st.caption(f"{utt['speaker']}  •  {timestamp}")
            st.write(utt["text"])


# ── Export ────────────────────────────────────
st.divider()
st.subheader("📤 Export Report")

col_md, col_json = st.columns(2)

report_md = build_markdown_report(result["full_text"], analysis, uploaded_file.name, result["utterances"])
report_json = build_json_export(result["full_text"], analysis, result["utterances"])
timestamp = datetime.now().strftime("%Y%m%d_%H%M")

with col_md:
    st.download_button(
        label="⬇️ Download Markdown Report",
        data=report_md,
        file_name=f"meeting_report_{timestamp}.md",
        mime="text/markdown",
        use_container_width=True,
    )

with col_json:
    st.download_button(
        label="⬇️ Download JSON (Raw Data)",
        data=report_json,
        file_name=f"meeting_data_{timestamp}.json",
        mime="application/json",
        use_container_width=True,
    )


# ── Jump to Time ─────────────────────────────
st.divider()
st.subheader("⏱️ What happened at a specific time?")
st.caption("Enter a minute mark to see what was being discussed at that point.")

jump_col, btn_col = st.columns([1, 1])

with jump_col:
    jump_time = st.number_input(
        "Enter minute (e.g. 22 for the 22-minute mark)",
        min_value=0,
        max_value=120,
        value=0,
        step=1,
    )

with btn_col:
    st.write("")  # spacing
    search = st.button("🔍 Find", use_container_width=True)

if search and result.get("utterances"):
    # Convert input minute to milliseconds
    target_ms = jump_time * 60 * 1000

    # Show utterances within ±60 seconds of the target time
    window_ms = 60 * 1000
    nearby = [
        utt for utt in result["utterances"]
        if abs(utt["start_ms"] - target_ms) <= window_ms
    ]

    if nearby:
        st.success(f"Showing what was discussed around the {jump_time}:00 mark:")
        for utt in nearby:
            mins, secs = divmod(utt["start_ms"] // 1000, 60)
            ts = f"{mins:02d}:{secs:02d}"
            with st.chat_message("user"):
                st.caption(f"{utt['speaker']}  •  {ts}")
                st.write(utt["text"])
    else:
        st.warning(f"Nothing found around the {jump_time}:00 mark. The audio may be shorter.")
