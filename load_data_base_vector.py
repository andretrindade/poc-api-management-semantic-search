import json
import chromadb
from chromadb.utils import embedding_functions
from tqdm import tqdm

def index_api_catalog(
    json_file_path: str = "all_apis_responses.json", 
    model_name: str = "all-MiniLM-L6-v2", 
    collection_name: str = "production_api_catalog",
    persist_dir: str = "./chroma_storage",
    batch_size: int = 500
) -> chromadb.Collection:
    """
    Reads API endpoint data from a JSON file, creates semantic profiles, 
    and indexes them into a persistent ChromaDB vector database.
    """
    print(f"Reading {json_file_path}...")
    
    try:
        # Read the JSON file
        with open(json_file_path, 'r', encoding='utf-8') as f:
            source_data = json.load(f)
    except FileNotFoundError:
        print(f"Error: The file '{json_file_path}' was not found.")
        return None

    # Setup ChromaDB client (Persisted to a local folder so data stays saved)
    chroma_client = chromadb.PersistentClient(path=persist_dir)
    embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=model_name)
    collection = chroma_client.get_or_create_collection(
        name=collection_name, 
        embedding_function=embedding_fn
    )

    print("Processing API endpoints and generating text metadata profiles...")

    ids = []
    documents = []
    metadatas = []

    # Pre-calculate the total number of operations to make the tqdm progress bar accurate
    total_ops = sum(
        len(resource.get("operations", []))
        for api in source_data.values()
        for resource in api.get("lastRevision", {}).get("resources", [])
    )

    # Extract data parsing the nested JSON structure
    with tqdm(total=total_ops, desc="Processing endpoints") as pbar:
        for api_key, api_info in source_data.items():
            api_id = api_info.get("id")
            api_name = api_info.get("name", "Unknown API")
            description_api = api_info.get("description", "Unknown API")
            base_path = api_info.get("basePath", "/")
            version = api_info.get("version", "1.0.0")

            for resource in api_info.get("lastRevision", {}).get("resources", []):
                resource_name = resource.get("name", "Unknown Resource")

                for op in resource.get("operations", []):
                    op_id = op.get("id")
                    method = op.get("method", "GET")
                    path = op.get("path", "")
                    description = op.get("description", "")

                    # Clean up slashes for the full path
                    full_path = f"{base_path.rstrip('/')}/{path.lstrip('/')}"

                    # AI Enrichment: Combine features to give the vectorizer deep context
                    semantic_profile = f"API Name: {api_name}. Recurso: {resource_name}. Endpoint: {method} {full_path}. Descrição do Endpoint: {description}. Descrição da API: {description_api}"

                    # Save data arrays
                    ids.append(f"api_{api_id}_op_{op_id}")
                    documents.append(semantic_profile)
                    metadatas.append({
                        "api_id": api_id,
                        "api_name": api_name,
                        "version": version,
                        "resource_name": resource_name,
                        "operation_id": op_id,
                        "method": method,
                        "full_path": full_path
                    })
                    
                    # Update progress bar
                    pbar.update(1)

    print(f"\nIndexing {len(documents)} endpoints into ChromaDB in batches of {batch_size}...")

    # Batch Upload to Vector Database
    for i in range(0, len(ids), batch_size):
        end_idx = min(i + batch_size, len(ids))
        collection.add(
            ids=ids[i:end_idx],
            documents=documents[i:end_idx],
            metadatas=metadatas[i:end_idx]
        )
        print(f"Indexed records {i} to {end_idx}...")

    print(f"\nSuccessfully built your database! Total vectors in collection: {collection.count()}")
    
    # Return the collection object so the caller can immediately query it
    return collection