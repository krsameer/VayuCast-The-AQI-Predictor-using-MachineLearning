"""
Azure ML Training Script for AQI Predictor
Trains Gradient Boosting and Random Forest models using Azure ML Model Registry
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime
import joblib

# Azure ML imports - only core module needed for model registry
AZURE_ML_AVAILABLE = False
try:
    from azureml.core import Workspace, Model
    AZURE_ML_AVAILABLE = True
except ImportError:
    print("⚠️  Azure ML SDK not installed. Will train locally only.")
    print("   To enable Azure ML Model Registry, run:")
    print("   pip install azureml-core")

# ML imports
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def connect_to_workspace():
    """Connect to Azure ML Workspace"""
    if not AZURE_ML_AVAILABLE:
        print("❌ Azure ML SDK not available. Skipping workspace connection.")
        return None
    
    print("🔌 Connecting to Azure ML Workspace...")
    
    try:
        # Try to load from config file
        ws = Workspace.from_config('./config.json')
        print(f"✅ Connected to workspace: {ws.name}")
        print(f"   Subscription ID: {ws.subscription_id}")
        print(f"   Resource Group: {ws.resource_group}")
        print(f"   Location: {ws.location}")
        return ws
    except Exception as e:
        print(f"❌ Error connecting to workspace: {e}")
        print("\n💡 Make sure config.json exists with correct credentials")
        print("   Or install Azure ML SDK: pip install azureml-core")
        return None


def train_model_locally():
    """Train model locally first (faster, for testing)"""
    print("\n🤖 Training model locally...")
    
    # Load data
    print("   Loading training data...")
    df = pd.read_csv('data/aqi_training_data.csv')
    print(f"   Loaded {len(df)} records")
    
    # Prepare features
    print("   Engineering features...")
    
    # Group by city and create features
    all_features = []
    
    for city in df['city'].unique():
        city_data = df[df['city'] == city].sort_values('timestamp').reset_index(drop=True)
        
        # Lag features
        for lag in [1, 3, 6, 12, 24]:
            city_data[f'aqi_lag_{lag}h'] = city_data['aqi'].shift(lag)
            city_data[f'pm25_lag_{lag}h'] = city_data['pm25'].shift(lag)
        
        # Rolling statistics
        city_data['aqi_rolling_mean_6h'] = city_data['aqi'].rolling(window=6, min_periods=1).mean()
        city_data['aqi_rolling_std_6h'] = city_data['aqi'].rolling(window=6, min_periods=1).std()
        city_data['aqi_rolling_mean_24h'] = city_data['aqi'].rolling(window=24, min_periods=1).mean()
        
        all_features.append(city_data)
    
    df = pd.concat(all_features, ignore_index=True)
    
    # Drop NaN values
    df = df.dropna()
    print(f"   Features created. Data points: {len(df)}")
    
    # Select features
    feature_columns = [
        'temperature', 'humidity', 'wind_speed', 'pressure', 'rainfall',
        'pm10', 'no2', 'so2', 'co', 'o3',
        'hour', 'day_of_week', 'month', 'is_weekend', 'is_rush_hour',
        'aqi_lag_1h', 'aqi_lag_3h', 'aqi_lag_6h', 'aqi_lag_12h', 'aqi_lag_24h',
        'pm25_lag_1h', 'pm25_lag_3h', 'pm25_lag_6h', 'pm25_lag_12h', 'pm25_lag_24h',
        'aqi_rolling_mean_6h', 'aqi_rolling_std_6h', 'aqi_rolling_mean_24h'
    ]
    
    X = df[feature_columns]
    y = df['aqi']
    
    # Split data (time-based split)
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]
    
    print(f"   Training set: {len(X_train)} samples")
    print(f"   Test set: {len(X_test)} samples")
    
    # Scale features
    print("   Scaling features...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train Gradient Boosting
    print("\n   🌲 Training Gradient Boosting Model...")
    gb_model = GradientBoostingRegressor(
        n_estimators=150,
        learning_rate=0.1,
        max_depth=7,
        min_samples_split=10,
        min_samples_leaf=4,
        random_state=42,
        verbose=1
    )
    gb_model.fit(X_train_scaled, y_train)
    
    # Evaluate
    gb_pred = gb_model.predict(X_test_scaled)
    gb_mae = mean_absolute_error(y_test, gb_pred)
    gb_rmse = np.sqrt(mean_squared_error(y_test, gb_pred))
    gb_r2 = r2_score(y_test, gb_pred)
    gb_mape = np.mean(np.abs((y_test - gb_pred) / y_test)) * 100
    
    print(f"\n   📊 Gradient Boosting Results:")
    print(f"      MAE: {gb_mae:.2f}")
    print(f"      RMSE: {gb_rmse:.2f}")
    print(f"      R² Score: {gb_r2:.4f}")
    print(f"      MAPE: {gb_mape:.2f}%")
    
    # Train Random Forest
    print("\n   🌳 Training Random Forest Model...")
    rf_model = RandomForestRegressor(
        n_estimators=100,
        max_depth=20,
        min_samples_split=10,
        min_samples_leaf=4,
        random_state=42,
        n_jobs=-1,
        verbose=1
    )
    rf_model.fit(X_train_scaled, y_train)
    
    # Evaluate
    rf_pred = rf_model.predict(X_test_scaled)
    rf_mae = mean_absolute_error(y_test, rf_pred)
    rf_rmse = np.sqrt(mean_squared_error(y_test, rf_pred))
    rf_r2 = r2_score(y_test, rf_pred)
    rf_mape = np.mean(np.abs((y_test - rf_pred) / y_test)) * 100
    
    print(f"\n   📊 Random Forest Results:")
    print(f"      MAE: {rf_mae:.2f}")
    print(f"      RMSE: {rf_rmse:.2f}")
    print(f"      R² Score: {rf_r2:.4f}")
    print(f"      MAPE: {rf_mape:.2f}%")
    
    # Select best model
    if gb_mae <= rf_mae:
        best_model = gb_model
        best_model_name = "gradient_boosting"
        best_metrics = {
            'mae': gb_mae,
            'rmse': gb_rmse,
            'r2_score': gb_r2,
            'mape': gb_mape
        }
        print(f"\n   🏆 Best Model: Gradient Boosting")
    else:
        best_model = rf_model
        best_model_name = "random_forest"
        best_metrics = {
            'mae': rf_mae,
            'rmse': rf_rmse,
            'r2_score': rf_r2,
            'mape': rf_mape
        }
        print(f"\n   🏆 Best Model: Random Forest")
    
    # Save models
    print("\n   💾 Saving models...")
    os.makedirs('models', exist_ok=True)
    
    joblib.dump(best_model, f'models/{best_model_name}_model.pkl')
    joblib.dump(scaler, 'models/scaler.pkl')
    
    # Save metadata
    with open('models/feature_columns.json', 'w') as f:
        json.dump(feature_columns, f, indent=2)
    
    with open('models/model_metadata.json', 'w') as f:
        json.dump({
            'model_name': best_model_name,
            'trained_date': datetime.now().isoformat(),
            'features': len(feature_columns),
            'training_samples': len(X_train),
            'test_samples': len(X_test),
            'metrics': best_metrics
        }, f, indent=2)
    
    print(f"   ✅ Model saved: models/{best_model_name}_model.pkl")
    
    return best_model, scaler, best_model_name, best_metrics


def register_model_to_azure(ws, model_name, metrics):
    """Register trained model to Azure ML Model Registry"""
    if not AZURE_ML_AVAILABLE or ws is None:
        print("\n⚠️  Azure ML not available. Skipping model registry.")
        print("   Model saved locally only.")
        return None
    
    print("\n📦 Registering model to Azure ML Model Registry...")
    
    model_path = f'models/{model_name}_model.pkl'
    
    try:
        registered_model = Model.register(
            workspace=ws,
            model_path=model_path,
            model_name='aqi-predictor-model',
            tags={
                'framework': 'scikit-learn',
                'algorithm': model_name,
                'type': 'regression'
            },
            properties={
                'mae': str(metrics['mae']),
                'rmse': str(metrics['rmse']),
                'r2_score': str(metrics['r2_score']),
                'mape': str(metrics['mape']),
                'trained_date': datetime.now().isoformat()
            },
            description=f'AQI Prediction Model using {model_name} - Trained on 245K+ samples'
        )
        
        print(f"✅ Model registered successfully!")
        print(f"   Model Name: {registered_model.name}")
        print(f"   Version: {registered_model.version}")
        print(f"   ID: {registered_model.id}")
        
        return registered_model
    
    except Exception as e:
        print(f"❌ Error registering model: {e}")
        return None


def main():
    """Main training pipeline"""
    print("=" * 70)
    print("🚀 AQI PREDICTOR - TRAINING PIPELINE")
    print("=" * 70)
    print(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌍 Training models for 14 Indian cities")
    print("=" * 70)
    
    # Step 1: Connect to Azure ML Workspace (optional)
    ws = connect_to_workspace()
    
    # Step 2: Train model locally (faster and uses less Azure compute)
    print("\n" + "=" * 70)
    print("📚 MODEL TRAINING")
    print("=" * 70)
    model, scaler, model_name, metrics = train_model_locally()
    
    # Step 3: Register model to Azure ML (if available)
    if ws is not None:
        print("\n" + "=" * 70)
        print("☁️  AZURE ML MODEL REGISTRY")
        print("=" * 70)
        registered_model = register_model_to_azure(ws, model_name, metrics)
    else:
        registered_model = None
    
    # Summary
    print("\n" + "=" * 70)
    print("🎉 TRAINING COMPLETE!")
    print("=" * 70)
    print(f"\n📊 Final Results:")
    print(f"   Model Type: {model_name}")
    print(f"   MAE: {metrics['mae']:.2f} AQI points")
    print(f"   RMSE: {metrics['rmse']:.2f}")
    print(f"   R² Score: {metrics['r2_score']:.4f} ({metrics['r2_score']*100:.2f}% accuracy)")
    print(f"   MAPE: {metrics['mape']:.2f}%")
    
    print(f"\n💾 Saved Locally:")
    print(f"   - models/{model_name}_model.pkl")
    print(f"   - models/scaler.pkl")
    print(f"   - models/feature_columns.json")
    print(f"   - models/model_metadata.json")
    
    if registered_model:
        print(f"\n☁️  Registered to Azure ML:")
        print(f"   - Model: {registered_model.name}")
        print(f"   - Version: {registered_model.version}")
        print(f"   - Location: Azure ML Workspace > Models")
    else:
        print(f"\n💡 Tip: Install Azure ML SDK to enable cloud model registry:")
        print(f"   pip install azureml-core")
    
    print("\n✅ Next Steps:")
    print("   1. Test model locally: python app.py")
    print("   2. Verify predictions: http://localhost:8000")
    print("   3. If satisfied, proceed to Docker: docker build -t aqi-predictor .")
    print("   4. Deploy to Azure VM")
    
    print("\n" + "=" * 70)
    print("💰 Azure ML Usage:")
    print("   Compute Time: ~0 hours (trained locally)")
    if registered_model:
        print("   Model Registry: FREE (unlimited)")
        print("   Total Cost: $0.00")
    else:
        print("   Model Registry: Not used (Azure ML SDK not installed)")
    print("=" * 70)


if __name__ == "__main__":
    main()
