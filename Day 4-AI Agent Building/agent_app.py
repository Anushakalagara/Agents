import os
import time
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from tools import calculator, datetime_now, file_reader, web_search_stub

ENV_PATH = Path(__file__).with_name(".env")
load_dotenv(dotenv_path=ENV_PATH, override=True)

api_key = (os.getenv("GROQ_API_KEY") or "").strip()
if not api_key:
    raise ValueError(f"GROQ_API_KEY not found in {ENV_PATH}")


llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    api_key=api_key
)
tools = [calculator, datetime_now, file_reader, web_search_stub]
# This is the main behavior guide for the agent.
system_prompt = """
You are a helpful single-step reasoning agent.

Rules:
1. Use tools whenever needed.
2. If multiple tools are used, include all important tool results in the final answer.
3. Never ignore a successful tool output.
4. If a tool fails, mention the failure briefly and continue if possible.
5. Be accurate, concise, and complete.
6. Do not invent file contents or calculations.
"""

# ==========================================================
# 5. CREATE AGENT
# ==========================================================
# create_agent is the updated standard in LangChain v1.
agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_prompt
)


def invoke_agent_with_retry(user_query: str, retries: int = 3):
    payload = {
        "messages": [
            {"role": "user", "content": user_query}
        ]
    }

    for attempt in range(1, retries + 1):
        try:
            return agent.invoke(payload)
        except Exception as exc:
            error_text = str(exc).lower()

            if "invalid_api_key" in error_text or "invalid api key" in error_text:
                raise RuntimeError(
                    f"GROQ authentication failed. Update GROQ_API_KEY in {ENV_PATH} with a valid Groq API key."
                ) from exc

            # Groq can occasionally return malformed tool-call output.
            if "tool_use_failed" in error_text and attempt < retries:
                time.sleep(1)
                continue

            raise


def extract_final_answer(result: dict) -> str:
    messages = result.get("messages", [])

    for message in reversed(messages):
        content = getattr(message, "content", "")
        if isinstance(content, str) and content.strip():
            return content.strip()

    return "Agent ran, but no final text response was produced."

# ==========================================================
# 6. RUN A TEST QUERY
# ==========================================================
if __name__ == "__main__":
    user_query = "What is 45 * 12 and also tell the current time?"
    result = invoke_agent_with_retry(user_query)

    print("\n=== FINAL ANSWER ===\n")
    print(extract_final_answer(result))
