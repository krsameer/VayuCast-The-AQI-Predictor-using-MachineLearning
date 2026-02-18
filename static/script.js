let aqiChart = null;
let fullPredictionData = null;
let selectedCity = null;
let currentView = null;


document.addEventListener('DOMContentLoaded', function() {
    loadCities();
    setupEventListeners();
});


async function loadCities() {
    try {
        const response = await fetch('/api/cities');
        const data = await response.json();
        
        const select = document.getElementById('citySelect');
        data.cities.forEach(city => {
            const option = document.createElement('option');
            option.value = city;
            option.textContent = city;
            select.appendChild(option);
        });

        initializeModules();
    } catch (error) {
        console.error('Error loading cities:', error);
        showError('Failed to load cities. Please refresh the page.');
    }
}

function setupEventListeners() {
    const citySelect = document.getElementById('citySelect');
    const viewHistoricalBtn = document.getElementById('viewHistoricalBtn');
    const viewPredictionBtn = document.getElementById('viewPredictionBtn');
    
    citySelect.addEventListener('change', function() {
        selectedCity = this.value;
        if (selectedCity) {
            viewHistoricalBtn.disabled = false;
            viewPredictionBtn.disabled = false;
            // Reset view
            document.getElementById('resultsContainer').style.display = 'none';
        } else {
            viewHistoricalBtn.disabled = true;
            viewPredictionBtn.disabled = true;
        }
    });
    
    viewHistoricalBtn.addEventListener('click', function() {
        if (selectedCity) {
            currentView = 'historical';
            loadHistoricalData(selectedCity);
        }
    });
    
    viewPredictionBtn.addEventListener('click', function() {
        if (selectedCity) {
            currentView = 'prediction';
            loadPredictionData(selectedCity);
        }
    });
    
    setupToggleButtons();
}

// Load historical data for a city
async function loadHistoricalData(city, hours = 48) {
    try {
        const response = await fetch(`/api/historical/${city}?hours=${hours}`);
        const data = await response.json();
        
        // Show results container
        document.getElementById('resultsContainer').style.display = 'block';
        document.getElementById('selectedCityName').textContent = city;
        
        // Update current AQI
        updateCurrentAQI(data);
        
        // Update health suggestions
        updateHealthSuggestions(data.health_suggestions);
        
        // Update chart with historical data only
        updateHistoricalChart(data);
        
        // Update forecast grid with historical data
        document.getElementById('chartTitle').textContent = `Previous ${hours} Hours - Historical AQI Data`;
        document.getElementById('forecastTitle').textContent = 'Historical Hourly Data';
        updateForecastGrid(data.historical_data.slice(-hours), hours > 24 ? 48 : hours, true);
        
        // Show sections
        document.getElementById('healthSuggestionsSection').style.display = 'block';
        document.getElementById('chartSection').style.display = 'block';
        document.getElementById('forecastSection').style.display = 'block';
        
        // Scroll to results
        document.getElementById('resultsContainer').scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        console.error('Error loading historical data:', error);
        showError('Failed to load historical data. Please try again.');
    }
}

// Load prediction data for a city
async function loadPredictionData(city) {
    try {
        const response = await fetch(`/api/predict/${city}`);
        const data = await response.json();
        fullPredictionData = data;
        
        // Show results container
        document.getElementById('resultsContainer').style.display = 'block';
        document.getElementById('selectedCityName').textContent = city;
        
        // Update current AQI
        updateCurrentAQI(data);
        
        // Update health suggestions
        updateHealthSuggestions(data.health_suggestions);
        
        // Update chart with predictions
        updatePredictionChart(data);
        
        // Update forecast grid with predictions
        document.getElementById('chartTitle').textContent = 'Next 48 Hours - AQI Predictions';
        document.getElementById('forecastTitle').textContent = 'Predicted Hourly Forecast';
        updateForecastGrid(data.predictions, 12, false);
        
        // Show sections
        document.getElementById('healthSuggestionsSection').style.display = 'block';
        document.getElementById('chartSection').style.display = 'block';
        document.getElementById('forecastSection').style.display = 'block';
        
        // Scroll to results
        document.getElementById('resultsContainer').scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        console.error('Error loading prediction data:', error);
        showError('Failed to load predictions. Please try again.');
    }
}

// Update current AQI display
function updateCurrentAQI(data) {
    const aqiValue = document.getElementById('currentAQI');
    const category = document.getElementById('currentCategory');
    const description = document.getElementById('currentDescription');
    const lastUpdate = document.getElementById('lastUpdate');
    
    aqiValue.textContent = Math.round(data.current_aqi);
    category.textContent = data.current_category.category;
    category.style.backgroundColor = data.current_category.color;
    category.style.color = getContrastColor(data.current_category.color);
    description.textContent = data.current_category.description;
    
    const updateTime = new Date(data.generated_at || new Date());
    lastUpdate.textContent = `Last updated: ${updateTime.toLocaleString()}`;
}

// Update health suggestions
function updateHealthSuggestions(healthData) {
    const icon = document.getElementById('healthIcon');
    const list = document.getElementById('healthSuggestionsList');
    
    icon.textContent = healthData.icon;
    list.innerHTML = '';
    
    let suggestionClass = '';
    const aqi = healthData.level;
    if (aqi === 'Unhealthy for Sensitive Groups' || aqi === 'Moderate') {
        suggestionClass = 'warning';
    } else if (aqi === 'Unhealthy' || aqi === 'Very Unhealthy') {
        suggestionClass = 'danger';
    } else if (aqi === 'Hazardous') {
        suggestionClass = 'critical';
    }
    
    healthData.suggestions.forEach(suggestion => {
        const item = document.createElement('div');
        item.className = `suggestion-item ${suggestionClass}`;
        item.textContent = suggestion;
        list.appendChild(item);
    });
}

// Create chart for historical data
function updateHistoricalChart(data) {
    const ctx = document.getElementById('aqiChart').getContext('2d');
    
    const historicalData = data.historical_data;
    
    const labels = historicalData.map(d => formatTime(d.timestamp));
    const values = historicalData.map(d => d.aqi);
    
    if (aqiChart) {
        aqiChart.destroy();
    }
    
    aqiChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Historical AQI',
                    data: values,
                    borderColor: '#2563eb',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    borderWidth: 2,
                    tension: 0.4,
                    pointRadius: 2,
                    pointHoverRadius: 5,
                    fill: true
                }
            ]
        },
        options: getChartOptions('AQI Value')
    });
}

// Create chart for predictions
function updatePredictionChart(data) {
    const ctx = document.getElementById('aqiChart').getContext('2d');
    
    // Combine historical and prediction data
    const historicalData = data.historical_data.slice(-24); // Last 24 hours
    const predictions = data.predictions;
    
    const labels = [
        ...historicalData.map(d => formatTime(d.timestamp)),
        ...predictions.map(d => formatTime(d.timestamp))
    ];
    
    const historicalValues = [
        ...historicalData.map(d => d.aqi),
        ...new Array(predictions.length).fill(null)
    ];
    
    const predictionValues = [
        ...new Array(historicalData.length).fill(null),
        ...predictions.map(d => d.predicted_aqi)
    ];
    
    const confidenceUpper = [
        ...new Array(historicalData.length).fill(null),
        ...predictions.map(d => d.confidence_upper)
    ];
    
    const confidenceLower = [
        ...new Array(historicalData.length).fill(null),
        ...predictions.map(d => d.confidence_lower)
    ];
    
    if (aqiChart) {
        aqiChart.destroy();
    }
    
    aqiChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Historical AQI',
                    data: historicalValues,
                    borderColor: '#2563eb',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    borderWidth: 2,
                    tension: 0.4,
                    pointRadius: 2,
                    pointHoverRadius: 5
                },
                {
                    label: 'Predicted AQI',
                    data: predictionValues,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.4,
                    pointRadius: 2,
                    pointHoverRadius: 5
                },
                {
                    label: 'Upper Confidence',
                    data: confidenceUpper,
                    borderColor: 'rgba(239, 68, 68, 0.3)',
                    backgroundColor: 'transparent',
                    borderWidth: 1,
                    borderDash: [2, 2],
                    pointRadius: 0,
                    fill: false
                },
                {
                    label: 'Lower Confidence',
                    data: confidenceLower,
                    borderColor: 'rgba(239, 68, 68, 0.3)',
                    backgroundColor: 'transparent',
                    borderWidth: 1,
                    borderDash: [2, 2],
                    pointRadius: 0,
                    fill: '-1'
                }
            ]
        },
        options: getChartOptions('AQI Value')
    });
}

// Common chart options
function getChartOptions(yAxisLabel) {
    return {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
            mode: 'index',
            intersect: false,
        },
        plugins: {
            legend: {
                display: true,
                position: 'top',
            },
            tooltip: {
                callbacks: {
                    label: function(context) {
                        let label = context.dataset.label || '';
                        if (label) {
                            label += ': ';
                        }
                        if (context.parsed.y !== null) {
                            label += Math.round(context.parsed.y) + ' AQI';
                        }
                        return label;
                    }
                }
            }
        },
        scales: {
            y: {
                beginAtZero: true,
                title: {
                    display: true,
                    text: yAxisLabel
                },
                grid: {
                    color: 'rgba(0, 0, 0, 0.05)'
                }
            },
            x: {
                title: {
                    display: true,
                    text: 'Time'
                },
                grid: {
                    display: false
                },
                ticks: {
                    maxRotation: 45,
                    minRotation: 45,
                    maxTicksLimit: 12
                }
            }
        }
    };
}

// Update forecast grid
function updateForecastGrid(dataArray, hoursToShow, isHistorical = false) {
    const grid = document.getElementById('forecastGrid');
    grid.innerHTML = '';
    
    const limitedData = dataArray.slice(-hoursToShow); // Get last N hours for historical, first N for predictions
    
    limitedData.forEach(item => {
        const aqiValue = isHistorical ? item.aqi : item.predicted_aqi;
        const itemDiv = document.createElement('div');
        itemDiv.className = 'forecast-item';
        
        const category = categorizeAQI(aqiValue);
        itemDiv.style.borderLeftColor = category.color;
        
        let confidenceHTML = '';
        if (!isHistorical && item.confidence_lower && item.confidence_upper) {
            confidenceHTML = `
                <div class="forecast-confidence">
                    Range: ${Math.round(item.confidence_lower)} - ${Math.round(item.confidence_upper)}
                </div>
            `;
        }
        
        itemDiv.innerHTML = `
            <div class="forecast-time">${formatDateTime(item.timestamp)}</div>
            <div class="forecast-aqi" style="color: ${category.color}">
                ${Math.round(aqiValue)}
            </div>
            <div class="forecast-category" style="background-color: ${category.color}; color: ${getContrastColor(category.color)}">
                ${category.category}
            </div>
            ${confidenceHTML}
        `;
        
        grid.appendChild(itemDiv);
    });
}

// Setup toggle buttons
function setupToggleButtons() {
    const buttons = document.querySelectorAll('.toggle-btn');
    buttons.forEach(button => {
        button.addEventListener('click', function() {
            // Remove active class from all buttons
            buttons.forEach(btn => btn.classList.remove('active'));
            
            // Add active class to clicked button
            this.classList.add('active');
            
            // Update forecast grid based on current view
            const hours = parseInt(this.dataset.hours);
            if (currentView === 'historical' && selectedCity) {
                loadHistoricalData(selectedCity, hours);
            } else if (currentView === 'prediction' && fullPredictionData) {
                updateForecastGrid(fullPredictionData.predictions, hours, false);
            }
        });
    });
}

// Helper function to categorize AQI
function categorizeAQI(aqi) {
    if (aqi <= 50) {
        return { category: 'Good', color: '#00e400' };
    } else if (aqi <= 100) {
        return { category: 'Moderate', color: '#ffff00' };
    } else if (aqi <= 150) {
        return { category: 'Unhealthy for Sensitive', color: '#ff7e00' };
    } else if (aqi <= 200) {
        return { category: 'Unhealthy', color: '#ff0000' };
    } else if (aqi <= 300) {
        return { category: 'Very Unhealthy', color: '#8f3f97' };
    } else {
        return { category: 'Hazardous', color: '#7e0023' };
    }
}

// Helper function to format time
function formatTime(timestamp) {
    const date = new Date(timestamp);
    return date.toLocaleTimeString('en-US', { 
        hour: 'numeric', 
        minute: '2-digit',
        hour12: true 
    });
}

// Helper function to format date and time
function formatDateTime(timestamp) {
    const date = new Date(timestamp);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    
    let dayLabel = '';
    if (date.toDateString() === today.toDateString()) {
        dayLabel = 'Today';
    } else if (date.toDateString() === tomorrow.toDateString()) {
        dayLabel = 'Tomorrow';
    } else {
        dayLabel = date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    }
    
    const time = date.toLocaleTimeString('en-US', { 
        hour: 'numeric', 
        hour12: true 
    });
    
    return `${dayLabel} ${time}`;
}

// Helper function to get contrast color for text
function getContrastColor(hexColor) {
    // Convert hex to RGB
    const r = parseInt(hexColor.substr(1, 2), 16);
    const g = parseInt(hexColor.substr(3, 2), 16);
    const b = parseInt(hexColor.substr(5, 2), 16);
    
    // Calculate luminance
    const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
    
    return luminance > 0.5 ? '#000000' : '#ffffff';
}

// Show error message
function showError(message) {
    const aqiValue = document.getElementById('currentAQI');
    const category = document.getElementById('currentCategory');
    const description = document.getElementById('currentDescription');
    
    aqiValue.textContent = '!';
    category.textContent = 'Error';
    category.style.backgroundColor = '#ef4444';
    category.style.color = 'white';
    description.textContent = message;
    
    console.error(message);
}
