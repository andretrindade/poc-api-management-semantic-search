  # --- CONFIGURATION VARIABLES ---
import os

from load_api_management import fetch_apis_and_call_endpoints
from load_data_base_vector import index_api_catalog


OUTPUT_FILE = 'all_apis_responses.json'

# Base URL configuration
HOST_DOMAIN = os.getenv("HOST_DOMAIN", "https://manager-hondahsf.sensedia.com")
BASE_URL = f"{HOST_DOMAIN}/api-manager/api/v3"


# Required Auth Header
AUTH_TOKEN = os.getenv("AUTH_TOKEN")

# Run the program
fetch_apis_and_call_endpoints(
    BASE_URL, 
    AUTH_TOKEN, 
    OUTPUT_FILE
)

index_api_catalog(
    json_file_path=OUTPUT_FILE,
    collection_name="production_api_catalog",
    batch_size=250
)