from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import pickle
import numpy as np
import json
import pandas as pd
from .forms import CropForm
from .api_services import api_service
from .gujarat_config import GUJARAT_REGIONS, GUJARAT_CROPS, GUJARAT_APMC_MARKETS

# Load Gujarat-specific ML model (only Gujarat crops)
try:
    gujarat_specific_model = pickle.load(open('CropSystem/ML/gujarat_specific_model.pkl', 'rb'))
    gujarat_specific_encoder = pickle.load(open('CropSystem/ML/gujarat_specific_encoder.pkl', 'rb'))
    gujarat_specific_features = pickle.load(open('CropSystem/ML/gujarat_specific_features.pkl', 'rb'))
    gujarat_crop_mapping = pickle.load(open('CropSystem/ML/gujarat_crop_mapping.pkl', 'rb'))
    print("✅ Gujarat-specific model loaded successfully")
except:
    gujarat_specific_model = None
    gujarat_specific_encoder = None
    gujarat_specific_features = None
    gujarat_crop_mapping = None
    print("❌ Gujarat-specific model not available")

# No backup model needed - using only Gujarat-specific model

# Load district-crop database
try:
    district_crop_db = pd.read_csv('CropSystem/ML/district_crop_database.csv')
except:
    district_crop_db = None

def home(request):
    """Main view for Gujarat crop prediction"""
    predicted_crop = None
    crop_info = None
    alternative_crops = []
    form = CropForm()
    
    if request.method == 'POST':
        form = CropForm(request.POST)
        if form.is_valid():
            try:
                # Get form data
                location = form.cleaned_data['location']
                N = form.cleaned_data.get('N', 0)
                P = form.cleaned_data.get('P', 0)
                K = form.cleaned_data.get('K', 0)
                ph = form.cleaned_data.get('ph', 0)
                rainfall = form.cleaned_data.get('rainfall', 0)
                temperature = form.cleaned_data.get('temperature', 0)
                humidity = form.cleaned_data.get('humidity', 0)

                # Predict using Gujarat-specific model (only Gujarat crops)
                if gujarat_specific_model and gujarat_specific_encoder:
                    # Use traditional features: [N, P, K, temperature, humidity, ph, rainfall]
                    # Create DataFrame with proper feature names to avoid sklearn warning
                    import pandas as pd
                    features_df = pd.DataFrame([[N, P, K, temperature, humidity, ph, rainfall]], 
                                             columns=['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall'])
                    prediction = gujarat_specific_model.predict(features_df)
                    predicted_crop_key = gujarat_specific_encoder.inverse_transform(prediction)[0]

                    # Compute alternative crops (top-3 by probability) when available
                    try:
                        if hasattr(gujarat_specific_model, 'predict_proba'):
                            proba = gujarat_specific_model.predict_proba(features_df)[0]
                            classes = gujarat_specific_encoder.inverse_transform(
                                np.arange(len(proba))
                            )
                            # Pair and sort
                            class_probs = sorted(
                                [(cls, float(p)) for cls, p in zip(classes, proba)],
                                key=lambda x: x[1],
                                reverse=True
                            )
                            for cls, p in class_probs:
                                if cls == predicted_crop_key:
                                    continue
                                # Map pretty name
                                name = gujarat_crop_mapping.get(cls, cls.title()) if gujarat_crop_mapping else cls.title()
                                alternative_crops.append({
                                    'name': name,
                                    'probability': round(p * 100.0, 1)
                                })
                                if len(alternative_crops) >= 3:
                                    break
                    except Exception:
                        pass
                    
                    # Map to proper crop name
                    if gujarat_crop_mapping and predicted_crop_key in gujarat_crop_mapping:
                        predicted_crop = gujarat_crop_mapping[predicted_crop_key]
                    else:
                        predicted_crop = predicted_crop_key.title()
                    
                    # Get Gujarat-specific crop information
                    crop_info = get_gujarat_crop_info(predicted_crop, location)
                else:
                    predicted_crop = "Model not available"

                # Fallback alternatives based on district historical production if none collected
                if not alternative_crops and district_crop_db is not None and location:
                    try:
                        district_rows = district_crop_db[
                            district_crop_db['district'].str.lower() == location.lower()
                        ].sort_values('avg_production', ascending=False)
                        for _, row in district_rows.iterrows():
                            crop_key = str(row['crop'])
                            pretty = crop_key.title()
                            if gujarat_crop_mapping:
                                # try mapping if key stored lowercase
                                pretty = gujarat_crop_mapping.get(crop_key.lower(), pretty)
                            if pretty != predicted_crop and pretty not in [c['name'] for c in alternative_crops]:
                                alternative_crops.append({'name': pretty, 'probability': None})
                            if len(alternative_crops) >= 3:
                                break
                    except Exception:
                        pass

            except Exception as e:
                print("Error during prediction:", e)
                predicted_crop = "Error occurred during prediction"

    return render(request, 'index.html', {
        'form': form,
        'predicted_crop': predicted_crop,
        'crop_info': crop_info,
        'gujarat_regions': GUJARAT_REGIONS,
        'gujarat_crops': GUJARAT_CROPS,
        'alternative_crops': alternative_crops
    })

def dashboard(request):
    """Gujarat agricultural dashboard"""
    if district_crop_db is None:
        return render(request, 'dashboard.html', {'error': 'District data not available'})
    
    # Get district statistics
    district_stats = district_crop_db.groupby('district').agg({
        'crop': 'count',
        'avg_area': 'sum',
        'avg_production': 'sum',
        'avg_temp': 'mean',
        'avg_rainfall': 'mean'
    }).reset_index()
    district_stats.columns = ['district', 'crop_count', 'total_area', 'total_production', 'avg_temp', 'avg_rainfall']
    
    # Get crop statistics
    crop_stats = district_crop_db.groupby('crop').agg({
        'district': 'count',
        'avg_area': 'mean',
        'avg_production': 'mean',
        'avg_temp': 'mean',
        'avg_rainfall': 'mean'
    }).reset_index()
    crop_stats.columns = ['crop', 'district_count', 'avg_area', 'avg_production', 'avg_temp', 'avg_rainfall']
    
    # Get top crops by production
    top_crops = crop_stats.nlargest(10, 'avg_production')
    
    # Get top districts by production
    top_districts = district_stats.nlargest(10, 'total_production')
    
    # Get seasonal data
    seasonal_data = get_seasonal_analysis()
    
    # Prepare chart data (first 5 entries)
    top_crops_labels = top_crops['crop'].head(5).tolist()
    top_crops_values = [float(v) for v in top_crops['avg_production'].head(5).tolist()]
    
    top_districts_labels = top_districts['district'].head(5).tolist()
    top_districts_values = [float(v) for v in top_districts['total_production'].head(5).tolist()]
    
    context = {
        'district_stats': district_stats.to_dict('records'),
        'crop_stats': crop_stats.to_dict('records'),
        'top_crops': top_crops.to_dict('records'),
        'top_districts': top_districts.to_dict('records'),
        'seasonal_data': seasonal_data,
        'total_districts': len(district_stats),
        'total_crops': len(crop_stats),
        'gujarat_regions': GUJARAT_REGIONS,
        # Chart.js arrays
        'top_crops_labels': json.dumps(top_crops_labels),
        'top_crops_values': json.dumps(top_crops_values),
        'top_districts_labels': json.dumps(top_districts_labels),
        'top_districts_values': json.dumps(top_districts_values)
    }
    
    return render(request, 'dashboard.html', context)

def district_detail(request, district_name):
    """Detailed view for a specific district"""
    if district_crop_db is None:
        return render(request, 'district_detail.html', {'error': 'District data not available'})
    
    # Filter data for specific district
    district_data = district_crop_db[district_crop_db['district'].str.lower() == district_name.lower()]
    
    if district_data.empty:
        return render(request, 'district_detail.html', {'error': 'District not found'})
    
    # Get district statistics
    district_info = {
        'name': district_name,
        'total_crops': len(district_data),
        'avg_temp': district_data['avg_temp'].mean(),
        'avg_rainfall': district_data['avg_rainfall'].mean(),
        'total_area': district_data['avg_area'].sum(),
        'total_production': district_data['avg_production'].sum()
    }
    
    # Get crops for this district and normalize fields
    raw_crops = district_data.to_dict('records')
    crops = []
    try:
        import ast
        for item in raw_crops:
            normalized = dict(item)
            seasons_val = normalized.get('seasons')
            if isinstance(seasons_val, str):
                try:
                    parsed = ast.literal_eval(seasons_val)
                    if isinstance(parsed, (list, tuple)):
                        normalized['seasons'] = list(parsed)
                    else:
                        normalized['seasons'] = [str(parsed)]
                except Exception:
                    normalized['seasons'] = [seasons_val]
            elif seasons_val is None:
                normalized['seasons'] = []
            # Ensure numeric types are JSON serializable primitives
            for k in ['avg_area', 'avg_production', 'avg_temp', 'avg_rainfall']:
                if k in normalized:
                    try:
                        normalized[k] = float(normalized[k])
                    except Exception:
                        pass
            crops.append(normalized)
    except Exception:
        crops = raw_crops
    
    # Get region information
    region_info = get_district_region(district_name)
    
    context = {
        'district_info': district_info,
        'crops': crops,
        'region_info': region_info,
        'gujarat_crops': GUJARAT_CROPS
    }
    
    return render(request, 'district_detail.html', context)

@csrf_exempt
def fetch_location_data(request):
    """API endpoint to fetch data for a Gujarat location"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            location = data.get('location')
            
            if not location:
                return JsonResponse({'error': 'Location is required'}, status=400)
            
            # Get weather data
            weather_data = api_service.get_weather_data(location)
            if not weather_data:
                return JsonResponse({'error': 'Could not fetch weather data'}, status=400)
            
            # Get coordinates for soil data
            coords = api_service.get_location_coordinates(location)
            soil_data = None
            if coords:
                soil_data = api_service.get_soil_data(coords['lat'], coords['lon'], location)
            # Fallback to location-based soil mapping when API/coords fail
            if not soil_data:
                soil_data = api_service.get_soil_data_by_location(location)
            
            # Get Gujarat-specific data
            gujarat_data = get_gujarat_location_data(location)
            
            # Combine all data
            response_data = {
                'weather': weather_data,
                'soil': soil_data or {},
                'coordinates': coords,
                'gujarat_info': gujarat_data
            }
            
            return JsonResponse(response_data)
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def get_crop_prices(request):
    """API endpoint to get mandi prices for a crop in Gujarat"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            crop_name = data.get('crop')
            
            if not crop_name:
                return JsonResponse({'error': 'Crop name is required'}, status=400)
            
            prices = api_service.get_mandi_prices(crop_name)
            return JsonResponse(prices)
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def get_gujarat_crop_info(crop_name, location):
    """Get Gujarat-specific crop information"""
    try:
        # Get basic crop info from config
        crop_info = GUJARAT_CROPS.get(crop_name.lower(), {})
        
        # Get district-specific data
        district_data = None
        if district_crop_db is not None:
            district_data = district_crop_db[
                (district_crop_db['district'].str.lower() == location.lower()) &
                (district_crop_db['crop'].str.lower() == crop_name.lower())
            ]
        
        # Get planting and harvest times
        timing_info = api_service.get_planting_harvest_times(crop_name, location)
        if not timing_info:
            timing_info = {
                'planting_start': 'June',
                'planting_end': 'July',
                'harvest_start': 'October',
                'harvest_end': 'November',
                'gujarat_notes': 'Kharif crop - check with local agricultural extension office'
            }
        
        # Get location-specific mandi prices
        price_info = api_service.get_mandi_prices(crop_name, location)
        if not price_info:
            price_info = {
                'crop': crop_name,
                'price_per_quintal': 2500,
                'market': f'{location} APMC Market',
                'date': '2025-09-21',
                'region': f'{location}, Gujarat, India',
                'notes': 'Sample data',
                'source': 'Default'
            }
        
        # Get APMC market info
        apmc_info = get_apmc_info(location)
        
        # Get region information
        region_info = get_district_region(location)
        
        # Get additional features
        additional_features = get_additional_crop_features(crop_name, location)
        
        return {
            'crop_info': crop_info,
            'district_data': district_data.to_dict('records')[0] if not district_data.empty else None,
            'timing': timing_info,
            'prices': price_info,
            'apmc_info': apmc_info,
            'region': region_info,
            'additional_features': additional_features
        }
    except Exception as e:
        print(f"Error getting Gujarat crop info: {e}")
        return None

def get_gujarat_location_data(location):
    """Get Gujarat-specific location data"""
    try:
        # Get region information
        region = get_district_region(location)
        
        # Get district data
        district_data = None
        if district_crop_db is not None:
            district_data = district_crop_db[district_crop_db['district'].str.lower() == location.lower()]
        
        return {
            'region': region,
            'district_data': district_data.to_dict('records') if district_data is not None and not district_data.empty else [],
            'apmc_markets': get_apmc_info(location)
        }
    except Exception as e:
        print(f"Error getting Gujarat location data: {e}")
        return {}

def get_district_region(district_name):
    """Get the region for a district"""
    for region, info in GUJARAT_REGIONS.items():
        if district_name in info['districts']:
            return {
                'name': region,
                'info': info
            }
    return None

def get_apmc_info(location):
    """Get APMC market information for a location"""
    location_key = location.lower().replace(' ', '_')
    return GUJARAT_APMC_MARKETS.get(location_key, {})

def get_additional_crop_features(crop_name, location):
    """Get additional features for crop recommendation"""
    try:
        # Get weather forecast (simplified)
        weather_forecast = api_service.get_weather_data(location)
        
        # Get soil health recommendations
        soil_recommendations = get_soil_recommendations(crop_name, location)
        
        # Get pest and disease alerts
        pest_alerts = get_pest_disease_alerts(crop_name, location)
        
        # Get irrigation recommendations
        irrigation_info = get_irrigation_recommendations(crop_name, location)
        
        # Get fertilizer recommendations
        fertilizer_info = get_fertilizer_recommendations(crop_name, location)
        
        # Get market trends
        market_trends = get_market_trends(crop_name)
        
        # Get government schemes
        govt_schemes = get_government_schemes(crop_name, location)
        
        return {
            'weather_forecast': weather_forecast,
            'soil_recommendations': soil_recommendations,
            'pest_alerts': pest_alerts,
            'irrigation_info': irrigation_info,
            'fertilizer_info': fertilizer_info,
            'market_trends': market_trends,
            'govt_schemes': govt_schemes
        }
    except Exception as e:
        print(f"Error getting additional features: {e}")
        return {}

def get_soil_recommendations(crop_name, location):
    """Get soil health recommendations for the crop"""
    crop_soil_requirements = {
        'cotton': {'ph_range': '6.0-8.0', 'organic_matter': '1.5-2.0%', 'drainage': 'Well-drained'},
        'groundnut': {'ph_range': '6.0-7.5', 'organic_matter': '1.0-1.5%', 'drainage': 'Well-drained'},
        'wheat': {'ph_range': '6.0-7.5', 'organic_matter': '1.5-2.0%', 'drainage': 'Moderately well-drained'},
        'rice': {'ph_range': '5.5-7.0', 'organic_matter': '2.0-3.0%', 'drainage': 'Poorly drained'},
        'maize': {'ph_range': '6.0-7.5', 'organic_matter': '1.5-2.0%', 'drainage': 'Well-drained'},
        'sugarcane': {'ph_range': '6.0-7.5', 'organic_matter': '2.0-3.0%', 'drainage': 'Well-drained'}
    }
    
    return crop_soil_requirements.get(crop_name.lower(), {
        'ph_range': '6.0-7.5',
        'organic_matter': '1.5-2.0%',
        'drainage': 'Well-drained'
    })

def get_pest_disease_alerts(crop_name, location):
    """Get pest and disease alerts for the crop"""
    common_pests = {
        'cotton': ['Bollworm', 'Whitefly', 'Aphids', 'Thrips'],
        'groundnut': ['Leaf miner', 'Aphids', 'Termites', 'White grub'],
        'wheat': ['Aphids', 'Army worm', 'Rust', 'Smut'],
        'rice': ['Brown plant hopper', 'Stem borer', 'Leaf folder', 'Blast'],
        'maize': ['Stem borer', 'Aphids', 'Army worm', 'Downy mildew'],
        'sugarcane': ['Stem borer', 'White grub', 'Red rot', 'Smut']
    }
    
    return {
        'common_pests': common_pests.get(crop_name.lower(), ['General pests']),
        'prevention_tips': 'Use integrated pest management, crop rotation, and resistant varieties',
        'alert_level': 'Moderate'
    }

def get_irrigation_recommendations(crop_name, location):
    """Get irrigation recommendations"""
    irrigation_requirements = {
        'cotton': {'frequency': 'Every 7-10 days', 'method': 'Drip irrigation', 'water_requirement': '500-600mm'},
        'groundnut': {'frequency': 'Every 10-12 days', 'method': 'Sprinkler irrigation', 'water_requirement': '400-500mm'},
        'wheat': {'frequency': 'Every 15-20 days', 'method': 'Flood irrigation', 'water_requirement': '300-400mm'},
        'rice': {'frequency': 'Continuous', 'method': 'Flood irrigation', 'water_requirement': '1000-1200mm'},
        'maize': {'frequency': 'Every 8-10 days', 'method': 'Drip irrigation', 'water_requirement': '500-600mm'},
        'sugarcane': {'frequency': 'Every 10-15 days', 'method': 'Furrow irrigation', 'water_requirement': '1500-2000mm'}
    }
    
    return irrigation_requirements.get(crop_name.lower(), {
        'frequency': 'As needed',
        'method': 'Drip irrigation',
        'water_requirement': '500-600mm'
    })

def get_fertilizer_recommendations(crop_name, location):
    """Get fertilizer recommendations"""
    fertilizer_requirements = {
        'cotton': {'N': '80-100 kg/ha', 'P': '40-50 kg/ha', 'K': '40-50 kg/ha', 'organic': '10-15 tons/ha'},
        'groundnut': {'N': '20-30 kg/ha', 'P': '50-60 kg/ha', 'K': '40-50 kg/ha', 'organic': '5-10 tons/ha'},
        'wheat': {'N': '100-120 kg/ha', 'P': '50-60 kg/ha', 'K': '40-50 kg/ha', 'organic': '10-15 tons/ha'},
        'rice': {'N': '120-150 kg/ha', 'P': '60-80 kg/ha', 'K': '60-80 kg/ha', 'organic': '15-20 tons/ha'},
        'maize': {'N': '120-150 kg/ha', 'P': '60-80 kg/ha', 'K': '60-80 kg/ha', 'organic': '10-15 tons/ha'},
        'sugarcane': {'N': '200-250 kg/ha', 'P': '80-100 kg/ha', 'K': '100-120 kg/ha', 'organic': '20-25 tons/ha'}
    }
    
    return fertilizer_requirements.get(crop_name.lower(), {
        'N': '80-100 kg/ha',
        'P': '40-50 kg/ha',
        'K': '40-50 kg/ha',
        'organic': '10-15 tons/ha'
    })

def get_market_trends(crop_name):
    """Get market trends for the crop"""
    return {
        'current_trend': 'Stable',
        'price_forecast': 'Moderate increase expected',
        'demand_level': 'High',
        'export_potential': 'Good',
        'seasonal_variation': 'Prices peak during harvest season'
    }

def get_government_schemes(crop_name, location):
    """Get relevant government schemes"""
    return {
        'pm_kisan': 'PM-KISAN scheme provides ₹6000/year to farmers',
        'crop_insurance': 'Pradhan Mantri Fasal Bima Yojana for crop insurance',
        'soil_health': 'Soil Health Card scheme for soil testing',
        'irrigation': 'Pradhan Mantri Krishi Sinchai Yojana for irrigation',
        'market': 'e-NAM for better market access'
    }

def get_seasonal_analysis():
    """Get seasonal analysis data"""
    if district_crop_db is None:
        return {}
    
    # This would need to be implemented based on the season data in the CSV
    # For now, return basic structure
    return {
        'kharif': {'crops': [], 'districts': []},
        'rabi': {'crops': [], 'districts': []},
        'summer': {'crops': [], 'districts': []}
    }