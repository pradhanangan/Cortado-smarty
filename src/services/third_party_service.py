import json
import logging
import os

import httpx

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "phi"


def _build_prompt(event_name: str) -> str:
    return f"""You are an expert copywriter specializing in high-conversion print marketing.

Using your knowledge of the event "{event_name}", write a compelling promotional description for a tri-fold pamphlet.

Infer the theme, target audience, key benefits, and appropriate tone from what you know about this event.

Structure your output as:
1. Headline: An attention-grabbing hook (under 10 words) focused on the main benefit.
2. Intro: A punchy 2-3 sentence summary that creates excitement.
3. Bullets: 3 action-oriented bullet points on what attendees will gain. Start each with a strong verb.
4. CTA: A direct closing line that drives registration or ticket purchase.

Keep the total under 150 words. Use short sentences and high-impact vocabulary. No jargon.
"""


class ThirdPartyService:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = base_url or os.environ.get("OLLAMA_BASE_URL", DEFAULT_BASE_URL)
        self.model = model or os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)

    async def generate_event_description(self, event):
        prompt = _build_prompt(event.event_name)
        payload = {"model": self.model, "messages": [{"role": "user", "content": prompt}]}
        chunks = []
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    logger.error(
                        "Ollama request failed with status %s: %s", response.status_code, body
                    )
                    response.raise_for_status()

                logger.info("Streaming response from Ollama")
                async for line in response.aiter_lines():
                    if not line:  # Ignore empty lines
                        continue
                    try:
                        json_data = json.loads(line)
                    except json.JSONDecodeError:
                        logger.warning("Could not decode line from Ollama stream: %r", line)
                        continue
                    content = json_data.get("message", {}).get("content")
                    if content:
                        chunks.append(content)

        return {"content": "".join(chunks)}