import asyncio
from dotenv import load_dotenv
from livekit.agents import AutoSubscribe, JobContext, WorkerOptions, cli, Agent, AgentSession, RoomInputOptions
from livekit.plugins import deepgram, silero
from livekit.plugins.groq import LLM as GroqLLM

load_dotenv()

class VoiceAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="You are a helpful voice assistant. Listen to the user carefully and answer their questions in a clear, concise and conversational way. Keep responses short since this is a voice conversation."
        )

async def entrypoint(ctx: JobContext):
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        llm=GroqLLM(model="llama-3.3-70b-versatile"),
        tts=deepgram.TTS(),
    )

    last_speech_time = asyncio.get_event_loop().time()
    is_speaking = False
    reminder_played = False

    @session.on("user_started_speaking")
    def on_user_started_speaking():
        nonlocal is_speaking
        if is_speaking:
            session.interrupt()
            is_speaking = False

    @session.on("user_input_transcribed")
    def on_speech(*args, **kwargs):
        nonlocal last_speech_time, reminder_played
        last_speech_time = asyncio.get_event_loop().time()
        reminder_played = False

    @session.on("agent_started_speaking")
    def on_agent_started_speaking():
        nonlocal is_speaking
        is_speaking = True

    @session.on("agent_stopped_speaking")
    def on_agent_stopped_speaking():
        nonlocal is_speaking
        is_speaking = False

    async def silence_monitor():
        nonlocal last_speech_time, reminder_played
        while True:
            await asyncio.sleep(5)
            elapsed = asyncio.get_event_loop().time() - last_speech_time
            if elapsed >= 20 and not reminder_played:
                try:
                    await session.say("Are you still there? Please say something.")
                    reminder_played = True
                except Exception:
                    pass

    asyncio.ensure_future(silence_monitor())

    await session.start(
        room=ctx.room,
        agent=VoiceAgent(),
        room_input_options=RoomInputOptions(),
    )

    await session.say("Hello! Say something and I will repeat it back.")

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))