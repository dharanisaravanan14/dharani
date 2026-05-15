import json
import os
from sentence_transformers import SentenceTransformer, util

class PoojaRetriever:
    def __init__(self, json_path=None):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

        if json_path is None:
            json_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "data",
                "poojas.json"
            )

        with open(json_path, "r", encoding="utf-8") as f:
            self.poojas = json.load(f)

        self.texts = []
        self.meta = []

        for cat in self.poojas:
            category = cat.get("category", "General")
            for p in cat.get("poojas", []):
                text = (
                    f"{p.get('pooja_name', '')} "
                    f"{p.get('problem_addressed', '')} "
                    f"{' '.join(p.get('benefits', []))}"
                )

                self.texts.append(text)
                self.meta.append({
                    "pooja_name": p.get("pooja_name", ""),
                    "problem_addressed": p.get("problem_addressed", ""),
                    "benefits": p.get("benefits", []),
                    "category": category,
                    "procedure_summary": p.get("procedure_summary", ""),
                    "required_samagri": p.get("required_samagri", []),
                    "astrological_context": p.get("astrological_context", ""),
                    "associated_deity": p.get("associated_deity", ""),
                    "scriptural_reference": p.get("scriptural_reference", "")
                })

        if not self.texts:
            raise ValueError("❌ No poojas found in JSON")

        self.embeddings = self.model.encode(self.texts, convert_to_tensor=True)

    def retrieve(self, query, top_k=3):
        query_emb = self.model.encode(query, convert_to_tensor=True)
        scores = util.cos_sim(query_emb, self.embeddings)[0]
        top_results = scores.topk(k=top_k)

        return [self.meta[i.item()] for i in top_results[1]]
