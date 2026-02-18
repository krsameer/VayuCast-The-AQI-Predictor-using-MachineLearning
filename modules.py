"""
Additional modules for AQI Predictor
Provides pollutant analysis, city comparison, activity planning, air purifier advice, and trends analysis
"""
import numpy as np
from datetime import datetime, timedelta


class PollutantAnalyzer:
    """Analyze individual pollutants and their health impacts"""
    
    def __init__(self):
        self.pollutants = {
            'PM2.5': {'unit': 'μg/m³', 'safe_limit': 60},
            'PM10': {'unit': 'μg/m³', 'safe_limit': 100},
            'NO2': {'unit': 'ppb', 'safe_limit': 53},
            'SO2': {'unit': 'ppb', 'safe_limit': 35},
            'CO': {'unit': 'ppm', 'safe_limit': 9},
            'O3': {'unit': 'ppb', 'safe_limit': 70}
        }
    
    def get_pollutant_breakdown(self, city: str, aqi: float):
        """Generate pollutant breakdown based on AQI"""
        breakdown = {}
        
        for pollutant, info in self.pollutants.items():
            # Estimate pollutant levels based on AQI
            if pollutant == 'PM2.5':
                value = aqi * 0.5  # Simplified conversion
            elif pollutant == 'PM10':
                value = aqi * 0.8
            elif pollutant == 'NO2':
                value = aqi * 0.3
            elif pollutant == 'SO2':
                value = aqi * 0.2
            elif pollutant == 'CO':
                value = aqi * 0.05
            else:  # O3
                value = aqi * 0.4
            
            safe_limit = info['safe_limit']
            percentage = (value / safe_limit) * 100
            
            breakdown[pollutant] = {
                'value': round(value, 2),
                'unit': info['unit'],
                'safe_limit': safe_limit,
                'percentage_of_limit': round(percentage, 1),
                'status': 'Safe' if percentage <= 100 else 'Unsafe',
                'health_impact': self._get_health_impact(pollutant, percentage)
            }
        
        return breakdown
    
    def _get_health_impact(self, pollutant: str, percentage: float):
        """Get health impact description for a pollutant"""
        impacts = {
            'PM2.5': {
                'low': 'Minimal respiratory impact',
                'medium': 'May cause breathing discomfort for sensitive groups',
                'high': 'Significant respiratory issues, reduced lung function'
            },
            'PM10': {
                'low': 'No significant effects',
                'medium': 'Throat and eye irritation possible',
                'high': 'Aggravated asthma and respiratory diseases'
            },
            'NO2': {
                'low': 'No observable effects',
                'medium': 'Airway inflammation in sensitive individuals',
                'high': 'Increased respiratory infections'
            },
            'SO2': {
                'low': 'Generally safe',
                'medium': 'Possible breathing difficulties for asthmatics',
                'high': 'Severe respiratory symptoms'
            },
            'CO': {
                'low': 'No effects',
                'medium': 'Reduced oxygen delivery to organs',
                'high': 'Headaches, dizziness, impaired vision'
            },
            'O3': {
                'low': 'Minimal impact',
                'medium': 'Chest pain and coughing',
                'high': 'Reduced lung function, asthma attacks'
            }
        }
        
        level = 'low' if percentage <= 50 else 'medium' if percentage <= 100 else 'high'
        return impacts.get(pollutant, {}).get(level, 'Unknown impact')


class CityComparison:
    """Compare air quality across multiple cities"""
    
    @staticmethod
    def compare_cities(cities_data: list):
        """
        Compare AQI across multiple cities
        cities_data: list of dicts with 'city', 'current_aqi', 'category'
        """
        if not cities_data or len(cities_data) < 2:
            return {'error': 'Need at least 2 cities to compare'}
        
        # Sort by AQI
        sorted_cities = sorted(cities_data, key=lambda x: x['current_aqi'])
        
        best_city = sorted_cities[0]
        worst_city = sorted_cities[-1]
        avg_aqi = round(sum(c['current_aqi'] for c in cities_data) / len(cities_data))
        
        return {
            'ranking': sorted_cities,
            'best_city': best_city,
            'worst_city': worst_city,
            'average_aqi': avg_aqi,
            'total_cities': len(cities_data)
        }


class ActivityPlanner:
    """Recommend safe times for outdoor activities based on AQI predictions"""
    
    ACTIVITY_THRESHOLDS = {
        'running': 50,
        'cycling': 75,
        'walking': 100,
        'outdoor_sports': 50,
        'children_play': 75
    }
    
    @staticmethod
    def get_activity_recommendations(city: str, predictions: list, activity_type: str = 'walking'):
        """
        Get safe time slots for outdoor activities
        predictions: list of dicts with 'timestamp', 'aqi'
        """
        threshold = ActivityPlanner.ACTIVITY_THRESHOLDS.get(activity_type, 100)
        
        safe_slots = []
        moderate_slots = []
        
        for pred in predictions:
            aqi = pred['aqi']
            if aqi <= threshold:
                safe_slots.append(pred)
            elif aqi <= threshold + 50:
                moderate_slots.append(pred)
        
        recommendation = ""
        if len(safe_slots) >= 10:
            recommendation = f"Great news! {len(safe_slots)} hours with safe air quality for {activity_type}."
        elif len(safe_slots) > 0:
            recommendation = f"Limited safe hours ({len(safe_slots)}) for {activity_type}. Plan carefully."
        else:
            recommendation = f"No safe hours found for {activity_type}. Consider indoor alternatives."
        
        return {
            'city': city,
            'activity_type': activity_type,
            'threshold': threshold,
            'safe_slots': safe_slots[:10],  # Top 10
            'moderate_slots': moderate_slots[:5],  # Top 5
            'total_safe_hours': len(safe_slots),
            'recommendation': recommendation
        }


class AirPurifierAdvisor:
    """Provide air purifier recommendations based on AQI"""
    
    @staticmethod
    def get_recommendations(outdoor_aqi: float):
        """Get air purifier settings and advice based on outdoor AQI"""
        
        # Estimate indoor AQI (typically 60-70% of outdoor)
        indoor_aqi = round(outdoor_aqi * 0.65)
        
        if outdoor_aqi <= 50:
            speed = "Low"
            mode = "Auto"
            runtime = 4
            ventilation = "Safe to open windows for natural ventilation"
            filter_type = "Standard HEPA filter is sufficient"
            additional = None
        elif outdoor_aqi <= 100:
            speed = "Medium"
            mode = "Auto"
            runtime = 8
            ventilation = "Open windows during early morning hours only"
            filter_type = "HEPA filter recommended"
            additional = ["Consider using exhaust fans", "Monitor indoor humidity"]
        elif outdoor_aqi <= 150:
            speed = "Medium-High"
            mode = "Continuous"
            runtime = 12
            ventilation = "Keep windows closed, use air purifier"
            filter_type = "HEPA + Activated Carbon filter"
            additional = [
                "Seal gaps around windows and doors",
                "Use door draft stoppers",
                "Avoid outdoor exercise"
            ]
        elif outdoor_aqi <= 200:
            speed = "High"
            mode = "Continuous"
            runtime = 16
            ventilation = "Keep all windows and doors sealed"
            filter_type = "Medical-grade HEPA + Activated Carbon"
            additional = [
                "Create a clean room with purifier",
                "Minimize outdoor air entry",
                "Use N95 masks if going outside",
                "Keep pets indoors"
            ]
        else:
            speed = "Maximum"
            mode = "Continuous 24/7"
            runtime = 24
            ventilation = "Emergency: Seal all openings, stay indoors"
            filter_type = "Medical-grade HEPA + Multiple carbon layers"
            additional = [
                "Use multiple purifiers if possible",
                "Create positive pressure in clean room",
                "Wet mopping to capture particles",
                "Work from home if possible",
                "Keep emergency supplies ready"
            ]
        
        return {
            'outdoor_aqi': round(outdoor_aqi),
            'estimated_indoor_aqi': indoor_aqi,
            'recommended_settings': {
                'speed': speed,
                'mode': mode
            },
            'runtime_hours': runtime,
            'ventilation_advice': ventilation,
            'filter_type': filter_type,
            'additional_measures': additional
        }


class TrendsAnalyzer:
    """Analyze AQI trends and patterns"""
    
    def __init__(self):
        pass
    
    def analyze_trends(self, historical_data: list, hours: int = 24):
        """
        Analyze AQI trends from historical data
        historical_data: list of dicts with 'timestamp', 'aqi'
        """
        if not historical_data or len(historical_data) < 2:
            return {'error': 'Insufficient data for trend analysis'}
        
        # Get recent data based on hours
        recent_data = historical_data[-hours:] if len(historical_data) > hours else historical_data
        
        aqi_values = [d['aqi'] for d in recent_data]
        
        # Calculate statistics
        avg_aqi = round(np.mean(aqi_values))
        min_aqi = round(min(aqi_values))
        max_aqi = round(max(aqi_values))
        std_dev = round(np.std(aqi_values), 2)
        
        # Calculate trend (improving/worsening)
        first_half = aqi_values[:len(aqi_values)//2]
        second_half = aqi_values[len(aqi_values)//2:]
        
        avg_first = np.mean(first_half)
        avg_second = np.mean(second_half)
        
        trend_direction = 'improving' if avg_second < avg_first else 'worsening'
        trend_percentage = abs(round(((avg_second - avg_first) / avg_first) * 100, 1))
        
        # Determine volatility
        if std_dev < 10:
            volatility = 'Stable'
        elif std_dev < 20:
            volatility = 'Moderate'
        else:
            volatility = 'Highly Variable'
        
        # Find best and worst hours
        indexed_data = [(i, d['aqi'], d.get('timestamp', '')) for i, d in enumerate(recent_data)]
        sorted_by_aqi = sorted(indexed_data, key=lambda x: x[1])
        
        best_hours = [{'hour': self._extract_hour(item[2]), 'aqi': round(item[1])} 
                     for item in sorted_by_aqi[:3]]
        worst_hours = [{'hour': self._extract_hour(item[2]), 'aqi': round(item[1])} 
                      for item in sorted_by_aqi[-3:]]
        
        return {
            'average_aqi': avg_aqi,
            'min_aqi': min_aqi,
            'max_aqi': max_aqi,
            'standard_deviation': std_dev,
            'volatility': volatility,
            'trend': trend_direction,
            'trend_percentage': trend_percentage,
            'best_hours': best_hours,
            'worst_hours': worst_hours,
            'hours_analyzed': len(recent_data)
        }
    
    def _extract_hour(self, timestamp_str: str):
        """Extract hour from timestamp string"""
        try:
            if isinstance(timestamp_str, str):
                dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                return dt.hour
            return 0
        except:
            return 0
