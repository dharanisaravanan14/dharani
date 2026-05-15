from src.retriever import PoojaRetriever

retriever = PoojaRetriever(json_path="data/poojas.json")

def get_pooja_recommendation(user_query, top_k=3):
    if not user_query.strip() or user_query.lower() in ["hi", "hello", "hey", "namaste"]:
        return []

    try:
        return retriever.retrieve(user_query, top_k)
    except Exception as e:
        print("Retrieval error:", e)
        return []
