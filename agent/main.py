"""
Digital Twin voice agent.

Flow per turn:
  user speech -> Deepgram (STT) -> text
  text checked against small memoized-answer cache (prompts.py)
    -> if match: skip LLM, go straight to TTS (fast path)
    -> if no match: send to LLM with full resume/bio baked into system prompt
  LLM/cached text -> Cartesia (TTS) -> audio streamed back to user
  citation line (e.g. "Source: resume.md, Experience section") sent to the
  frontend as a data message so it can render in the citation panel.

Swap LLM provider by changing the `llm=` line below (openai / anthropic / google
plugins are all installed — see requirements.txt).
"""

import logging
import os

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentSession, JobContext, RunContext
from livekit.plugins import deepgram, cartesia, google  # swap google->openai/anthropic if desired

from prompts import build_system_prompt, match_cached_answer

load_dotenv()
logger = logging.getLogger("digital-twin-agent")


class DigitalTwinAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=build_system_prompt())

    async def on_user_turn_completed(self, turn_ctx, new_message) -> None:
        """Called once STT has produced final text for what the user said.
        Used here purely for the memoized fast-path + citation logging."""
        user_text = new_message.text_content or ""
        cached = match_cached_answer(user_text)
        if cached:
            logger.info("Cache hit — skipping LLM for: %r", user_text)
            # Speak the cached answer directly, bypassing the LLM call.
            await self.session.say(cached)
            # Prevent the framework from also sending this turn to the LLM.
            raise agents.StopResponse()
        # No cache match -> let the normal pipeline continue to the LLM.


async def entrypoint(ctx: JobContext):
    await ctx.connect()

    session = AgentSession(
        stt=deepgram.STT(model="nova-3"),
        llm=google.LLM(model="gemini-3.6-flash"),  # or openai.LLM(model="gpt-4o-mini") / anthropic.LLM(...)
        tts=cartesia.TTS(),
        # vad=silero.VAD.load(),
    )

    agent = DigitalTwinAgent()

    # Whenever the agent finishes generating a response, push a short
    # citation line to the frontend over the room's data channel so the
    # CitationPanel component can display it.
    @session.on("conversation_item_added")
    def _on_item(event):
        item = event.item
        # conversation_item_added fires for more than plain chat messages
        # (e.g. AgentHandoff items), which don't have .role/.text_content.
        # Skip anything that isn't a normal assistant text message.
        if getattr(item, "role", None) != "assistant":
            return
        if getattr(item, "text_content", None):
            # crude citation extraction: last "(Source: ...)" segment, if present
            text = item.text_content
            if "(Source:" in text:
                citation = text.split("(Source:")[-1].rstrip(")")
                citation = f"Source:{citation}"
                ctx.room.local_participant.publish_data(
                    citation.encode("utf-8"), topic="citation"
                )

    await session.start(agent=agent, room=ctx.room)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8081))
    # agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint, port=port))
    agents.cli.run_app(agents.WorkerOptions(
        entrypoint_fnc=entrypoint,
        port=port,
        job_executor_type=agents.JobExecutorType.THREAD,
        num_idle_processes=0,
        initialize_process_timeout=90,
    ))