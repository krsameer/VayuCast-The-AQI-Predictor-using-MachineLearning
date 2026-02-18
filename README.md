# AQI Predictor - 48 Hour Air Quality Forecast for Indian Cities

A modern web application that predicts Air Quality Index (AQI) for the next 48 hours for major Indian cities using machine learning and provides a beautiful, interactive interface to visualize predictions and historical data with personalized health recommendations.

## Features

- 🏙️ **14 Major Indian Cities** - Delhi, Mumbai, Bangalore, Chennai, Kolkata, Pune, and more
- � **Historical Data View** - View previous 12/24/48 hours of AQI data
- �🔮 **48-Hour AQI Predictions** - Get accurate air quality forecasts
- � **Health Recommendations** - Get personalized suggestions based on AQI levels
- 📈 **Interactive Charts** - Visualize historical data and predictions with Chart.js
- 🎨 **Clean UI** - Modern, responsive design that works on all devices
- 🤖 **Machine Learning** - Powered by time series forecasting algorithms
- 🔄 **City Selection** - Choose from top polluted cities in India
- 📱 **Responsive Design** - Works perfectly on desktop, tablet, and mobile

## Tech Stack

- **Backend**: Python, FastAPI
- **Machine Learning**: Hugging Face Transformers, PyTorch, scikit-learn
- **Frontend**: HTML5, CSS3, JavaScript
- **Visualization**: Chart.js
- **Data Processing**: Pandas, NumPy

## Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd /home/user/aq_predictor
   ```

2. **Install dependencies** (already done if using the virtual environment):
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

1. **Start the FastAPI server**:
   ```bash
   python app.py
   ```

   Or using uvicorn directly:
   ```bash
   uvicorn app:app --host 0.0.0.0 --port 8000 --reload
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:8000
   ```

## How to Use

1. **Select a City** - Choose from the dropdown of Indian cities (Delhi, Bangalore, Mumbai, etc.)
2. **View Historical Data** - Click "View Historical Data" to see previous 12/24/48 hours
3. **Get Predictions** - Click "Predict Future AQI" to get next 24/48 hour forecasts
4. **Review Health Suggestions** - See personalized health recommendations based on current AQI

## Available Cities

The application covers 14 major Indian cities with varying pollution levels:

**Highly Polluted:**
- Delhi (AQI ~180)
- Ghaziabad (AQI ~170)
- Noida (AQI ~165)
- Faridabad (AQI ~160)
- Kanpur (AQI ~155)
- Lucknow (AQI ~150)

**Moderately to Highly Polluted:**
- Patna (AQI ~145)
- Kolkata (AQI ~130)
- Ahmedabad (AQI ~120)
- Mumbai (AQI ~110)
- Pune (AQI ~105)
- Hyderabad (AQI ~100)
- Chennai (AQI ~95)
- Bangalore (AQI ~85)

## API Endpoints

### Get Available Cities
```
GET /api/cities
```
Returns list of all available Indian cities.

### Get Historical Data
```
GET /api/historical/{city}?hours=48
```
Returns historical AQI data for a specific city (12-168 hours).

### Get Complete Prediction
```
GET /api/predict/{city}
```
Returns current AQI, historical data, and 48-hour predictions with health suggestions.

### Get Current AQI
```
GET /api/current?city=Delhi
```
Returns only the current AQI value and category for a city.

### Get Forecast for Specific Hours
```
GET /api/forecast/{hours}?city=Delhi
```
Returns forecast for specified number of hours (1-48) for a city.

### Health Check
```
GET /api/health
```
Returns server health status.

## Project Structure

```
aq_predictor/
├── app.py                  # FastAPI backend server
├── aqi_predictor.py        # ML prediction engine
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── static/                # Frontend files
    ├── index.html         # Main HTML page
    ├── style.css          # Styling
    └── script.js          # JavaScript logic
```

## How It Works

1. **City Selection**: Choose from 14 major Indian cities with different base pollution levels
2. **Data Generation**: The system generates realistic historical AQI data with:
   - Daily cycles (higher during day, lower at night)
   - Rush hour patterns (morning and evening peaks)
   - Weekend variations
   - Seasonal factors (winter pollution, monsoon relief)
3. **Feature Extraction**: Extracts patterns like hourly averages, trends, and seasonal variations
4. **Prediction**: Uses time series forecasting with exponential smoothing and pattern recognition
5. **Confidence Intervals**: Calculates prediction uncertainty based on historical variance
6. **Health Recommendations**: Provides specific suggestions based on AQI level:
   - **Good (0-50)**: Enjoy outdoor activities
   - **Moderate (51-100)**: Generally safe, sensitive groups should be cautious
   - **Unhealthy for Sensitive (101-150)**: Wear masks, limit outdoor exposure
   - **Unhealthy (151-200)**: Everyone should reduce outdoor activities
   - **Very Unhealthy (201-300)**: Health alert, stay indoors
   - **Hazardous (301+)**: Emergency conditions, avoid all outdoor exposure

## AQI Categories

| Range | Category | Color | Description |
|-------|----------|-------|-------------|
| 0-50 | Good | Green | Air quality is satisfactory |
| 51-100 | Moderate | Yellow | Air quality is acceptable |
| 101-150 | Unhealthy for Sensitive Groups | Orange | Sensitive groups may experience effects |
| 151-200 | Unhealthy | Red | Everyone may experience health effects |
| 201-300 | Very Unhealthy | Purple | Health alert: serious health effects |
| 301+ | Hazardous | Maroon | Health warnings of emergency conditions |

## Customization

### Using Real Data
To use real AQI data instead of generated samples, modify the `aqi_predictor.py` file:

```python
def get_real_aqi_data():
    # Fetch from your data source (API, database, etc.)
    # Return DataFrame with 'timestamp' and 'aqi' columns
    pass
```

### Adjusting Prediction Window
Change the prediction hours in `aqi_predictor.py`:

```python
self.prediction_hours = 48  # Change to desired hours
```

## Development

To run in development mode with auto-reload:

```bash
uvicorn app:app --reload
```

## Testing

Test the prediction engine:

```bash
python aqi_predictor.py
```

## Future Enhancements

- Integration with real-time AQI data sources (EPA, OpenAQ, etc.)
- Historical data storage and analysis
- Multiple location support with maps
- Weather data integration
- Push notifications for unhealthy AQI levels
- Export predictions to CSV/JSON
- User authentication and personalization

## License

MIT License - feel free to use this project for any purpose!

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- Hugging Face for ML infrastructure
- FastAPI for the amazing web framework
- Chart.js for beautiful visualizations
- EPA for AQI standards and guidelines
