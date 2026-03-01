# Voice Agent Copilot Instructions

## Project Overview
A real-time voice agent built with **LiveKit** (WebRTC conferencing platform) and **OpenAI Realtime API**. The agent listens to user audio in a room, processes it via OpenAI's realtime model, and responds with synthetic speech.

## Architecture & Data Flow
```
User Audio (LiveKit Room) → OpenAI Realtime Session → Synthesized Response Audio
```

- **LiveKit**: Manages WebRTC connections and audio streaming between clients
- **OpenAI Realtime**: Handles speech-to-text, inference, and text-to-speech in one model
- **CLI Worker Pattern**: Uses `livekit.agents.cli` to spawn worker processes that connect to rooms

### Key Implementation Pattern
The agent works by:
1. Connecting to a LiveKit room with `AUTO_SUBSCRIBE_AUDIO_ONLY` (receive only, don't echo)
2. Creating a RealtimeSession configured with voice instructions and modalities
3. Starting the session in the room context (LiveKit handles audio plumbing)
4. Keeping the process alive with a sleep loop (LiveKit manages I/O internally)

## Critical Conventions & Patterns

### A. No Overlap Prevention (Interrupt Handling)
**The agent MUST stop speaking when interrupted by user.**

Implementation uses three event handlers:
```python
@session.on("user_started_speaking")  # VAD detects user speech
def on_user_started_speaking():
    if is_speaking:
        session.interrupt()  # Stop agent TTS immediately

@session.on("agent_started_speaking")
def on_agent_started_speaking():
    is_speaking = True

@session.on("agent_stopped_speaking")  
def on_agent_stopped_speaking():
    is_speaking = False
```

- **VAD (Silero.VAD)**: Voice Activity Detection automatically detects user speech
- **session.interrupt()**: Immediately stops agent TTS output
- **State tracking**: `is_speaking` flag prevents interrupting when agent is silent

### B. Silence Handling (20-Second Timeout)
**Play a reminder ONCE if no user speech for 20+ seconds.**

Implementation pattern:
```python
@session.on("user_input_transcribed")
def on_speech(*args, **kwargs):
    last_speech_time = asyncio.get_event_loop().time()
    reminder_played = False  # Reset when user speaks

async def silence_monitor():
    while True:
        await asyncio.sleep(5)  # Check every 5 seconds
        elapsed = asyncio.get_event_loop().time() - last_speech_time
        if elapsed >= 20 and not reminder_played:
            await session.say("Are you still there?")
            reminder_played = True  # Prevent looping
```

- **reminder_played flag**: Ensures reminder plays only ONCE per silence period
- **Reset on speech**: Flag resets when user speaks, allowing future reminders
- **No continuous loops**: Prevents spamming audio

### Environment Configuration
- **Required**: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `OPENAI_API_KEY`
- **Optional**: `DEEPGRAM_API_KEY` (for optional Deepgram integration)
- Load via `.env` file with `dotenv.load_dotenv()`
- **Security**: Store credentials securely; never commit `.env`

### RealtimeSession Configuration
The `openai.realtime.RealtimeSession()` accepts:
- `instructions`: System prompt guiding the agent's behavior
- `voice`: Voice ID (e.g., "alloy", "echo", "fable")
- `modalities`: List like `["audio", "text"]` to control I/O types

Example pattern from codebase:
```python
session = openai.realtime.RealtimeSession(
    model=openai.realtime.RealtimeModel(
        instructions="...",
        voice="alloy",
        modalities=["audio", "text"],
    )
)
```

### JobContext Pattern
The `entrypoint` async function receives a `JobContext` that provides:
- `ctx.connect(auto_subscribe=...)`: Establish WebRTC connection
- `ctx.room`: Access to the LiveKit room object (passed to session.start)

## Development Workflow

### Running the Agent
```bash
python3 agent.py dev
```
This uses the CLI worker which connects to a pre-configured LiveKit room specified via environment or room parameters.

### Extending the Agent
1. **Modify instructions**: Update the `instructions` string in `RealtimeSession()`
2. **Change voice**: Update `voice="alloy"` to other options
3. **Add modalities**: Modify the `modalities` list (text transcripts, etc.)
4. **Handle room events**: Subscribe to LiveKit room events via `ctx.room` (see LiveKit SDK docs)

## Dependencies & External Integrations
- **livekit-agents**: Worker framework and CLI
- **livekit.plugins.openai**: OpenAI LLM and TTS integration
- **livekit.plugins.deepgram**: Deepgram STT (speech-to-text)
- **livekit.plugins.silero**: Silero VAD (Voice Activity Detection) for interrupt handling
- **python-dotenv**: Environment variable loading
- **OpenAI API**: LLM inference and text-to-speech
- **Deepgram API**: Speech-to-text transcription
- **LiveKit Cloud**: WebRTC service (requires credentials)

## AgentSession Event Lifecycle
Key events for managing conversation flow:
- `user_started_speaking`: User begins talking (trigger interrupt)
- `user_stopped_speaking`: User stops talking
- `user_input_transcribed`: User speech transcribed to text
- `agent_started_speaking`: Agent TTS begins
- `agent_stopped_speaking`: Agent TTS ends

## Testing & Debugging
- Agent must connect to an actual LiveKit room (no local-only testing)
- Use `LIVEKIT_URL` pointing to cloud or self-hosted instance
- Exit code 1 typically indicates connection failures (check credentials)
- Monitor: room connection, audio stream quality, OpenAI API response time
