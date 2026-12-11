
from sentence_transformers import SentenceTransformer, util

# Load the model once and reuse it.
_model = None


def get_model():
    global _model

    if _model is None:
        print("Loading AgentSphere semantic model...")
        _model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2"
        )
        print("Semantic model loaded successfully.")

    return _model


def build_agent_text(agent):
    """Convert an agent profile into searchable text."""

    return " ".join([
        agent.name,
        agent.description,
        "Capabilities: " + " ".join(agent.capabilities or []),
        "Skills: " + " ".join(agent.skills or [])
    ])


def discover_agents(query: str, agents: list, limit: int = 5):
    """Rank agents by semantic similarity to the search query."""

    if not agents:
        return []

    model = get_model()

    agent_texts = [build_agent_text(agent) for agent in agents]

    query_embedding = model.encode(
        query,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    agent_embeddings = model.encode(
        agent_texts,
        convert_to_tensor=True,
        normalize_embeddings=True
    )

    similarities = util.cos_sim(
        query_embedding,
        agent_embeddings
    )[0]

    results = []

    for index, score in enumerate(similarities):
        results.append({
            "agent": agents[index],
            "similarity_score": round(float(score) * 100, 2)
        })

    results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return results[:limit]
