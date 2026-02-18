"""
AQI Prediction Model using Time Series Forecasting
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import json

class AQIPredictor:
    def __init__(self):
        """Initialize the AQI predictor with a simple time series approach"""
        self.prediction_hours = 48
        self.lookback_hours = 168  # 7 days of historical data
        
        # Indian cities with base AQI levels (more polluted cities have higher base)
        self.cities = {
            'Delhi': {'base_aqi': 180, 'pollution_level': 'very_high'},
            'Ghaziabad': {'base_aqi': 170, 'pollution_level': 'very_high'},
            'Noida': {'base_aqi': 165, 'pollution_level': 'very_high'},
            'Faridabad': {'base_aqi': 160, 'pollution_level': 'very_high'},
            'Kanpur': {'base_aqi': 155, 'pollution_level': 'high'},
            'Lucknow': {'base_aqi': 150, 'pollution_level': 'high'},
            'Patna': {'base_aqi': 145, 'pollution_level': 'high'},
            'Mumbai': {'base_aqi': 110, 'pollution_level': 'moderate'},
            'Kolkata': {'base_aqi': 130, 'pollution_level': 'high'},
            'Chennai': {'base_aqi': 95, 'pollution_level': 'moderate'},
            'Bangalore': {'base_aqi': 85, 'pollution_level': 'moderate'},
            'Hyderabad': {'base_aqi': 100, 'pollution_level': 'moderate'},
            'Ahmedabad': {'base_aqi': 120, 'pollution_level': 'high'},
            'Pune': {'base_aqi': 105, 'pollution_level': 'moderate'},
        }
        
    def generate_sample_historical_data(self, hours=168, city='Delhi'):
        """Generate realistic sample AQI data for demonstration"""
        if city not in self.cities:
            city = 'Delhi'
            
        city_info = self.cities[city]
        base_aqi = city_info['base_aqi']
        
        np.random.seed(hash(city) % 2**32)  # Different seed per city
        
        # Create timestamps
        end_time = datetime.now()
        timestamps = [end_time - timedelta(hours=i) for i in range(hours, 0, -1)]
        
        # Generate realistic AQI patterns with daily cycles
        aqi_values = []
        
        for i, ts in enumerate(timestamps):
            # Daily cycle (higher during day, lower at night)
            hour_factor = 20 * np.sin(2 * np.pi * (ts.hour - 6) / 24)
            
            # Weekly pattern
            weekly_factor = 15 * np.sin(2 * np.pi * i / (24 * 7))
            
            # Morning and evening rush hours
            if ts.hour in [7, 8, 9, 18, 19, 20]:
                rush_hour_factor = 25
            else:
                rush_hour_factor = 0
            
            # Weekend reduction
            if ts.weekday() in [5, 6]:  # Saturday, Sunday
                weekend_factor = -20
            else:
                weekend_factor = 0
            
            # Random variation
            random_factor = np.random.normal(0, 12)
            
            # Seasonal trend (winter is worse in India)
            month = ts.month
            if month in [11, 12, 1, 2]:  # Winter months
                seasonal_factor = 30
            elif month in [6, 7, 8]:  # Monsoon
                seasonal_factor = -15
            else:
                seasonal_factor = 0
            
            aqi = max(10, base_aqi + hour_factor + weekly_factor + rush_hour_factor + 
                     weekend_factor + random_factor + seasonal_factor)
            aqi_values.append(min(aqi, 500))  # Cap at 500
        
        return pd.DataFrame({
            'timestamp': timestamps,
            'aqi': aqi_values,
            'city': city
        })
    
    def predict_next_48_hours(self, historical_data=None, city='Delhi'):
        """
        Predict AQI for the next 48 hours using time series forecasting
        
        Args:
            historical_data: DataFrame with 'timestamp' and 'aqi' columns
            city: City name for prediction
            
        Returns:
            DataFrame with predictions for next 48 hours
        """
        if historical_data is None:
            historical_data = self.generate_sample_historical_data(city=city)
        
        # Extract features for prediction
        aqi_values = historical_data['aqi'].values
        
        # Simple but effective forecasting using exponential smoothing and patterns
        predictions = []
        last_timestamp = historical_data['timestamp'].iloc[-1]
        
        # Calculate daily pattern from historical data
        hourly_averages = {}
        for idx, row in historical_data.iterrows():
            hour = row['timestamp'].hour
            if hour not in hourly_averages:
                hourly_averages[hour] = []
            hourly_averages[hour].append(row['aqi'])
        
        for hour in hourly_averages:
            hourly_averages[hour] = np.mean(hourly_averages[hour])
        
        # Calculate recent trend
        recent_values = aqi_values[-24:]  # Last 24 hours
        trend = (recent_values[-1] - recent_values[0]) / 24
        
        # Generate predictions
        for i in range(1, self.prediction_hours + 1):
            future_time = last_timestamp + timedelta(hours=i)
            hour = future_time.hour
            
            # Base prediction from hourly pattern
            base_pred = hourly_averages.get(hour, np.mean(aqi_values[-48:]))
            
            # Add trend
            trend_component = trend * i * 0.5  # Dampen trend over time
            
            # Add some realistic variation
            noise = np.random.normal(0, 3)
            
            # Combine components
            prediction = max(0, base_pred + trend_component + noise)
            
            # Calculate confidence interval
            std_dev = np.std(aqi_values[-48:])
            confidence_lower = max(0, prediction - 1.96 * std_dev * (1 + i/48))
            confidence_upper = prediction + 1.96 * std_dev * (1 + i/48)
            
            predictions.append({
                'timestamp': future_time,
                'predicted_aqi': round(prediction, 2),
                'confidence_lower': round(confidence_lower, 2),
                'confidence_upper': round(confidence_upper, 2),
                'hours_ahead': i,
                'city': city
            })
        
        return pd.DataFrame(predictions)
    
    def categorize_aqi(self, aqi_value):
        """Categorize AQI value into standard categories"""
        if aqi_value <= 50:
            return {
                'category': 'Good',
                'color': '#00e400',
                'description': 'Air quality is satisfactory'
            }
        elif aqi_value <= 100:
            return {
                'category': 'Moderate',
                'color': '#ffff00',
                'description': 'Air quality is acceptable'
            }
        elif aqi_value <= 150:
            return {
                'category': 'Unhealthy for Sensitive Groups',
                'color': '#ff7e00',
                'description': 'Members of sensitive groups may experience health effects'
            }
        elif aqi_value <= 200:
            return {
                'category': 'Unhealthy',
                'color': '#ff0000',
                'description': 'Everyone may begin to experience health effects'
            }
        elif aqi_value <= 300:
            return {
                'category': 'Very Unhealthy',
                'color': '#8f3f97',
                'description': 'Health alert: everyone may experience serious health effects'
            }
        else:
            return {
                'category': 'Hazardous',
                'color': '#7e0023',
                'description': 'Health warnings of emergency conditions'
            }
    
    def get_health_suggestions(self, aqi_value):
        """Get health suggestions based on AQI level"""
        if aqi_value <= 50:
            return {
                'level': 'Good',
                'suggestions': [
                    '✅ Air quality is ideal for outdoor activities',
                    '✅ Perfect time for exercise and sports',
                    '✅ No health precautions needed',
                    '✅ Enjoy outdoor activities freely'
                ],
                'icon': '😊'
            }
        elif aqi_value <= 100:
            return {
                'level': 'Moderate',
                'suggestions': [
                    '👍 Air quality is acceptable for most people',
                    '⚠️ Unusually sensitive people should limit prolonged outdoor exertion',
                    '✅ Generally safe for outdoor activities',
                    '💡 Consider reducing intense outdoor exercise if you feel symptoms'
                ],
                'icon': '🙂'
            }
        elif aqi_value <= 150:
            return {
                'level': 'Unhealthy for Sensitive Groups',
                'suggestions': [
                    '⚠️ Children, elderly, and people with respiratory issues should limit outdoor exposure',
                    '😷 Sensitive groups should wear N95 masks outdoors',
                    '🏠 Keep windows and doors closed',
                    '💨 Use air purifiers indoors',
                    '🏃 Limit intense outdoor physical activities',
                    '💊 Keep rescue inhalers handy if you have asthma'
                ],
                'icon': '😐'
            }
        elif aqi_value <= 200:
            return {
                'level': 'Unhealthy',
                'suggestions': [
                    '🚨 Everyone should reduce prolonged or heavy outdoor exertion',
                    '😷 Wear N95/N99 masks when going outside',
                    '🏠 Stay indoors as much as possible',
                    '🪟 Keep all windows and doors closed',
                    '💨 Use air purifiers with HEPA filters',
                    '👶 Keep children indoors, especially during peak hours',
                    '💊 People with asthma/COPD should keep medications ready',
                    '🚗 Avoid areas with heavy traffic'
                ],
                'icon': '😷'
            }
        elif aqi_value <= 300:
            return {
                'level': 'Very Unhealthy',
                'suggestions': [
                    '🚨 HEALTH ALERT: Everyone should avoid outdoor activities',
                    '😷 Always wear N99 or P100 masks if you must go outside',
                    '🏠 Stay indoors with windows sealed',
                    '💨 Run air purifiers continuously on high',
                    '🚫 Cancel all outdoor events and activities',
                    '👥 Check on elderly neighbors and those with health conditions',
                    '💊 Have emergency medications readily available',
                    '🏥 Seek medical attention if experiencing breathing difficulties',
                    '🚗 Avoid all unnecessary travel',
                    '💼 Work from home if possible'
                ],
                'icon': '😨'
            }
        else:
            return {
                'level': 'Hazardous',
                'suggestions': [
                    '🚨 EMERGENCY CONDITIONS - Stay indoors!',
                    '😷 Do NOT go outside unless absolutely necessary',
                    '🏠 Seal all windows, doors, and ventilation',
                    '💨 Keep air purifiers running at maximum',
                    '🚫 All outdoor activities must be cancelled',
                    '🏥 Seek immediate medical help if experiencing symptoms',
                    '👶 Protect vulnerable groups: children, elderly, pregnant women',
                    '💊 Have all emergency medications immediately accessible',
                    '📞 Emergency contacts should be on speed dial',
                    '🚗 Avoid all travel - this is a public health emergency',
                    '💼 Mandatory work from home',
                    '🏛️ Contact local authorities about the air quality crisis'
                ],
                'icon': '🆘'
            }
    
    def get_available_cities(self):
        """Get list of available cities"""
        return list(self.cities.keys())
    
    def get_full_prediction(self, city='Delhi'):
        """Get complete prediction with historical data and forecasts"""
        historical_data = self.generate_sample_historical_data(city=city)
        predictions = self.predict_next_48_hours(historical_data, city=city)
        
        # Add categories to predictions
        predictions['category_info'] = predictions['predicted_aqi'].apply(
            lambda x: self.categorize_aqi(x)
        )
        
        # Get current AQI
        current_aqi = historical_data['aqi'].iloc[-1]
        current_category = self.categorize_aqi(current_aqi)
        health_suggestions = self.get_health_suggestions(current_aqi)
        
        return {
            'city': city,
            'current_aqi': round(current_aqi, 2),
            'current_category': current_category,
            'health_suggestions': health_suggestions,
            'historical_data': historical_data.tail(72).to_dict('records'),  # Last 3 days
            'predictions': predictions.to_dict('records'),
            'generated_at': datetime.now().isoformat()
        }


if __name__ == "__main__":
    # Test the predictor
    predictor = AQIPredictor()
    
    print("Available cities:", predictor.get_available_cities())
    print("\n" + "="*50)
    
    result = predictor.get_full_prediction(city='Delhi')
    
    print(f"\nCity: {result['city']}")
    print("Current AQI:", result['current_aqi'])
    print("Category:", result['current_category']['category'])
    print("\nHealth Suggestions:")
    for suggestion in result['health_suggestions']['suggestions']:
        print(f"  {suggestion}")
    print("\nNext 48 hours predictions:")
    for pred in result['predictions'][:12]:  # Show first 12 hours
        print(f"  {pred['timestamp']}: {pred['predicted_aqi']} AQI")
