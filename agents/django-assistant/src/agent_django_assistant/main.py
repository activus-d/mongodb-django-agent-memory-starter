"""Hello-world Atlas Agent Engine ADK template."""

from __future__ import annotations

import logging

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from agent_engine_sdk_adk import App

from agent_django_assistant.llm import build_llm
from agent_django_assistant.system_message import SYSTEM_PROMPT
from agent_django_assistant.tools import register

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger(__name__)
load_dotenv()

app = App(app_name="django-assistant", app_version="1.0.0")

register(app)


@app.entrypoint
def build_agent() -> LlmAgent:
    """Build the ADK agent."""
    logger.info("Building django-assistant agent")
    return LlmAgent(
        name="ivy",
        description="Customer support assistant for the Juniper & Pine online store.",
        instruction=SYSTEM_PROMPT.strip(),
        model=app.llm(build_llm()),
        tools=app.tools(),
    )


def main() -> None:
    """Run the hello-world agent."""
    app.run()


if __name__ == "__main__":
    main()
