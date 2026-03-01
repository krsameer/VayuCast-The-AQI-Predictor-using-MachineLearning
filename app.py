"""
FastAPI Backend for AQI Prediction Service
"""
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import json
from aqi_predictor import AQIPredictor
from modules import PollutantAnalyzer, CityComparison, ActivityPlanner, AirPurifierAdvisor, TrendsAnalyzer
from ai_advisor import AQIAdvisor

app = FastAPI(
    title="AQI Prediction API",
    description="48-hour Air Quality Index prediction using machine learning",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize predictor
predictor = AQIPredictor()
pollutant_analyzer = PollutantAnalyzer()
trends_analyzer = TrendsAnalyzer()
ai_advisor = AQIAdvisor()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main HTML page"""
    return FileResponse("static/index.html")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "AQI Prediction API"
    }


@app.get("/api/cities")
async def get_cities():
    """
    Get list of available Indian cities
    
    Returns:
        JSON with list of cities
    """
    try:
        cities = predictor.get_available_cities()
        return {
            "cities": cities,
            "count": len(cities)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cities: {str(e)}")


@app.get("/api/historical/{city}")
async def get_historical_data(city: str, hours: int = 48):
    """
    Get historical AQI data for a specific city
    
    Args:
        city: City name
        hours: Number of hours of historical data (default: 48, max: 168)
    
    Returns:
        JSON with historical AQI data
    """
    if hours < 1 or hours > 168:
        raise HTTPException(status_code=400, detail="Hours must be between 1 and 168")
    
    try:
        historical_data = predictor.generate_sample_historical_data(hours=hours, city=city)
        current_aqi = historical_data['aqi'].iloc[-1]
        current_category = predictor.categorize_aqi(current_aqi)
        health_suggestions = predictor.get_health_suggestions(current_aqi)
        
        return {
            "city": city,
            "current_aqi": round(current_aqi, 2),
            "current_category": current_category,
            "health_suggestions": health_suggestions,
            "historical_data": historical_data.to_dict('records'),
            "hours": hours,
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get historical data: {str(e)}")


@app.get("/api/predict")
async def get_prediction(city: str = "Delhi"):
    """
    Get AQI predictions for the next 48 hours for a specific city
    
    Args:
        city: City name (default: Delhi)
    
    Returns:
        JSON with current AQI, historical data, and 48-hour predictions
    """
    try:
        result = predictor.get_full_prediction(city=city)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/api/predict/{city}")
async def get_city_prediction(city: str):
    """
    Get AQI predictions for the next 48 hours for a specific city
    
    Args:
        city: City name
    
    Returns:
        JSON with current AQI and 48-hour predictions with health suggestions
    """
    try:
        result = predictor.get_full_prediction(city=city)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.get("/api/current")
async def get_current_aqi(city: str = "Delhi"):
    """
    Get current AQI value and category for a specific city
    
    Args:
        city: City name (default: Delhi)
    
    Returns:
        JSON with current AQI information
    """
    try:
        result = predictor.get_full_prediction(city=city)
        return {
            "city": city,
            "aqi": result['current_aqi'],
            "category": result['current_category'],
            "health_suggestions": result['health_suggestions'],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get current AQI: {str(e)}")


@app.get("/api/forecast/{hours}")
async def get_forecast(hours: int, city: str = "Delhi"):
    """
    Get AQI forecast for specific number of hours ahead for a city
    
    Args:
        hours: Number of hours to forecast (1-48)
        city: City name (default: Delhi)
    
    Returns:
        JSON with forecast data
    """
    if hours < 1 or hours > 48:
        raise HTTPException(status_code=400, detail="Hours must be between 1 and 48")
    
    try:
        result = predictor.get_full_prediction(city=city)
        forecast = result['predictions'][:hours]
        return {
            "city": city,
            "hours": hours,
            "forecast": forecast,
            "health_suggestions": result['health_suggestions'],
            "generated_at": result['generated_at']
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecast failed: {str(e)}")


@app.get("/api/pollutants/{city}")
async def get_pollutant_breakdown(city: str):
    """
    Get detailed breakdown of individual pollutants
    
    Args:
        city: City name
    
    Returns:
        JSON with pollutant levels and health impacts
    """
    try:
        # Get current AQI from predictor
        result = predictor.get_full_prediction(city=city)
        
        # Generate pollutant analysis based on AQI
        pollutants = pollutant_analyzer.get_pollutant_breakdown(city, result['current_aqi'])
        
        return {
            'city': city,
            'overall_aqi': result['current_aqi'],
            'category': result['current_category'],
            'pollutants': pollutants,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get pollutant data: {str(e)}")


@app.post("/api/compare-cities")
async def compare_cities(cities: list[str]):
    """
    Compare AQI across multiple cities
    
    Args:
        cities: List of city names
    
    Returns:
        JSON with comparison data
    """
    try:
        cities_data = []
        for city in cities:
            result = predictor.get_full_prediction(city=city)
            cities_data.append({
                'city': city,
                'current_aqi': result['current_aqi'],
                'category': result['current_category'],
                'health_suggestions': result['health_suggestions']
            })
        
        comparison = CityComparison.compare_cities(cities_data)
        return comparison
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@app.get("/api/activity-planner/{city}")
async def plan_activities(city: str, activity_type: str = "general"):
    """
    Get outdoor activity recommendations
    
    Args:
        city: City name
        activity_type: Type of activity (general, exercise, children, elderly, sensitive)
    
    Returns:
        JSON with recommended time slots for activities
    """
    try:
        result = predictor.get_full_prediction(city=city)
        recommendations = ActivityPlanner.get_activity_recommendations(
            city,
            result['predictions'], 
            activity_type
        )
        
        return {
            'city': city,
            'activity_recommendations': recommendations,
            'current_aqi': result['current_aqi'],
            'generated_at': datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Activity planning failed: {str(e)}")


@app.get("/api/air-purifier/{city}")
async def get_purifier_recommendations(city: str):
    """
    Get air purifier usage recommendations
    
    Args:
        city: City name
    
    Returns:
        JSON with purifier settings and usage recommendations
    """
    try:
        result = predictor.get_full_prediction(city=city)
        recommendations = AirPurifierAdvisor.get_recommendations(result['current_aqi'])
        
        return {
            'city': city,
            'purifier_recommendations': recommendations,
            'current_category': result['current_category'],
            'generated_at': datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get purifier recommendations: {str(e)}")


@app.get("/api/trends/{city}")
async def get_trends(city: str, hours: int = 168):
    """
    Get AQI trends and analytics
    
    Args:
        city: City name
        hours: Number of hours to analyze (default: 168 = 1 week)
    
    Returns:
        JSON with trend analysis
    """
    try:
        historical_data = predictor.generate_sample_historical_data(hours=hours, city=city)
        trends = trends_analyzer.analyze_trends(historical_data)
        
        return {
            'city': city,
            'analysis_period_hours': hours,
            'trends': trends,
            'generated_at': datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trend analysis failed: {str(e)}")


@app.get("/api/ai-advisor/{city}")
async def get_ai_advice(city: str):
    """
    Get AI-generated, science-backed AQI reduction plan for a city.

    Returns quantified actions: trees to plant, vehicles to restrict,
    industrial emission cuts, dust suppression, green cover targets.
    """
    try:
        result = predictor.get_full_prediction(city=city)
        current_aqi = result["current_aqi"]
        advice = ai_advisor.get_advice(city=city, current_aqi=current_aqi)
        return advice
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Advisor failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    print("Starting AQI Prediction Server...")
    print("Access the application at: http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
