import pandas as pd
import pickle
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score
import os

def retrain_gujarat_model():
    """Retrain the Gujarat-specific model with correct data"""
    
    # Load the correct dataset
    df = pd.read_csv('CropSystem/ML/Final.csv')
    
    # Filter for Gujarat data only
    df_gujarat = df[df['State'] == 'Gujarat'].copy()
    
    print(f"📊 Total Gujarat records: {len(df_gujarat)}")
    print(f"🌾 Unique crops in Gujarat: {df_gujarat['Crop'].nunique()}")
    print(f"Crops: {sorted(df_gujarat['Crop'].unique())}")
    
    # Map crop names to standardized names
    crop_mapping = {
        'Groundnut': 'groundnut',
        'Bajra': 'bajra', 
        'Jowar': 'jowar',
        'Wheat': 'wheat',
        'Rice': 'rice',
        'Maize': 'maize',
        'Sugarcane': 'sugarcane'
    }
    
    # Filter to only crops we have mapping for
    df_gujarat = df_gujarat[df_gujarat['Crop'].isin(crop_mapping.keys())].copy()
    df_gujarat['crop_label'] = df_gujarat['Crop'].map(crop_mapping)
    
    print(f"📊 Filtered dataset: {len(df_gujarat)} records")
    print(f"🌾 Crop distribution:")
    print(df_gujarat['crop_label'].value_counts())
    
    # Create features from available columns
    # Map to our expected feature names
    feature_mapping = {
        'avgTemp': 'temperature',
        'Precipitation': 'rainfall', 
        'vapPressure': 'humidity'
    }
    
    # Create synthetic N, P, K, pH based on location and crop type
    # This is a simplified approach - in real scenario, you'd have actual soil data
    np.random.seed(42)
    
    # Generate synthetic soil data based on crop requirements
    soil_data = {
        'groundnut': {'N': 70, 'P': 30, 'K': 160, 'ph': 7.0},
        'bajra': {'N': 60, 'P': 25, 'K': 150, 'ph': 6.8},
        'jowar': {'N': 65, 'P': 28, 'K': 155, 'ph': 6.9},
        'wheat': {'N': 80, 'P': 40, 'K': 180, 'ph': 7.2},
        'rice': {'N': 90, 'P': 45, 'K': 200, 'ph': 7.5},
        'maize': {'N': 75, 'P': 35, 'K': 170, 'ph': 7.1},
        'sugarcane': {'N': 85, 'P': 42, 'K': 190, 'ph': 7.3}
    }
    
    # Add synthetic soil data
    for crop, soil in soil_data.items():
        mask = df_gujarat['crop_label'] == crop
        df_gujarat.loc[mask, 'N'] = soil['N'] + np.random.normal(0, 5, mask.sum())
        df_gujarat.loc[mask, 'P'] = soil['P'] + np.random.normal(0, 3, mask.sum())
        df_gujarat.loc[mask, 'K'] = soil['K'] + np.random.normal(0, 10, mask.sum())
        df_gujarat.loc[mask, 'ph'] = soil['ph'] + np.random.normal(0, 0.2, mask.sum())
    
    # Prepare features
    features = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
    
    # Map column names
    df_gujarat['temperature'] = df_gujarat['avgTemp']
    df_gujarat['humidity'] = df_gujarat['vapPressure']
    df_gujarat['rainfall'] = df_gujarat['Precipitation']
    
    X = df_gujarat[features].fillna(df_gujarat[features].mean())
    y = df_gujarat['crop_label']
    
    print(f"🔍 Feature statistics:")
    print(X.describe())
    
    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    print(f"🌾 Unique crops: {len(label_encoder.classes_)}")
    print(f"Crops: {label_encoder.classes_}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Train model with better parameters
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced'  # Handle class imbalance
    )
    
    print("🤖 Training improved Gujarat-specific model...")
    model.fit(X_train, y_train)
    
    # Evaluate model
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"✅ Model trained successfully!")
    print(f"📈 Accuracy: {accuracy:.3f}")
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': features,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\n🔍 Feature Importance:")
    print(feature_importance)
    
    # Test predictions with different inputs
    print("\n🧪 Testing model with different inputs:")
    test_cases = [
        ([85, 42, 195, 32.5, 45, 7.4, 0], "Ahmedabad-like"),
        ([70, 30, 160, 33.1, 40, 7.0, 0], "Rajkot-like"),
        ([90, 48, 210, 30.2, 65, 7.6, 2.5], "Surat-like"),
        ([60, 25, 150, 35.0, 30, 6.5, 0], "Kutch-like"),
        ([75, 35, 170, 31.0, 50, 7.1, 1.0], "Vadodara-like")
    ]
    
    for test_input, description in test_cases:
        test_df = pd.DataFrame([test_input], columns=features)
        prediction = model.predict(test_df)
        predicted_crop = label_encoder.inverse_transform(prediction)[0]
        print(f"{description}: {predicted_crop}")
    
    # Save the improved model
    model_path = 'CropSystem/ML/gujarat_specific_model.pkl'
    encoder_path = 'CropSystem/ML/gujarat_specific_encoder.pkl'
    features_path = 'CropSystem/ML/gujarat_specific_features.pkl'
    
    with open(model_path, 'wb') as f:
        pickle.dump(model, f)
    
    with open(encoder_path, 'wb') as f:
        pickle.dump(label_encoder, f)
        
    with open(features_path, 'wb') as f:
        pickle.dump(features, f)
    
    print(f"\n💾 Model saved to {model_path}")
    print(f"💾 Encoder saved to {encoder_path}")
    print(f"💾 Features saved to {features_path}")
    
    return model, label_encoder, features

if __name__ == "__main__":
    retrain_gujarat_model()
