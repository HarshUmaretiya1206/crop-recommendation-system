import pandas as pd
import pickle
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score
import os

def train_gujarat_specific_model():
    """
    Train a model specifically for Gujarat crops only
    """
    print("🌱 Training Gujarat-specific crop recommendation model...")
    
    # Load the traditional dataset
    df_traditional = pd.read_csv('CropSystem/ML/Crop_recommendation.csv')
    print(f"📊 Traditional dataset loaded: {len(df_traditional)} records")
    
    # Define Gujarat-specific crops (crops actually grown in Gujarat)
    gujarat_crops = [
        'cotton', 'groundnut', 'wheat', 'rice', 'maize', 'sugarcane',
        'bajra', 'jowar', 'sesame', 'mustard', 'castor', 'pigeonpea',
        'mungbean', 'blackgram', 'chickpea', 'pulses', 'oilseeds',
        'vegetables', 'fruits', 'spices', 'medicinal'
    ]
    
    # Filter the dataset to only include Gujarat crops
    df_gujarat_filtered = df_traditional[df_traditional['label'].isin(gujarat_crops)].copy()
    
    print(f"📊 Gujarat-filtered dataset: {len(df_gujarat_filtered)} records")
    print(f"🌾 Gujarat crops: {df_gujarat_filtered['label'].unique()}")
    
    # Traditional features
    traditional_features = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
    X = df_gujarat_filtered[traditional_features].fillna(df_gujarat_filtered[traditional_features].mean())
    y = df_gujarat_filtered['label']
    
    # Encode labels
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)
    
    print(f"🌾 Unique Gujarat crops: {len(label_encoder.classes_)}")
    print(f"Crops: {label_encoder.classes_}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded
    )
    
    # Train model
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=20,
        min_samples_split=3,
        min_samples_leaf=1,
        random_state=42,
        n_jobs=-1
    )
    
    print("🤖 Training Gujarat-specific model...")
    model.fit(X_train, y_train)
    
    # Evaluate model
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"✅ Gujarat-specific model trained successfully!")
    print(f"📈 Accuracy: {accuracy:.3f}")
    
    # Feature importance
    feature_importance = pd.DataFrame({
        'feature': traditional_features,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\n🔍 Feature Importance:")
    print(feature_importance)
    
    # Save model
    os.makedirs('CropSystem/ML', exist_ok=True)
    
    with open('CropSystem/ML/gujarat_specific_model.pkl', 'wb') as f:
        pickle.dump(model, f)
    
    with open('CropSystem/ML/gujarat_specific_encoder.pkl', 'wb') as f:
        pickle.dump(label_encoder, f)
    
    with open('CropSystem/ML/gujarat_specific_features.pkl', 'wb') as f:
        pickle.dump(traditional_features, f)
    
    print("💾 Gujarat-specific model saved successfully!")
    
    return model, label_encoder, traditional_features

def create_gujarat_crop_mapping():
    """
    Create a mapping for better crop recommendations
    """
    gujarat_crop_mapping = {
        'cotton': 'Cotton',
        'groundnut': 'Groundnut', 
        'wheat': 'Wheat',
        'rice': 'Rice',
        'maize': 'Maize',
        'sugarcane': 'Sugarcane',
        'bajra': 'Bajra (Pearl Millet)',
        'jowar': 'Jowar (Sorghum)',
        'sesame': 'Sesame',
        'mustard': 'Mustard',
        'castor': 'Castor Seed',
        'pigeonpea': 'Arhar/Tur (Pigeon Pea)',
        'mungbean': 'Moong (Green Gram)',
        'blackgram': 'Urad (Black Gram)',
        'chickpea': 'Gram (Chickpea)',
        'pulses': 'Pulses',
        'oilseeds': 'Oilseeds',
        'vegetables': 'Vegetables',
        'fruits': 'Fruits',
        'spices': 'Spices',
        'medicinal': 'Medicinal Plants'
    }
    
    # Save mapping
    with open('CropSystem/ML/gujarat_crop_mapping.pkl', 'wb') as f:
        pickle.dump(gujarat_crop_mapping, f)
    
    print("💾 Gujarat crop mapping saved successfully!")
    return gujarat_crop_mapping

if __name__ == "__main__":
    # Train Gujarat-specific model
    model, encoder, features = train_gujarat_specific_model()
    
    # Create crop mapping
    mapping = create_gujarat_crop_mapping()
    
    print("\n🎉 Gujarat-specific crop recommendation system training completed!")
    print("🚀 Ready to serve Gujarat farmers with accurate crop recommendations!")
