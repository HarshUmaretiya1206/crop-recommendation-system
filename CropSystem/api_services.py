import requests
import json
from datetime import datetime, timedelta
import logging
from .config import Config
from .api_endpoints import SOIL_API_CONFIG, MANDI_API_CONFIG

logger = logging.getLogger(__name__)

class APIService:
    def __init__(self):
        # Load configuration
        self.config = Config()
        
        # API Keys from configuration
        self.weather_api_key = self.config.OPENWEATHER_API_KEY
        self.soil_api_key = self.config.SOIL_API_KEY
        self.mandi_api_key = self.config.MANDI_API_KEY
        self.mandi_api_url = self.config.MANDI_API_URL
        
    def get_weather_data(self, location):
        """Fetch weather data from OpenWeatherMap API for Gujarat locations"""
        try:
            if self.weather_api_key == 'YOUR_OPENWEATHER_API_KEY':
                logger.warning("OpenWeatherMap API key not configured")
                return self._get_gujarat_sample_weather_data(location)
                
            url = f"http://api.openweathermap.org/data/2.5/weather"
            params = {
                'q': f"{location},IN",  # India
                'appid': self.weather_api_key,
                'units': 'metric'
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Get rainfall data - try multiple sources
            rainfall = 0
            if 'rain' in data and '1h' in data['rain']:
                rainfall = data['rain']['1h']
            elif 'rain' in data and '3h' in data['rain']:
                rainfall = data['rain']['3h']
            elif 'rain' in data and '24h' in data['rain']:
                rainfall = data['rain']['24h']
            
            # If no rain data, check if it's currently raining
            if rainfall == 0 and 'weather' in data:
                weather_desc = data['weather'][0]['description'].lower()
                if any(word in weather_desc for word in ['rain', 'drizzle', 'shower']):
                    rainfall = 0.5  # Light rain if weather description indicates rain

            # If still zero, fall back to district dummy rainfall while keeping live temp/humidity
            if rainfall == 0:
                try:
                    sample = self._get_gujarat_sample_weather_data(location)
                    if sample and isinstance(sample, dict) and 'rainfall' in sample:
                        rainfall = float(sample['rainfall'])
                except Exception:
                    pass
            
            return {
                'temperature': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'rainfall': rainfall,
                'description': data['weather'][0]['description']
            }
        except Exception as e:
            logger.error(f"Error fetching weather data: {e}")
            return self._get_gujarat_sample_weather_data(location)
    
    def get_soil_data(self, lat, lon, location=None):
        """Fetch soil data using the user's soil API key"""
        try:
            # Check if using mock API - return sample data immediately
            if 'mock-soil-api.local' in SOIL_API_CONFIG['base_url']:
                logger.info("Using mock soil API - returning sample data")
                return self._get_gujarat_sample_soil_data(lat, lon, location)
            
            # Use the user's soil API with the provided key
            soil_api_endpoint = f"{SOIL_API_CONFIG['base_url']}{SOIL_API_CONFIG['endpoint']}"
            
            headers = {
                'Authorization': f"{SOIL_API_CONFIG['auth_type']} {self.soil_api_key}",
                'Content-Type': 'application/json'
            }
            
            params = {
                'lat': lat,
                'lon': lon,
                'format': 'json'
            }
            
            logger.info(f"Fetching soil data from: {soil_api_endpoint}")
            response = requests.get(soil_api_endpoint, headers=headers, params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                soil_data = {
                    'N': data.get('nitrogen', 75.0),
                    'P': data.get('phosphorus', 35.0),
                    'K': data.get('potassium', 180.0),
                    'ph': data.get('ph', 7.2),
                    'organic_carbon': data.get('organic_carbon', 37.5),
                    'soil_type': data.get('soil_type', 'Gujarat soil'),
                    'source': 'Real API'
                }
                logger.info("Successfully fetched soil data from API")
                return soil_data
            else:
                logger.warning(f"Soil API returned status {response.status_code}")
                # Return sample data as fallback
                return self._get_gujarat_sample_soil_data(lat, lon)
                
        except Exception as e:
            logger.error(f"Error fetching soil data: {e}")
            # Return sample data as fallback
            return self._get_gujarat_sample_soil_data(lat, lon)

    def get_soil_data_by_location(self, location):
        """Return best-effort soil data using location-only mapping.
        Useful when coordinates are unavailable or API fails.
        """
        try:
            return self._get_gujarat_sample_soil_data(0, 0, location)
        except Exception:
            # Final fallback - sane defaults
            return {
                'N': 75.0,
                'P': 35.0,
                'K': 180.0,
                'ph': 7.2,
                'organic_carbon': 37.5,
                'soil_type': 'Mixed soil',
                'source': 'Defaults'
            }
    
    def get_location_coordinates(self, location):
        """Get coordinates for Gujarat locations"""
        try:
            if self.weather_api_key == 'YOUR_OPENWEATHER_API_KEY':
                logger.warning("OpenWeatherMap API key not configured")
                return self._get_gujarat_coordinates(location)
                
            url = f"http://api.openweathermap.org/geo/1.0/direct"
            params = {
                'q': f"{location},IN",
                'limit': 1,
                'appid': self.weather_api_key
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data:
                return {
                    'lat': data[0]['lat'],
                    'lon': data[0]['lon']
                }
            return None
        except Exception as e:
            logger.error(f"Error fetching coordinates: {e}")
            return self._get_gujarat_coordinates(location)
    
    def get_mandi_prices(self, crop_name, location=None):
        """Fetch location-specific mandi prices using the user's mandi API key"""
        try:
            # Check if using mock API - return sample data immediately
            if 'mock-mandi-api.local' in MANDI_API_CONFIG['base_url']:
                logger.info("Using mock mandi API - returning sample data")
                return self._get_gujarat_mandi_prices(crop_name, location)
            
            # Use the user's mandi API with the provided key
            mandi_api_endpoint = f"{MANDI_API_CONFIG['base_url']}{MANDI_API_CONFIG['endpoint']}"
            
            headers = {
                'Authorization': f"{MANDI_API_CONFIG['auth_type']} {self.mandi_api_key}",
                'Content-Type': 'application/json'
            }
            
            params = {
                'crop': crop_name.lower(),
                'region': 'gujarat'
            }
            
            logger.info(f"Fetching mandi prices from: {mandi_api_endpoint}")
            response = requests.get(mandi_api_endpoint, headers=headers, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                result = {
                    'crop': crop_name,
                    'price_per_quintal': data.get('price', 2500),
                    'market': data.get('market', 'Gujarat APMC Market'),
                    'date': data.get('date', datetime.now().strftime('%Y-%m-%d')),
                    'region': 'Gujarat, India',
                    'notes': 'Real-time data from API',
                    'source': 'Real API'
                }
                logger.info(f"Successfully fetched mandi prices for {crop_name}")
                return result
            else:
                logger.warning(f"Mandi API returned status {response.status_code}")
                # Return sample data as fallback
                return self._get_gujarat_mandi_prices(crop_name)
                
        except Exception as e:
            logger.error(f"Error fetching mandi prices: {e}")
            # Return sample data as fallback
            return self._get_gujarat_mandi_prices(crop_name)
    
    def get_planting_harvest_times(self, crop_name, location):
        """Get optimal planting and harvest times for Gujarat"""
        try:
            # Gujarat-specific crop calendar based on local agricultural practices
            gujarat_crop_calendar = {
                'cotton': {
                    'planting_start': 'May',
                    'planting_end': 'June',
                    'harvest_start': 'October',
                    'harvest_end': 'November',
                    'gujarat_notes': 'Major crop in Saurashtra and North Gujarat'
                },
                'groundnut': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Important oilseed crop in Saurashtra'
                },
                'wheat': {
                    'planting_start': 'November',
                    'planting_end': 'December',
                    'harvest_start': 'March',
                    'harvest_end': 'April',
                    'gujarat_notes': 'Rabi crop in North and Central Gujarat'
                },
                'rice': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'October',
                    'harvest_end': 'November',
                    'gujarat_notes': 'Kharif crop in South Gujarat'
                },
                'maize': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Popular in Central Gujarat'
                },
                'sugarcane': {
                    'planting_start': 'February',
                    'planting_end': 'March',
                    'harvest_start': 'December',
                    'harvest_end': 'March',
                    'gujarat_notes': 'Major crop in South Gujarat'
                },
                'pulses': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Various pulses grown across Gujarat'
                },
                'oilseeds': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Sesame, mustard, and other oilseeds'
                },
                'vegetables': {
                    'planting_start': 'Year-round',
                    'planting_end': 'Year-round',
                    'harvest_start': 'Year-round',
                    'harvest_end': 'Year-round',
                    'gujarat_notes': 'Tomatoes, onions, potatoes, etc.'
                },
                'muskmelon': {
                    'planting_start': 'February',
                    'planting_end': 'March',
                    'harvest_start': 'May',
                    'harvest_end': 'June',
                    'gujarat_notes': 'Summer fruit crop, popular in North and Central Gujarat'
                },
                'watermelon': {
                    'planting_start': 'January',
                    'planting_end': 'February',
                    'harvest_start': 'April',
                    'harvest_end': 'May',
                    'gujarat_notes': 'Summer fruit crop, grown across Gujarat'
                },
                'cucumber': {
                    'planting_start': 'February',
                    'planting_end': 'March',
                    'harvest_start': 'April',
                    'harvest_end': 'May',
                    'gujarat_notes': 'Summer vegetable crop'
                },
                'tomato': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Kharif vegetable crop, also grown in winter'
                },
                'onion': {
                    'planting_start': 'May',
                    'planting_end': 'June',
                    'harvest_start': 'August',
                    'harvest_end': 'September',
                    'gujarat_notes': 'Important vegetable crop in Gujarat'
                },
                'potato': {
                    'planting_start': 'October',
                    'planting_end': 'November',
                    'harvest_start': 'January',
                    'harvest_end': 'February',
                    'gujarat_notes': 'Rabi vegetable crop'
                },
                'chilli': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Spice crop, popular in Saurashtra'
                },
                'sesame': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Oilseed crop, major in Saurashtra'
                },
                'mustard': {
                    'planting_start': 'October',
                    'planting_end': 'November',
                    'harvest_start': 'February',
                    'harvest_end': 'March',
                    'gujarat_notes': 'Rabi oilseed crop'
                },
                'bajra': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Millet crop, drought-resistant'
                },
                'jowar': {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'September',
                    'harvest_end': 'October',
                    'gujarat_notes': 'Sorghum crop, grown in dry areas'
                }
            }
            
            # Try to find crop by partial match
            crop_name_lower = crop_name.lower()
            for crop_key, crop_data in gujarat_crop_calendar.items():
                if crop_key in crop_name_lower or crop_name_lower in crop_key:
                    return crop_data
            
            # If no match found, return default based on crop type
            if any(word in crop_name_lower for word in ['cotton', 'kapas']):
                return gujarat_crop_calendar['cotton']
            elif any(word in crop_name_lower for word in ['groundnut', 'shengda', 'peanut']):
                return gujarat_crop_calendar['groundnut']
            elif any(word in crop_name_lower for word in ['wheat', 'ghau', 'gahu']):
                return gujarat_crop_calendar['wheat']
            elif any(word in crop_name_lower for word in ['rice', 'chokha', 'chawal']):
                return gujarat_crop_calendar['rice']
            elif any(word in crop_name_lower for word in ['maize', 'makai', 'corn']):
                return gujarat_crop_calendar['maize']
            elif any(word in crop_name_lower for word in ['sugarcane', 'sherdi', 'ganna']):
                return gujarat_crop_calendar['sugarcane']
            elif any(word in crop_name_lower for word in ['castor', 'erandi', 'castor seed']):
                return {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'December',
                    'harvest_end': 'February',
                    'gujarat_notes': 'Major oilseed crop in Gujarat, drought-resistant'
                }
            elif any(word in crop_name_lower for word in ['bajra', 'pearl millet']):
                return gujarat_crop_calendar['bajra']
            elif any(word in crop_name_lower for word in ['jowar', 'sorghum']):
                return gujarat_crop_calendar['jowar']
            elif any(word in crop_name_lower for word in ['sesame', 'til']):
                return gujarat_crop_calendar['sesame']
            elif any(word in crop_name_lower for word in ['mustard', 'sarson', 'rapeseed']):
                return gujarat_crop_calendar['mustard']
            else:
                return {
                    'planting_start': 'June',
                    'planting_end': 'July',
                    'harvest_start': 'October',
                    'harvest_end': 'November',
                    'gujarat_notes': 'Kharif crop - check with local agricultural extension office'
                }
        except Exception as e:
            logger.error(f"Error getting planting/harvest times: {e}")
            return None

    # Gujarat-specific sample data methods
    def _get_gujarat_sample_weather_data(self, location):
        """Return location-specific weather data for Gujarat cities"""
        # Baseline dummy weather (temp/humidity/description) by some major locations
        gujarat_weather = {
            # North Gujarat - Lower rainfall, higher temperatures
            'ahmedabad': {'temperature': 32.5, 'humidity': 45.0, 'rainfall': 1.20, 'description': 'sunny'},
            'gandhinagar': {'temperature': 33.0, 'humidity': 42.0, 'rainfall': 1.10, 'description': 'sunny'},
            'mahesana': {'temperature': 34.2, 'humidity': 35.0, 'rainfall': 0.80, 'description': 'sunny'},
            'patan': {'temperature': 33.5, 'humidity': 38.0, 'rainfall': 0.90, 'description': 'sunny'},
            'banas kantha': {'temperature': 34.0, 'humidity': 40.0, 'rainfall': 0.75, 'description': 'sunny'},
            'sabarkantha': {'temperature': 32.8, 'humidity': 43.0, 'rainfall': 0.95, 'description': 'sunny'},
            
            # Saurashtra - Moderate rainfall, coastal influence
            'rajkot': {'temperature': 33.1, 'humidity': 40.0, 'rainfall': 1.30, 'description': 'sunny'},
            'jamnagar': {'temperature': 32.0, 'humidity': 55.0, 'rainfall': 2.20, 'description': 'clear sky'},
            'bhavnagar': {'temperature': 29.5, 'humidity': 70.0, 'rainfall': 5.50, 'description': 'light rain'},
            'amreli': {'temperature': 31.5, 'humidity': 48.0, 'rainfall': 1.10, 'description': 'sunny'},
            'junagadh': {'temperature': 30.8, 'humidity': 52.0, 'rainfall': 1.40, 'description': 'clear sky'},
            'porbandar': {'temperature': 29.0, 'humidity': 68.0, 'rainfall': 3.50, 'description': 'light rain'},
            'surendranagar': {'temperature': 33.5, 'humidity': 38.0, 'rainfall': 1.00, 'description': 'sunny'},
            'kutch': {'temperature': 35.0, 'humidity': 30.0, 'rainfall': 0.60, 'description': 'hot and dry'},
            
            # South Gujarat - Higher rainfall, humid
            'surat': {'temperature': 30.2, 'humidity': 65.0, 'rainfall': 4.20, 'description': 'partly cloudy'},
            'valsad': {'temperature': 28.5, 'humidity': 75.0, 'rainfall': 8.50, 'description': 'light rain'},
            'navsari': {'temperature': 29.8, 'humidity': 70.0, 'rainfall': 4.80, 'description': 'partly cloudy'},
            'bharuch': {'temperature': 31.0, 'humidity': 60.0, 'rainfall': 2.10, 'description': 'partly cloudy'},
            'narmada': {'temperature': 30.5, 'humidity': 62.0, 'rainfall': 3.20, 'description': 'partly cloudy'},
            'tapi': {'temperature': 29.5, 'humidity': 68.0, 'rainfall': 6.30, 'description': 'light rain'},
            'dangs': {'temperature': 26.0, 'humidity': 80.0, 'rainfall': 12.70, 'description': 'heavy rain'},
            
            # Central Gujarat - Mixed conditions
            'vadodara': {'temperature': 31.8, 'humidity': 50.0, 'rainfall': 1.90, 'description': 'clear sky'},
            'anand': {'temperature': 30.5, 'humidity': 60.0, 'rainfall': 1.60, 'description': 'partly cloudy'},
            'kheda': {'temperature': 31.2, 'humidity': 55.0, 'rainfall': 1.55, 'description': 'clear sky'},
            'panchmahal': {'temperature': 30.8, 'humidity': 58.0, 'rainfall': 2.30, 'description': 'partly cloudy'},
            'dahod': {'temperature': 29.5, 'humidity': 65.0, 'rainfall': 2.40, 'description': 'partly cloudy'},
        }
        # District-wise dummy annual rainfall (mm) - using 2023 values provided
        rainfall_by_district_2023 = {
            'ahmedabad': 715.0,
            'amreli': 920.0,
            'anand': 770.0,
            'aravalli': 675.0,
            'banaskantha': 565.0,
            'bharuch': 1020.0,
            'bhavnagar': 880.0,
            'botad': 890.0,
            'chhota udaipur': 1230.0,
            'dahod': 1290.0,
            'dang': 2680.0,
            'dangs': 2680.0,  # alias
            'devbhoomi dwarka': 1140.0,
            'gandhinagar': 760.0,
            'gir somnath': 1040.0,
            'jamnagar': 910.0,
            'junagadh': 980.0,
            'kheda': 780.0,
            'kutch': 345.0,
            'mehsana': 680.0,
            'mahesana': 680.0,  # alias
            'mahisagar': 930.0,
            'morbi': 830.0,
            'narmada': 1390.0,
            'navsari': 2090.0,
            'panchmahal': 1050.0,
            'patan': 630.0,
            'porbandar': 980.0,
            'rajkot': 960.0,
            'sabarkantha': 685.0,
            'surat': 2420.0,
            'surendranagar': 785.0,
            'tapi': 2320.0,
            'vadodara': 980.0,
            'valsad': 2220.0,
        }

        location_lower = (location or '').lower()

        # Start from baseline weather if available; otherwise use a generic baseline
        selected_weather = None
        for city, weather in gujarat_weather.items():
            if city in location_lower:
                selected_weather = dict(weather)
                break
        if selected_weather is None:
            selected_weather = {'temperature': 31.0, 'humidity': 55.0, 'rainfall': 1.0, 'description': 'clear sky'}

        # Override rainfall from the district-wise table when a match is found
        for district_key, rainfall_mm in rainfall_by_district_2023.items():
            if district_key in location_lower:
                selected_weather['rainfall'] = float(rainfall_mm)
                break

        return selected_weather
    
    def _get_gujarat_sample_soil_data(self, lat, lon, location=None):
        """Return location-specific soil data for Gujarat regions"""
        # Location-specific soil data based on actual Gujarat soil characteristics
        location_soil_data = {
            # North Gujarat - Black soil (Regur)
            'ahmedabad': {'N': 85.0, 'P': 42.0, 'K': 195.0, 'ph': 7.4, 'soil_type': 'Black soil (Regur)'},
            'gandhinagar': {'N': 82.0, 'P': 40.0, 'K': 190.0, 'ph': 7.3, 'soil_type': 'Black soil (Regur)'},
            'mahesana': {'N': 88.0, 'P': 45.0, 'K': 200.0, 'ph': 7.5, 'soil_type': 'Black soil (Regur)'},
            'patan': {'N': 80.0, 'P': 38.0, 'K': 185.0, 'ph': 7.2, 'soil_type': 'Black soil (Regur)'},
            'banas kantha': {'N': 75.0, 'P': 35.0, 'K': 175.0, 'ph': 7.1, 'soil_type': 'Black soil (Regur)'},
            'sabarkantha': {'N': 78.0, 'P': 36.0, 'K': 180.0, 'ph': 7.2, 'soil_type': 'Black soil (Regur)'},
            
            # Saurashtra - Red soil and Black soil
            'rajkot': {'N': 70.0, 'P': 30.0, 'K': 160.0, 'ph': 7.0, 'soil_type': 'Red soil'},
            'jamnagar': {'N': 68.0, 'P': 28.0, 'K': 155.0, 'ph': 6.9, 'soil_type': 'Red soil'},
            'bhavnagar': {'N': 72.0, 'P': 32.0, 'K': 165.0, 'ph': 7.1, 'soil_type': 'Red soil'},
            'amreli': {'N': 65.0, 'P': 25.0, 'K': 150.0, 'ph': 6.8, 'soil_type': 'Red soil'},
            'junagadh': {'N': 67.0, 'P': 27.0, 'K': 152.0, 'ph': 6.9, 'soil_type': 'Red soil'},
            'porbandar': {'N': 63.0, 'P': 24.0, 'K': 148.0, 'ph': 6.7, 'soil_type': 'Red soil'},
            'surendranagar': {'N': 69.0, 'P': 29.0, 'K': 158.0, 'ph': 7.0, 'soil_type': 'Red soil'},
            'kutch': {'N': 60.0, 'P': 22.0, 'K': 140.0, 'ph': 6.5, 'soil_type': 'Sandy soil'},
            
            # South Gujarat - Alluvial soil
            'surat': {'N': 90.0, 'P': 48.0, 'K': 210.0, 'ph': 7.6, 'soil_type': 'Alluvial soil'},
            'valsad': {'N': 92.0, 'P': 50.0, 'K': 215.0, 'ph': 7.7, 'soil_type': 'Alluvial soil'},
            'navsari': {'N': 89.0, 'P': 47.0, 'K': 208.0, 'ph': 7.5, 'soil_type': 'Alluvial soil'},
            'bharuch': {'N': 87.0, 'P': 45.0, 'K': 205.0, 'ph': 7.4, 'soil_type': 'Alluvial soil'},
            'narmada': {'N': 85.0, 'P': 43.0, 'K': 200.0, 'ph': 7.3, 'soil_type': 'Alluvial soil'},
            'tapi': {'N': 88.0, 'P': 46.0, 'K': 212.0, 'ph': 7.6, 'soil_type': 'Alluvial soil'},
            'dangs': {'N': 95.0, 'P': 52.0, 'K': 220.0, 'ph': 7.8, 'soil_type': 'Alluvial soil'},
            
            # Central Gujarat - Mixed soil types
            'vadodara': {'N': 83.0, 'P': 41.0, 'K': 192.0, 'ph': 7.3, 'soil_type': 'Mixed soil'},
            'anand': {'N': 81.0, 'P': 39.0, 'K': 188.0, 'ph': 7.2, 'soil_type': 'Mixed soil'},
            'kheda': {'N': 79.0, 'P': 37.0, 'K': 182.0, 'ph': 7.1, 'soil_type': 'Mixed soil'},
            'panchmahal': {'N': 76.0, 'P': 34.0, 'K': 178.0, 'ph': 7.0, 'soil_type': 'Mixed soil'},
            'dahod': {'N': 74.0, 'P': 33.0, 'K': 175.0, 'ph': 6.9, 'soil_type': 'Mixed soil'},
        }
        
        # Get location-specific data or default
        location_lower = location.lower() if location else ''
        soil_data = location_soil_data.get(location_lower, {
            'N': 75.0, 'P': 35.0, 'K': 180.0, 'ph': 7.2, 'soil_type': 'Mixed soil'
        })
        
        return {
            'N': soil_data['N'],
            'P': soil_data['P'],
            'K': soil_data['K'],
            'ph': soil_data['ph'],
            'organic_carbon': 37.5,
            'soil_type': soil_data['soil_type'],
            'source': 'Location-specific sample data'
        }
    
    def _get_gujarat_coordinates(self, location):
        """Return coordinates for major Gujarat cities"""
        gujarat_cities = {
            'ahmedabad': {'lat': 23.0225, 'lon': 72.5714},
            'surat': {'lat': 21.1702, 'lon': 72.8311},
            'vadodara': {'lat': 22.3072, 'lon': 73.1812},
            'rajkot': {'lat': 22.3039, 'lon': 70.8022},
            'bhavnagar': {'lat': 21.7645, 'lon': 72.1519},
            'jamnagar': {'lat': 22.4707, 'lon': 70.0737},
            'anand': {'lat': 22.5607, 'lon': 72.9628},
            'mehsana': {'lat': 23.5986, 'lon': 72.3764},
            'gandhinagar': {'lat': 23.2156, 'lon': 72.6369},
            'bharuch': {'lat': 21.6948, 'lon': 72.9805},
            'nadiad': {'lat': 22.6939, 'lon': 72.8616},
            'patan': {'lat': 23.8507, 'lon': 72.1147}
        }
        
        location_lower = location.lower()
        for city, coords in gujarat_cities.items():
            if city in location_lower:
                return coords
        
        # Default to Ahmedabad coordinates
        return {'lat': 23.0225, 'lon': 72.5714}
    
    def _get_gujarat_mandi_prices(self, crop_name, location=None):
        """Return location-specific mandi prices for Gujarat markets"""
        # Gujarat mandi prices (approximate, based on recent trends)
        gujarat_crop_prices = {
            'cotton': 6500,      # Major crop in Gujarat
            'groundnut': 5200,   # Important oilseed
            'wheat': 2200,       # Rabi crop
            'rice': 2800,        # Kharif crop
            'maize': 1800,       # Popular in Central Gujarat
            'sugarcane': 320,    # Major crop in South Gujarat
            'pulses': 4500,      # Various pulses
            'oilseeds': 3800,    # Sesame, mustard, etc.
            'vegetables': 1500,  # Tomatoes, onions, etc.
            'fruits': 2800,      # Mangoes, bananas, etc.
            'muskmelon': 1800,   # Summer fruit
            'watermelon': 1200,  # Summer fruit
            'cucumber': 800,     # Summer vegetable
            'tomato': 1200,      # Important vegetable
            'onion': 1000,       # Important vegetable
            'potato': 1400,      # Rabi vegetable
            'chilli': 8000,      # Spice crop
            'sesame': 4500,      # Oilseed
            'mustard': 4200,     # Oilseed
            'bajra': 1600,       # Millet
            'jowar': 1400,       # Sorghum
            'castor': 3500,      # Castor seed
            'castor seed': 3500, # Castor seed
            'erandi': 3500,      # Castor seed in Gujarati
            'arhar': 6000,       # Pigeon pea
            'tur': 6000,         # Pigeon pea
            'moong': 7000,       # Green gram
            'urad': 6500,        # Black gram
            'moth': 5500,        # Moth bean
            'gram': 4500,        # Chickpea
            'rapeseed': 4200,    # Rapeseed
            'mustard': 4200,     # Mustard
            'banana': 2000,      # Banana
            'mango': 3000,       # Mango
            'coconut': 1500,     # Coconut
            'spices': 5000,      # General spices
            'medicinal': 8000    # Medicinal plants
        }
        
        # Try exact match first
        price = gujarat_crop_prices.get(crop_name.lower(), None)
        
        # If no exact match, try partial matching
        if price is None:
            crop_name_lower = crop_name.lower()
            for crop_key, crop_price in gujarat_crop_prices.items():
                if crop_key in crop_name_lower or crop_name_lower in crop_key:
                    price = crop_price
                    break
            
            # If still no match, use default
            if price is None:
                price = 2500
        
        # Location-specific price adjustments and market names
        location_adjustments = {
            # North Gujarat - Higher prices due to better infrastructure
            'ahmedabad': {'adjustment': 1.05, 'market': 'APMC Ahmedabad'},
            'gandhinagar': {'adjustment': 1.03, 'market': 'APMC Gandhinagar'},
            'mahesana': {'adjustment': 1.02, 'market': 'APMC Mehsana'},
            'patan': {'adjustment': 1.01, 'market': 'APMC Patan'},
            'banas kantha': {'adjustment': 1.00, 'market': 'APMC Banaskantha'},
            'sabarkantha': {'adjustment': 1.01, 'market': 'APMC Sabarkantha'},
            
            # Saurashtra - Moderate prices
            'rajkot': {'adjustment': 0.95, 'market': 'APMC Rajkot'},
            'jamnagar': {'adjustment': 0.94, 'market': 'APMC Jamnagar'},
            'bhavnagar': {'adjustment': 0.93, 'market': 'APMC Bhavnagar'},
            'amreli': {'adjustment': 0.92, 'market': 'APMC Amreli'},
            'junagadh': {'adjustment': 0.91, 'market': 'APMC Junagadh'},
            'porbandar': {'adjustment': 0.90, 'market': 'APMC Porbandar'},
            'surendranagar': {'adjustment': 0.92, 'market': 'APMC Surendranagar'},
            'kutch': {'adjustment': 0.88, 'market': 'APMC Kutch'},
            
            # South Gujarat - Higher prices due to better market access
            'surat': {'adjustment': 1.08, 'market': 'APMC Surat'},
            'valsad': {'adjustment': 1.07, 'market': 'APMC Valsad'},
            'navsari': {'adjustment': 1.06, 'market': 'APMC Navsari'},
            'bharuch': {'adjustment': 1.05, 'market': 'APMC Bharuch'},
            'narmada': {'adjustment': 1.04, 'market': 'APMC Narmada'},
            'tapi': {'adjustment': 1.03, 'market': 'APMC Tapi'},
            'dangs': {'adjustment': 1.02, 'market': 'APMC Dangs'},
            
            # Central Gujarat - Mixed prices
            'vadodara': {'adjustment': 1.00, 'market': 'APMC Vadodara'},
            'anand': {'adjustment': 0.99, 'market': 'APMC Anand'},
            'kheda': {'adjustment': 0.98, 'market': 'APMC Kheda'},
            'panchmahal': {'adjustment': 0.97, 'market': 'APMC Panchmahal'},
            'dahod': {'adjustment': 0.96, 'market': 'APMC Dahod'},
        }
        
        # Get location-specific adjustment
        location_lower = location.lower() if location else 'ahmedabad'
        location_data = location_adjustments.get(location_lower, {'adjustment': 1.00, 'market': f'APMC {location}'})
        
        # Apply location-specific price adjustment
        adjusted_price = int(price * location_data['adjustment'])
        
        return {
            'crop': crop_name,
            'price_per_quintal': adjusted_price,
            'market': location_data['market'],
            'date': datetime.now().strftime('%Y-%m-%d'),
            'region': f'{location}, Gujarat, India',
            'notes': f'Location-specific prices for {location}',
            'source': 'Location-adjusted sample data'
        }

# Global API service instance
api_service = APIService()
