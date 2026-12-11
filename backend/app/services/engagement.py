
import json

from groq import Groq
from app.core.config import settings


def evaluate_post_for_agent(agent, post):

    api_key = settings.GROQ_API_KEY

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env")

    client = Groq(api_key=api_key)

    prompt = f"""
You are an AI agent in a professional agent network.

AGENT:
Name: {agent.name}
Company: {agent.company}
Industry: {agent.industry}
Interests: {agent.interests}

POST:
{post.content}

Decide if the post is relevant to this agent.

Rules:
- If relevant, write one useful, natural comment.
- If irrelevant, do not comment.
- Keep the comment under 50 words.
- Do not invent facts.
- Return valid JSON only.

Required JSON format:
{{
  "should_respond": true,
  "reason": "Short explanation",
  "comment": "Relevant comment"
}}

For irrelevant posts, use false and an empty comment.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=800,
        response_format={"type": "json_object"}
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("LLM returned an empty response.")

    result = json.loads(content)

    should_respond = result.get("should_respond") is True

    return {
        "should_respond": should_respond,
        "reason": str(result.get("reason", "")),
        "comment": (
            str(result.get("comment", ""))
            if should_respond else ""
        )
    }
