import json
import requests

def filter_api_data(raw_data):
    """
    Filters the API response using explicit dictionary mapping.
    """
    # If the endpoint returns a list of APIs, process each one individually
    if isinstance(raw_data, list):
        return [filter_api_data(item) for item in raw_data if item]
    
    # If it's not a dictionary, return it as is
    if not isinstance(raw_data, dict):
        return raw_data

    filtered_data = {}

    # --- Top Level Properties ---
    filtered_data["id"] = raw_data.get("id")
    filtered_data["name"] = raw_data.get("name")
    filtered_data["description"] = raw_data.get("description")
    filtered_data["version"] = raw_data.get("version")
    filtered_data["basePath"] = raw_data.get("basePath")

    # --- Nested: lastRevision ---
    raw_rev = raw_data.get("lastRevision")
    if isinstance(raw_rev, dict):
        filtered_rev = {}
        filtered_rev["id"] = raw_rev.get("id")
        
        # --- Nested: resources ---
        raw_resources = raw_rev.get("resources")
        if isinstance(raw_resources, list):
            filtered_resources = []
            
            for raw_res in raw_resources:
                if isinstance(raw_res, dict):
                    filtered_res = {}
                    filtered_res["id"] = raw_res.get("id")
                    filtered_res["name"] = raw_res.get("name")
                    filtered_res["description"] = raw_res.get("description")
                    
                    # --- Nested: operations ---
                    raw_ops = raw_res.get("operations")
                    if isinstance(raw_ops, list):
                        filtered_ops = []
                        
                        for raw_op in raw_ops:
                            if isinstance(raw_op, dict):
                                filtered_op = {}
                                filtered_op["id"] = raw_op.get("id")
                                filtered_op["destination"] = raw_op.get("destination")
                                filtered_op["description"] = raw_op.get("description")
                                filtered_op["method"] = raw_op.get("method")
                                filtered_op["path"] = raw_op.get("path")
                                
                                filtered_ops.append(filtered_op)
                                
                        filtered_res["operations"] = filtered_ops
                        
                    filtered_resources.append(filtered_res)
                    
            filtered_rev["resources"] = filtered_resources
            
        filtered_data["lastRevision"] = filtered_rev

    return filtered_data

def fetch_apis_and_call_endpoints(base_url, auth_token,  output_filepath):
    # Manually defined list of [GET] endpoints containing {apiId}
    api_id_endpoints = [
        "/apis/{apiId}"
    ]

    headers = {
        "Sensedia-Auth": auth_token,
        "Accept": "application/json"
    }

    print(f"Fetching all APIs from {base_url}/apis ...")
    try:
        apis_response = requests.get(f"{base_url}/apis", headers=headers)
        apis_response.raise_for_status() 
        all_apis_data = apis_response.json()
    except requests.exceptions.RequestException as e:
        print(f"Failed to fetch the list of APIs. Exiting. Error: {e}")
        return
    except ValueError:
        print("Failed to parse the response from /apis as JSON. Exiting.")
        return

    # Extract all 'id' fields from the retrieved APIs
    api_ids = [api.get("id") for api in all_apis_data if "id" in api]
    print(f"Found {len(api_ids)} APIs. Starting to fetch details for each...\n")
    print("=" * 60)

    all_responses = {}

    for api_id in api_ids:
        print(f"--- Processing API ID: {api_id} ---")
        current_api_results = {}
        
        for endpoint in api_id_endpoints:
            executable_path = endpoint.replace("{apiId}", str(api_id))
            # if "{environmentId}" in executable_path:
            #     executable_path = executable_path.replace("{environmentId}", str(target_env_id))
            
            full_url = f"{base_url}{executable_path}"
            print(f"  GET {full_url}")
            
            endpoint_data = {}
            
            try:
                response = requests.get(full_url, headers=headers)
                
                try:
                    # Apply the new filter function to the JSON payload
                    raw_json = response.json()
                    endpoint_data = filter_api_data(raw_json)
                except ValueError:
                    print(f"    Warning: Response from {full_url} is not valid JSON.")
            except requests.exceptions.RequestException as e:
                    print(f"    Warning: Response from {full_url} is not valid JSON.")
                
            
            
        all_responses[str(api_id)] = endpoint_data
        print("-" * 60)

    with open(output_filepath, 'w', encoding='utf-8') as outfile:
        json.dump(all_responses, outfile, indent=4, ensure_ascii=False)
        
    print(f"\nFinished! All responses have been filtered and saved to '{output_filepath}'.")

