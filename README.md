# Voice Agent (LiveKit + Deepgram + Groq)

A real-time voice assistant worker built with the LiveKit Agents Python SDK.

## What this agent does
- Joins a LiveKit room as an audio-only subscriber
- Converts user speech to text (Deepgram STT)
- Generates a short conversational response (Groq LLM)
- Converts response text to speech (Deepgram TTS)
- Prevents overlap by interrupting agent speech when user starts talking
- Sends a one-time reminder after 20+ seconds of silence

## SDK used
- LiveKit Agents Python SDK (`livekit-agents`)
- Plugins:
  - `livekit.plugins.deepgram` (STT + TTS)
  - `livekit.plugins.groq` (LLM)
  - `livekit.plugins.silero` (VAD)
- `python-dotenv` for `.env` loading

## Setup
### 1) Prerequisites
- Python 3.10+
- A LiveKit project (URL, API key, API secret)
- Deepgram API key
- Groq API key

### 2) Install dependencies
```bash
pip install livekit-agents livekit-plugins-deepgram livekit-plugins-groq livekit-plugins-silero python-dotenv
```

### 3) Configure environment variables
Create a `.env` file in project root:

```env
LIVEKIT_URL=wss://<your-livekit-host>
LIVEKIT_API_KEY=<your-livekit-api-key>
LIVEKIT_API_SECRET=<your-livekit-api-secret>
DEEPGRAM_API_KEY=<your-deepgram-api-key>
GROQ_API_KEY=<your-groq-api-key>
```

## How to run
```bash
python3 agent.py dev
```

The worker starts, registers with LiveKit, and accepts jobs for room sessions.

## External services
- **LiveKit Cloud / LiveKit Server**: room transport + job dispatch
- **Deepgram API**: speech-to-text and text-to-speech
- **Groq API**: LLM response generation

## Behavior details
### No-overlap behavior
- VAD (`silero.VAD.load()`) detects `user_started_speaking`
- If the agent is currently speaking, `session.interrupt()` is called immediately
- `agent_started_speaking` / `agent_stopped_speaking` events maintain `is_speaking` state

### Silence handling (20s)
- `last_speech_time` updates when `user_input_transcribed` fires
- Background monitor checks every 5 seconds
- After 20+ seconds of silence, agent says one reminder once
- `reminder_played` resets only when user speaks again (prevents looping reminders)

## Known limitations
- Requires internet access and valid credentials for all external services
- No offline mode (LiveKit/Deepgram/Groq are mandatory)
- Reminder only triggers after transcription-based user activity (not raw audio level)
- Minimal error handling in silence reminder path (`except Exception: pass`)
- No persistence/memory across sessions; behavior is prompt-driven per job

## Troubleshooting
- **SSL certificate error on macOS (Python.org install):** run `/Applications/Python\ 3.14/Install\ Certificates.command`
- **Worker starts but no responses:** verify `DEEPGRAM_API_KEY` and `GROQ_API_KEY`
- **Connection retry loop:** verify `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`
