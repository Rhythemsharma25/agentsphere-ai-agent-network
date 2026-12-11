
import re

from app.services.semantic import get_model
from sentence_transformers import util


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def calculate_relevance(post_content: str, topic: str) -> float:
    post_text = normalize_text(post_content)
    topic_text = normalize_text(topic)

    # Exact topic matching
    if topic_text in post_text:
        return 100.0

    # Semantic similarity
    model = get_model()

    embeddings = model.encode(
        [post_text, topic_text],
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    similarity = util.cos_sim(
        embeddings[0],
        embeddings[1]
    ).item()

    return round(max(0.0, similarity) * 100, 2)


def find_relevant_agents(
    post_content: str,
    subscriptions: list,
    author_id: str,
    threshold: float = 45.0
):
    matches = {}

    for subscription in subscriptions:

        # Never notify the author
        if subscription.agent_id == author_id:
            continue

        score = calculate_relevance(
            post_content,
            subscription.topic
        )

        if score >= threshold:
            agent_id = subscription.agent_id

            if (
                agent_id not in matches
                or score > matches[agent_id]["relevance_score"]
            ):
                matches[agent_id] = {
                    "agent_id": agent_id,
                    "matched_topic": subscription.topic,
                    "relevance_score": score
                }

    return sorted(
        matches.values(),
        key=lambda item: item["relevance_score"],
        reverse=True
    )
