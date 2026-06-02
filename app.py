from fastapi import FastAPI, Query, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from sentence_transformers import SentenceTransformer, CrossEncoder
import chromadb
from chromadb.utils import embedding_functions

app = FastAPI(title="API Catalog Search Engine with Re-ranking")

# 1. Initialize Models
MODEL_NAME = "all-MiniLM-L6-v2"
CROSS_ENCODER_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"

print("Loading Bi-Encoder for vector retrieval...")
bi_encoder = SentenceTransformer(MODEL_NAME)

print("Loading Cross-Encoder for contextual re-ranking...")
cross_encoder = CrossEncoder(CROSS_ENCODER_NAME)

# 2. Initialize Vector DB Client
chroma_client = chromadb.PersistentClient(path="./chroma_storage")
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=MODEL_NAME)

# Fetch our new API catalog collection
api_collection = chroma_client.get_collection(name="production_api_catalog")


# 3. Pydantic Data Models for Request Validation (Optional/For Future Write Endpoints)
class ApiEndpointModel(BaseModel):
    api_id: int = Field(..., description="Unique integer ID for the API")
    api_name: str = Field(..., description="Name of the API")
    version: str = Field(..., description="API Version")
    resource_name: str = Field(..., description="Name of the resource grouping")
    operation_id: int = Field(..., description="Unique integer ID for the specific operation")
    method: str = Field(..., description="HTTP Method (GET, POST, PUT, etc.)")
    full_path: str = Field(..., description="The complete endpoint path")
    description: str = Field(..., description="Description of what the endpoint does")


# Helper function to generate uniform semantic context vectors if you add POST/PUT endpoints later
def build_semantic_profile(api: dict) -> str:
    return f"API Name: {api.get('api_name')}. Resource: {api.get('resource_name')}. Endpoint: {api.get('method')} {api.get('full_path')}. Description: {api.get('description')}"


# --- READ: Search Engine Endpoint ---
@app.get("/search")
async def search_apis(
    query: str = Query(..., description="Semantic search query (e.g., 'How do I upload a PDF invoice?')"),
    limit: int = 5
):
    # Retrieve a larger pool of candidates using the lightweight Bi-Encoder
    RETRIEVAL_POOL_SIZE = max(25, limit * 2)
    results = api_collection.query(query_texts=[query], n_results=RETRIEVAL_POOL_SIZE)

    candidates = []
    if results and results['ids'] and len(results['ids'][0]) > 0:
        for i in range(len(results['ids'][0])):
            candidates.append({
                "id": results['ids'][0][i],
                "api_name": results['metadatas'][0][i]['api_name'],
                "resource_name": results['metadatas'][0][i]['resource_name'],
                "method": results['metadatas'][0][i]['method'],
                "full_path": results['metadatas'][0][i]['full_path'],
                "bi_encoder_distance": results['distances'][0][i],
                "matched_context": results['documents'][0][i]
            })

    if not candidates:
        return {"query": query, "total_results_returned": 0, "results": []}

    # Prepare inputs for the heavier, more accurate Cross-Encoder
    cross_inputs = [[query, item["matched_context"]] for item in candidates]
    re_rank_scores = cross_encoder.predict(cross_inputs)

    # Attach new scores to candidates
    for idx, score in enumerate(re_rank_scores):
        candidates[idx]["cross_encoder_score"] = float(score)

    # Sort descending by the superior cross-encoder score
    sorted_candidates = sorted(candidates, key=lambda x: x["cross_encoder_score"], reverse=True)
    final_results = sorted_candidates[:limit]

    return {
        "original_query": query,
        "results": final_results
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)