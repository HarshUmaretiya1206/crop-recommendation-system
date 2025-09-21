"""
API Endpoints Configuration for Gujarat Crop Recommendation System
Replace these placeholder URLs with your actual API endpoints
"""

# Soil API Configuration - Using mock data for demo
SOIL_API_CONFIG = {
    'base_url': 'https://mock-soil-api.local',  # Mock API for demo
    'endpoint': '/soil-data',  # Mock endpoint
    'method': 'GET',
    'auth_type': 'Bearer',  # or 'API-Key', 'Basic', etc.
    'parameters': {
        'lat': 'latitude',
        'lon': 'longitude',
        'format': 'json'
    }
}

# Mandi Price API Configuration - Using mock data for demo
MANDI_API_CONFIG = {
    'base_url': 'https://mock-mandi-api.local',  # Mock API for demo
    'endpoint': '/prices',  # Mock endpoint
    'method': 'GET',
    'auth_type': 'Bearer',  # or 'API-Key', 'Basic', etc.
    'parameters': {
        'crop': 'crop_name',
        'region': 'gujarat'
    }
}

# Example API endpoints (replace with your actual ones):
# SOIL_API_CONFIG['base_url'] = 'https://your-soil-api.com'
# MANDI_API_CONFIG['base_url'] = 'https://your-mandi-api.com'

# To use these endpoints, update the base_url in each config above
