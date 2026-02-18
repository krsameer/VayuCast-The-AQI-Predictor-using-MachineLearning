"""
Machine Learning Model Training for AQI Prediction
Trains multiple models and selects the best performer
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.model_selection import train_test_split, TimeSeriesSplit
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import json
import os


class AQIModelTrainer:
    """Train and evaluate AQI prediction models"""
    
    def __init__(self, data_path='data/aqi_training_data.csv'):
        self.data_path = data_path
        self.models = {}
        self.scalers = {}
        self.feature_columns = []
        self.results = {}
        
    def load_data(self):
        """Load and prepare dataset"""
        print("📂 Loading dataset...")
        df = pd.read_csv(self.data_path)
        df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
        
        print(f"   ✓ Loaded {len(df):,} records")
        print(f"   ✓ Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        print(f"   ✓ Cities: {df['city'].nunique()}")
        
        return df
    
    def create_lag_features(self, df, city):
        """Create time-lagged features for time series prediction"""
        city_data = df[df['city'] == city].copy()
        city_data = city_data.sort_values('timestamp')
        
        # Create lag features (previous 1, 3, 6, 12, 24 hours)
        for lag in [1, 3, 6, 12, 24]:
            city_data[f'aqi_lag_{lag}h'] = city_data['aqi'].shift(lag)
            city_data[f'pm25_lag_{lag}h'] = city_data['pm25'].shift(lag)
        
        # Rolling statistics
        city_data['aqi_rolling_mean_6h'] = city_data['aqi'].shift(1).rolling(window=6).mean()
        city_data['aqi_rolling_std_6h'] = city_data['aqi'].shift(1).rolling(window=6).std()
        city_data['aqi_rolling_mean_24h'] = city_data['aqi'].shift(1).rolling(window=24).mean()
        
        # Drop rows with NaN values from lag features
        city_data = city_data.dropna()
        
        return city_data
    
    def prepare_features(self, df):
        """Prepare feature matrix and target variable"""
        print("\n🔧 Engineering features...")
        
        all_city_data = []
        for city in df['city'].unique():
            city_data = self.create_lag_features(df, city)
            all_city_data.append(city_data)
        
        df_prepared = pd.concat(all_city_data, ignore_index=True)
        
        # Feature columns
        self.feature_columns = [
            # Lag features
            'aqi_lag_1h', 'aqi_lag_3h', 'aqi_lag_6h', 'aqi_lag_12h', 'aqi_lag_24h',
            'pm25_lag_1h', 'pm25_lag_3h', 'pm25_lag_6h', 'pm25_lag_12h', 'pm25_lag_24h',
            # Rolling statistics
            'aqi_rolling_mean_6h', 'aqi_rolling_std_6h', 'aqi_rolling_mean_24h',
            # Weather features
            'temperature', 'humidity', 'wind_speed', 'pressure', 'rainfall',
            # Pollutants
            'pm10', 'no2', 'so2', 'co', 'o3',
            # Time features
            'hour', 'day_of_week', 'month', 'is_weekend', 'is_rush_hour'
        ]
        
        X = df_prepared[self.feature_columns]
        y = df_prepared['aqi']
        cities = df_prepared['city']
        timestamps = df_prepared['timestamp']
        
        print(f"   ✓ Features: {len(self.feature_columns)}")
        print(f"   ✓ Training samples: {len(X):,}")
        print(f"   ✓ Feature names: {', '.join(self.feature_columns[:5])}...")
        
        return X, y, cities, timestamps
    
    def train_test_split_by_time(self, X, y, cities, timestamps, test_size=0.2):
        """Split data by time (last 20% as test set)"""
        split_date = timestamps.quantile(1 - test_size)
        
        train_mask = timestamps < split_date
        test_mask = timestamps >= split_date
        
        X_train = X[train_mask]
        X_test = X[test_mask]
        y_train = y[train_mask]
        y_test = y[test_mask]
        cities_test = cities[test_mask]
        
        print(f"\n📊 Train/Test Split (by time):")
        print(f"   Training: {len(X_train):,} samples (before {split_date.date()})")
        print(f"   Testing:  {len(X_test):,} samples (after {split_date.date()})")
        
        return X_train, X_test, y_train, y_test, cities_test
    
    def train_random_forest(self, X_train, y_train):
        """Train Random Forest model"""
        print("\n🌲 Training Random Forest...")
        
        model = RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=10,
            min_samples_leaf=4,
            random_state=42,
            n_jobs=-1,
            verbose=0
        )
        
        model.fit(X_train, y_train)
        
        print("   ✓ Random Forest trained")
        return model
    
    def train_gradient_boosting(self, X_train, y_train):
        """Train Gradient Boosting model"""
        print("\n🚀 Training Gradient Boosting...")
        
        model = GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.1,
            max_depth=7,
            min_samples_split=10,
            min_samples_leaf=4,
            random_state=42,
            verbose=0
        )
        
        model.fit(X_train, y_train)
        
        print("   ✓ Gradient Boosting trained")
        return model
    
    def evaluate_model(self, model, X_test, y_test, cities_test, model_name):
        """Evaluate model performance"""
        y_pred = model.predict(X_test)
        
        # Overall metrics
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # MAPE (Mean Absolute Percentage Error)
        mape = np.mean(np.abs((y_test - y_pred) / y_test)) * 100
        
        print(f"\n📈 {model_name} Performance:")
        print(f"   RMSE:  {rmse:.2f}")
        print(f"   MAE:   {mae:.2f}")
        print(f"   R²:    {r2:.4f}")
        print(f"   MAPE:  {mape:.2f}%")
        
        # Per-city performance
        test_df = pd.DataFrame({
            'city': cities_test.values,
            'actual': y_test.values,
            'predicted': y_pred
        })
        
        print(f"\n   City-wise MAE:")
        city_metrics = {}
        for city in sorted(test_df['city'].unique()):
            city_data = test_df[test_df['city'] == city]
            city_mae = mean_absolute_error(city_data['actual'], city_data['predicted'])
            city_r2 = r2_score(city_data['actual'], city_data['predicted'])
            print(f"      {city:15s}: MAE={city_mae:.2f}, R²={city_r2:.4f}")
            city_metrics[city] = {'mae': city_mae, 'r2': city_r2}
        
        return {
            'rmse': rmse,
            'mae': mae,
            'r2': r2,
            'mape': mape,
            'city_metrics': city_metrics
        }
    
    def get_feature_importance(self, model, model_name):
        """Get and display feature importance"""
        if hasattr(model, 'feature_importances_'):
            importances = model.feature_importances_
            feature_importance = pd.DataFrame({
                'feature': self.feature_columns,
                'importance': importances
            }).sort_values('importance', ascending=False)
            
            print(f"\n🔝 Top 10 Features for {model_name}:")
            for idx, row in feature_importance.head(10).iterrows():
                print(f"   {row['feature']:25s}: {row['importance']:.4f}")
            
            return feature_importance
        return None
    
    def train_all_models(self):
        """Complete training pipeline"""
        print("=" * 70)
        print("🎯 AQI PREDICTION MODEL TRAINING")
        print("=" * 70)
        
        # Load data
        df = self.load_data()
        
        # Prepare features
        X, y, cities, timestamps = self.prepare_features(df)
        
        # Train/test split
        X_train, X_test, y_train, y_test, cities_test = self.train_test_split_by_time(
            X, y, cities, timestamps
        )
        
        # Scale features
        print("\n⚖️  Scaling features...")
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        self.scalers['standard'] = scaler
        print("   ✓ Features scaled")
        
        # Train models
        models = {
            'random_forest': self.train_random_forest(X_train_scaled, y_train),
            'gradient_boosting': self.train_gradient_boosting(X_train_scaled, y_train)
        }
        
        # Evaluate all models
        print("\n" + "=" * 70)
        print("📊 MODEL EVALUATION")
        print("=" * 70)
        
        best_model_name = None
        best_score = float('inf')
        
        for name, model in models.items():
            metrics = self.evaluate_model(model, X_test_scaled, y_test, cities_test, name)
            self.results[name] = metrics
            
            # Get feature importance
            importance = self.get_feature_importance(model, name)
            if importance is not None:
                self.results[name]['feature_importance'] = importance.to_dict('records')
            
            # Track best model (by MAE)
            if metrics['mae'] < best_score:
                best_score = metrics['mae']
                best_model_name = name
        
        print("\n" + "=" * 70)
        print(f"🏆 BEST MODEL: {best_model_name.upper()}")
        print(f"   MAE: {self.results[best_model_name]['mae']:.2f}")
        print(f"   R²:  {self.results[best_model_name]['r2']:.4f}")
        print("=" * 70)
        
        # Save best model
        self.save_model(models[best_model_name], best_model_name)
        self.save_results()
        
        return models[best_model_name], best_model_name
    
    def save_model(self, model, model_name):
        """Save trained model and scaler"""
        print(f"\n💾 Saving {model_name} model...")
        
        os.makedirs('models', exist_ok=True)
        
        # Save model
        model_path = f'models/{model_name}_model.pkl'
        joblib.dump(model, model_path)
        print(f"   ✓ Model saved: {model_path}")
        
        # Save scaler
        scaler_path = 'models/scaler.pkl'
        joblib.dump(self.scalers['standard'], scaler_path)
        print(f"   ✓ Scaler saved: {scaler_path}")
        
        # Save feature columns
        features_path = 'models/feature_columns.json'
        with open(features_path, 'w') as f:
            json.dump(self.feature_columns, f, indent=2)
        print(f"   ✓ Features saved: {features_path}")
        
        # Save metadata
        metadata = {
            'model_name': model_name,
            'trained_date': datetime.now().isoformat(),
            'feature_count': len(self.feature_columns),
            'features': self.feature_columns,
            'metrics': self.results[model_name]
        }
        
        metadata_path = 'models/model_metadata.json'
        with open(metadata_path, 'w') as f:
            # Convert numpy types for JSON serialization
            def convert_types(obj):
                if isinstance(obj, np.floating):
                    return float(obj)
                elif isinstance(obj, np.integer):
                    return int(obj)
                elif isinstance(obj, dict):
                    return {k: convert_types(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_types(i) for i in obj]
                return obj
            
            json.dump(convert_types(metadata), f, indent=2)
        print(f"   ✓ Metadata saved: {metadata_path}")
    
    def save_results(self):
        """Save training results"""
        results_path = 'models/training_results.json'
        
        def convert_types(obj):
            if isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, dict):
                return {k: convert_types(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_types(i) for i in obj]
            return obj
        
        with open(results_path, 'w') as f:
            json.dump(convert_types(self.results), f, indent=2)
        
        print(f"\n   ✓ Results saved: {results_path}")


def main():
    """Main training pipeline"""
    trainer = AQIModelTrainer()
    model, model_name = trainer.train_all_models()
    
    print("\n✅ TRAINING COMPLETE!")
    print(f"   Best model: {model_name}")
    print(f"   Files saved in: models/")
    print("\nNext steps:")
    print("   1. Update aqi_predictor.py to use the trained model")
    print("   2. Test predictions with the new model")
    print("   3. Deploy to production")


if __name__ == "__main__":
    main()
