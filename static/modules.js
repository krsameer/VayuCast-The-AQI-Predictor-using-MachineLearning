// Module functions for additional features

let comparisonChart = null;

// Navigation handling
function setupModuleNavigation() {
    const navTabs = document.querySelectorAll('.nav-tab');
    const modules = {
        'main': document.getElementById('mainModule'),
        'pollutants': document.getElementById('pollutantsModule'),
        'compare': document.getElementById('compareModule'),
        'activities': document.getElementById('activitiesModule'),
        'purifier': document.getElementById('purifierModule'),
        'trends': document.getElementById('trendsModule'),
        'advisor': document.getElementById('advisorModule')
    };
    
    navTabs.forEach(tab => {
        tab.addEventListener('click', function() {
            // Remove active class from all tabs
            navTabs.forEach(t => t.classList.remove('active'));
            this.classList.add('active');
            
            // Hide all modules
            Object.values(modules).forEach(module => {
                if (module) module.style.display = 'none';
            });
            
            // Hide results container for main module
            if (this.dataset.module === 'main') {
                document.getElementById('resultsContainer').style.display = 'none';
            }
            
            // Show selected module
            const selectedModule = modules[this.dataset.module];
            if (selectedModule) {
                selectedModule.style.display = 'block';
            }
        });
    });
}

// Pollutant Analysis Module
async function analyzePollutants(city) {
    try {
        const response = await fetch(`/api/pollutants/${city}`);
        const data = await response.json();
        
        displayPollutantResults(data);
    } catch (error) {
        console.error('Error analyzing pollutants:', error);
        alert('Failed to analyze pollutants. Please try again.');
    }
}

function displayPollutantResults(data) {
    const grid = document.getElementById('pollutantGrid');
    const results = document.getElementById('pollutantResults');
    
    grid.innerHTML = '';
    
    Object.entries(data.pollutants).forEach(([name, info]) => {
        const card = document.createElement('div');
        card.className = 'pollutant-card';
        card.style.borderLeftColor = info.status === 'Safe' ? '#00e400' : '#ff0000';
        
        card.innerHTML = `
            <div class="pollutant-header">
                <div class="pollutant-name">${name}</div>
                <div class="pollutant-status ${info.status.toLowerCase()}">${info.status}</div>
            </div>
            <div class="pollutant-value">${info.value} ${info.unit}</div>
            <div class="pollutant-limit">Safe Limit: ${info.safe_limit} ${info.unit} (${info.percentage_of_limit}%)</div>
            <div class="pollutant-impact">💡 ${info.health_impact}</div>
        `;
        
        grid.appendChild(card);
    });
    
    results.style.display = 'block';
}

// City Comparison Module
async function compareCities(cities) {
    try {
        const response = await fetch('/api/compare-cities', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(cities)
        });
        const data = await response.json();
        
        displayComparisonResults(data);
    } catch (error) {
        console.error('Error comparing cities:', error);
        alert('Failed to compare cities. Please try again.');
    }
}

function displayComparisonResults(data) {
    const summary = document.getElementById('comparisonSummary');
    const results = document.getElementById('comparisonResults');
    
    // Display summary
    summary.innerHTML = `
        <h3>Comparison Summary</h3>
        <div class="comparison-stats">
            <div class="stat-card" style="border-left-color: #00e400;">
                <div class="stat-label">Best Air Quality</div>
                <div class="stat-value">${data.best_city.city}</div>
                <div class="stat-label">AQI: ${Math.round(data.best_city.current_aqi)}</div>
            </div>
            <div class="stat-card" style="border-left-color: #ff0000;">
                <div class="stat-label">Worst Air Quality</div>
                <div class="stat-value">${data.worst_city.city}</div>
                <div class="stat-label">AQI: ${Math.round(data.worst_city.current_aqi)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Average AQI</div>
                <div class="stat-value">${data.average_aqi}</div>
            </div>
        </div>
    `;
    
    // Create comparison chart
    createComparisonChart(data.ranking);
    
    results.style.display = 'block';
}

function createComparisonChart(cities) {
    const ctx = document.getElementById('comparisonChart').getContext('2d');
    
    if (comparisonChart) {
        comparisonChart.destroy();
    }
    
    const labels = cities.map(c => c.city);
    const aqiValues = cities.map(c => c.current_aqi);
    const colors = aqiValues.map(aqi => {
        if (aqi <= 50) return '#00e400';
        if (aqi <= 100) return '#ffff00';
        if (aqi <= 150) return '#ff7e00';
        if (aqi <= 200) return '#ff0000';
        if (aqi <= 300) return '#8f3f97';
        return '#7e0023';
    });
    
    comparisonChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Current AQI',
                data: aqiValues,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `AQI: ${Math.round(context.parsed.y)}`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'AQI Value'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'City'
                    }
                }
            }
        }
    });
}

// Activity Planner Module
async function planActivities(city, activityType) {
    try {
        const response = await fetch(`/api/activity-planner/${city}?activity_type=${activityType}`);
        const data = await response.json();
        
        displayActivityResults(data);
    } catch (error) {
        console.error('Error planning activities:', error);
        alert('Failed to plan activities. Please try again.');
    }
}

function displayActivityResults(data) {
    const recommendation = document.getElementById('activityRecommendation');
    const grid = document.getElementById('safeSlotsGrid');
    const results = document.getElementById('activityResults');
    
    const rec = data.activity_recommendations;
    
    recommendation.innerHTML = `
        <h3>Activity Recommendations for ${data.city}</h3>
        <div class="recommendation-text">${rec.recommendation}</div>
        <div class="comparison-stats">
            <div class="stat-card">
                <div class="stat-label">Activity Type</div>
                <div class="stat-value">${rec.activity_type}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">AQI Threshold</div>
                <div class="stat-value">${rec.threshold}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Safe Hours Available</div>
                <div class="stat-value">${rec.total_safe_hours}</div>
            </div>
        </div>
    `;
    
    grid.innerHTML = '';
    
    if (rec.safe_slots.length > 0) {
        grid.innerHTML += '<h4>✅ Recommended Safe Times</h4>';
        rec.safe_slots.forEach(slot => {
            const card = document.createElement('div');
            card.className = 'time-slot-card safe';
            card.innerHTML = `
                <div>${formatDateTime(slot.time)}</div>
                <div style="font-weight: 700; color: #00e400;">AQI: ${Math.round(slot.aqi)}</div>
            `;
            grid.appendChild(card);
        });
    }
    
    if (rec.moderate_slots.length > 0 && rec.safe_slots.length < 5) {
        grid.innerHTML += '<h4 style="margin-top: 20px;">⚠️ Moderate Times (Use Caution)</h4>';
        rec.moderate_slots.forEach(slot => {
            const card = document.createElement('div');
            card.className = 'time-slot-card moderate';
            card.innerHTML = `
                <div>${formatDateTime(slot.time)}</div>
                <div style="font-weight: 700; color: #ff7e00;">AQI: ${Math.round(slot.aqi)}</div>
            `;
            grid.appendChild(card);
        });
    }
    
    results.style.display = 'block';
}

// Air Purifier Module
async function getPurifierRecommendations(city) {
    try {
        const response = await fetch(`/api/air-purifier/${city}`);
        const data = await response.json();
        
        displayPurifierResults(data);
    } catch (error) {
        console.error('Error getting purifier recommendations:', error);
        alert('Failed to get purifier recommendations. Please try again.');
    }
}

function displayPurifierResults(data) {
    const advice = document.getElementById('purifierAdvice');
    const results = document.getElementById('purifierResults');
    const rec = data.purifier_recommendations;
    
    advice.innerHTML = `
        <div class="advice-card">
            <div class="advice-title">📊 Current Conditions - ${data.city}</div>
            <div class="settings-grid">
                <div class="setting-item">
                    <div class="setting-label">Outdoor AQI</div>
                    <div class="setting-value">${Math.round(rec.outdoor_aqi)}</div>
                </div>
                <div class="setting-item">
                    <div class="setting-label">Estimated Indoor AQI</div>
                    <div class="setting-value">${rec.estimated_indoor_aqi}</div>
                </div>
            </div>
        </div>
        
        <div class="advice-card">
            <div class="advice-title">⚙️ Recommended Purifier Settings</div>
            <div class="settings-grid">
                <div class="setting-item">
                    <div class="setting-label">Speed Setting</div>
                    <div class="setting-value">${rec.recommended_settings.speed}</div>
                </div>
                <div class="setting-item">
                    <div class="setting-label">Operating Mode</div>
                    <div class="setting-value">${rec.recommended_settings.mode}</div>
                </div>
                <div class="setting-item">
                    <div class="setting-label">Runtime (hours/day)</div>
                    <div class="setting-value">${rec.runtime_hours}h</div>
                </div>
            </div>
        </div>
        
        <div class="advice-card">
            <div class="advice-title">🪟 Ventilation Advice</div>
            <div class="advice-content">${rec.ventilation_advice}</div>
        </div>
        
        <div class="advice-card">
            <div class="advice-title">🔬 Recommended Filter Type</div>
            <div class="advice-content">${rec.filter_type}</div>
        </div>
        
        ${rec.additional_measures ? `
            <div class="advice-card">
                <div class="advice-title">⚠️ Additional Measures</div>
                <div class="advice-content">
                    <ul style="margin-left: 20px;">
                        ${rec.additional_measures.map(m => `<li>${m}</li>`).join('')}
                    </ul>
                </div>
            </div>
        ` : ''}
    `;
    
    results.style.display = 'block';
}

// Trends Analysis Module
async function analyzeTrends(city, hours) {
    try {
        const response = await fetch(`/api/trends/${city}?hours=${hours}`);
        const data = await response.json();
        
        displayTrendsResults(data);
    } catch (error) {
        console.error('Error analyzing trends:', error);
        alert('Failed to analyze trends. Please try again.');
    }
}

function displayTrendsResults(data) {
    const summary = document.getElementById('trendsSummary');
    const pattern = document.getElementById('hourlyPattern');
    const results = document.getElementById('trendsResults');
    const trends = data.trends;
    
    summary.innerHTML = `
        <h3>Statistical Summary - ${data.city}</h3>
        <div class="trends-stats">
            <div class="stat-card">
                <div class="stat-label">Average AQI</div>
                <div class="stat-value">${trends.average_aqi}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Minimum AQI</div>
                <div class="stat-value" style="color: #00e400;">${trends.min_aqi}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Maximum AQI</div>
                <div class="stat-value" style="color: #ff0000;">${trends.max_aqi}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Trend</div>
                <div class="stat-value" style="color: ${trends.trend === 'improving' ? '#00e400' : '#ff0000'};">
                    ${trends.trend === 'improving' ? '↓' : '↑'} ${trends.trend_percentage}%
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Volatility</div>
                <div class="stat-value">${trends.volatility}</div>
            </div>
        </div>
    `;
    
    pattern.innerHTML = `
        <h3>Best & Worst Hours of the Day</h3>
        <h4 style="color: #00e400; margin-top: 20px;">✅ Best Hours (Lowest AQI)</h4>
        <div class="hour-list">
            ${trends.best_hours.map(h => `
                <div class="hour-item">
                    <div class="hour-time">${formatHour(h.hour)}</div>
                    <div class="hour-aqi" style="color: #00e400;">${h.aqi}</div>
                </div>
            `).join('')}
        </div>
        
        <h4 style="color: #ff0000; margin-top: 20px;">⚠️ Worst Hours (Highest AQI)</h4>
        <div class="hour-list">
            ${trends.worst_hours.map(h => `
                <div class="hour-item">
                    <div class="hour-time">${formatHour(h.hour)}</div>
                    <div class="hour-aqi" style="color: #ff0000;">${h.aqi}</div>
                </div>
            `).join('')}
        </div>
    `;
    
    results.style.display = 'block';
}

function formatHour(hour) {
    const period = hour >= 12 ? 'PM' : 'AM';
    const displayHour = hour === 0 ? 12 : hour > 12 ? hour - 12 : hour;
    return `${displayHour}:00 ${period}`;
}

// Initialize all modules
function initializeModules() {
    // Populate other selectors (cities are already loaded by loadCities() in script.js)
    const citySelect = document.getElementById('citySelect');
    const pollutantCitySelect = document.getElementById('pollutantCitySelect');
    const activityCitySelect = document.getElementById('activityCitySelect');
    const purifierCitySelect = document.getElementById('purifierCitySelect');
    const trendsCitySelect = document.getElementById('trendsCitySelect');
    const advisorCitySelect = document.getElementById('advisorCitySelect');
    
    // Copy options to other selects
    [pollutantCitySelect, activityCitySelect, purifierCitySelect, trendsCitySelect, advisorCitySelect].forEach(select => {
        select.innerHTML = citySelect.innerHTML;
    });
    
    // Setup city checkboxes for comparison
    const checkboxContainer = document.getElementById('cityCheckboxes');
    Array.from(citySelect.options).slice(1).forEach(option => {
        const div = document.createElement('div');
        div.className = 'city-checkbox-item';
        div.innerHTML = `
            <input type="checkbox" id="city-${option.value}" value="${option.value}">
            <label for="city-${option.value}">${option.textContent}</label>
        `;
        checkboxContainer.appendChild(div);
    });
    
    // Setup module navigation
    setupModuleNavigation();
    
    // Pollutant module
    document.getElementById('pollutantCitySelect').addEventListener('change', function() {
        document.getElementById('analyzePollutantsBtn').disabled = !this.value;
    });
    
    document.getElementById('analyzePollutantsBtn').addEventListener('click', function() {
        const city = document.getElementById('pollutantCitySelect').value;
        if (city) analyzePollutants(city);
    });
    
    // Comparison module
    document.getElementById('compareBtn').addEventListener('click', function() {
        const checkboxes = document.querySelectorAll('#cityCheckboxes input[type="checkbox"]:checked');
        const cities = Array.from(checkboxes).map(cb => cb.value);
        
        if (cities.length < 2) {
            alert('Please select at least 2 cities to compare');
            return;
        }
        
        if (cities.length > 6) {
            alert('Please select no more than 6 cities');
            return;
        }
        
        compareCities(cities);
    });
    
    // Activity planner module
    document.getElementById('activityCitySelect').addEventListener('change', function() {
        document.getElementById('planActivityBtn').disabled = !this.value;
    });
    
    document.getElementById('planActivityBtn').addEventListener('click', function() {
        const city = document.getElementById('activityCitySelect').value;
        const activityType = document.getElementById('activityType').value;
        if (city) planActivities(city, activityType);
    });
    
    // Air purifier module
    document.getElementById('purifierCitySelect').addEventListener('change', function() {
        document.getElementById('getPurifierAdviceBtn').disabled = !this.value;
    });
    
    document.getElementById('getPurifierAdviceBtn').addEventListener('click', function() {
        const city = document.getElementById('purifierCitySelect').value;
        if (city) getPurifierRecommendations(city);
    });
    
    // Trends module
    document.getElementById('trendsCitySelect').addEventListener('change', function() {
        document.getElementById('analyzeTrendsBtn').disabled = !this.value;
    });
    
    document.getElementById('analyzeTrendsBtn').addEventListener('click', function() {
        const city = document.getElementById('trendsCitySelect').value;
        const hours = document.getElementById('trendsTimePeriod').value;
        if (city) analyzeTrends(city, hours);
    });

    // AI Advisor module
    document.getElementById('advisorCitySelect').addEventListener('change', function() {
        document.getElementById('getAdviceBtn').disabled = !this.value;
    });

    document.getElementById('getAdviceBtn').addEventListener('click', function() {
        const city = document.getElementById('advisorCitySelect').value;
        if (city) loadAIAdvisor(city);
    });
}

// ============================================================
// AI Advisor Module
// ============================================================

const PRIORITY_COLORS = {
    'Immediate':    '#ef4444',
    'High':         '#f97316',
    'Medium-term':  '#3b82f6',
    'Long-term':    '#10b981',
};

const SEVERITY_COLORS = {
    'Good':                            '#00e400',
    'Moderate':                        '#e5c000',
    'Unhealthy for Sensitive Groups':  '#ff7e00',
    'Unhealthy':                       '#ef4444',
    'Very Unhealthy':                  '#8f3f97',
    'Hazardous':                       '#7e0023',
};

async function loadAIAdvisor(city) {
    const btn = document.getElementById('getAdviceBtn');
    const results = document.getElementById('advisorResults');

    btn.textContent = '⏳ Analysing...';
    btn.disabled = true;
    results.style.display = 'none';

    try {
        const res = await fetch(`/api/ai-advisor/${encodeURIComponent(city)}`);
        if (!res.ok) throw new Error(`Server error ${res.status}`);
        const data = await res.json();
        renderAIAdvisor(data);
        results.style.display = 'block';
    } catch (err) {
        console.error('AI Advisor error:', err);
        alert('Failed to generate AI action plan. Please try again.');
    } finally {
        btn.textContent = '🤖 Generate AI Action Plan';
        btn.disabled = false;
    }
}

function renderAIAdvisor(data) {
    renderAdvisorSummary(data);
    renderAdvisorStats(data);
    renderAdvisorProgress(data);
    renderAdvisorActions(data);
    renderAdvisorTimeline(data);
}

function renderAdvisorSummary(data) {
    const el = document.getElementById('advisorSummary');
    const color = SEVERITY_COLORS[data.severity] || '#888';

    if (data.status === 'clean') {
        el.innerHTML = `
            <div class="advisor-clean-banner">
                <div class="advisor-clean-icon">✅</div>
                <div>
                    <h3>Air Quality is Good!</h3>
                    <p>${data.message}</p>
                </div>
            </div>`;
        return;
    }

    el.innerHTML = `
        <div class="advisor-banner" style="border-left: 6px solid ${color};">
            <div class="advisor-banner-top">
                <div class="advisor-aqi-badge" style="background:${color}; color:${color === '#e5c000' ? '#000' : '#fff'};">
                    AQI ${data.current_aqi}
                </div>
                <div class="advisor-severity" style="color:${color};">${data.severity}</div>
                <div class="advisor-arrow">→</div>
                <div class="advisor-target">
                    Target: AQI ${data.target_aqi} <span class="advisor-tag">Good</span>
                </div>
            </div>
            <p class="advisor-summary-text">${data.summary}</p>
        </div>`;
}

function renderAdvisorStats(data) {
    const el = document.getElementById('advisorStats');
    if (!data.key_stats || !data.key_stats.length) { el.innerHTML = ''; return; }

    el.innerHTML = `
        <div class="advisor-stats-grid">
            ${data.key_stats.map(s => `
                <div class="advisor-stat-card">
                    <div class="advisor-stat-icon">${s.icon}</div>
                    <div class="advisor-stat-value">${s.value}</div>
                    <div class="advisor-stat-label">${s.label}</div>
                </div>`).join('')}
        </div>`;
}

function renderAdvisorProgress(data) {
    const el = document.getElementById('advisorProgress');
    if (!data.expected_total_reduction) { el.innerHTML = ''; return; }

    const pct = Math.min(100, Math.round((data.expected_total_reduction / data.excess_aqi) * 100));
    const projectedColor = data.projected_aqi_after_all_actions <= 50 ? '#00e400' :
                           data.projected_aqi_after_all_actions <= 100 ? '#e5c000' :
                           data.projected_aqi_after_all_actions <= 150 ? '#ff7e00' : '#ef4444';

    el.innerHTML = `
        <div class="advisor-progress-card">
            <div class="advisor-progress-header">
                <span>📉 Projected AQI Improvement</span>
                <span class="advisor-progress-numbers">
                    ${data.current_aqi} → <strong style="color:${projectedColor}">${data.projected_aqi_after_all_actions}</strong>
                    &nbsp;(−${data.expected_total_reduction} pts &nbsp;|&nbsp; ${pct}% reduction)
                </span>
            </div>
            <div class="advisor-progress-bar-bg">
                <div class="advisor-progress-bar-fill" style="width:${pct}%; background: linear-gradient(90deg, #ef4444, #10b981);"></div>
            </div>
            <div class="advisor-progress-labels">
                <span>Current: ${data.current_aqi}</span>
                <span>Safe limit: ${data.target_aqi}</span>
            </div>
        </div>`;
}

function renderAdvisorActions(data) {
    const grid = document.getElementById('advisorActionsGrid');
    if (!data.actions || !data.actions.length) { grid.innerHTML = ''; return; }

    const sorted = [...data.actions].sort((a, b) => a.priority_level - b.priority_level);

    grid.innerHTML = `
        <h3 class="advisor-section-title">🛠️ Action Plan</h3>
        <div class="advisor-cards">
            ${sorted.map(action => {
                const color = PRIORITY_COLORS[action.priority] || '#888';
                const detailRows = Object.entries(action.details || {}).map(([k, v]) =>
                    `<div class="advisor-detail-row"><span class="advisor-detail-key">${k}</span><span class="advisor-detail-val">${v}</span></div>`
                ).join('');
                const steps = (action.steps || []).map((s, i) =>
                    `<li class="advisor-step"><span class="advisor-step-num">${i + 1}</span>${s}</li>`
                ).join('');

                return `
                <div class="advisor-action-card">
                    <div class="advisor-action-header" style="border-left: 5px solid ${color};">
                        <span class="advisor-action-icon">${action.icon}</span>
                        <div class="advisor-action-title-block">
                            <h4>${action.action}</h4>
                            <span class="advisor-action-meta">
                                <span class="advisor-priority-badge" style="background:${color};">${action.priority}</span>
                                <span class="advisor-timeframe">⏱ ${action.timeframe}</span>
                                <span class="advisor-gain">📉 −${action.aqi_reduction} AQI pts</span>
                            </span>
                        </div>
                    </div>
                    <div class="advisor-action-body">
                        <div class="advisor-details">${detailRows}</div>
                        <ul class="advisor-steps">${steps}</ul>
                        ${action.science_note ?
                            `<div class="advisor-science-note">📚 ${action.science_note}</div>` : ''}
                    </div>
                </div>`;
            }).join('')}
        </div>`;
}

function renderAdvisorTimeline(data) {
    const el = document.getElementById('advisorTimeline');
    if (!data.timeline_label) { el.innerHTML = ''; return; }

    el.innerHTML = `
        <div class="advisor-timeline-card">
            <h3>⏳ Estimated Recovery Timeline</h3>
            <p class="advisor-timeline-label">${data.timeline_label}</p>
            <div class="advisor-timeline-phases">
                <div class="advisor-phase immediate">
                    <div class="advisor-phase-dot"></div>
                    <div>
                        <strong>Immediate (Days)</strong>
                        <p>Vehicle restriction, dust suppression, construction management</p>
                    </div>
                </div>
                <div class="advisor-phase short">
                    <div class="advisor-phase-dot"></div>
                    <div>
                        <strong>Short-term (Months)</strong>
                        <p>Industrial emission cuts, EV transition incentives, PUC enforcement</p>
                    </div>
                </div>
                <div class="advisor-phase long">
                    <div class="advisor-phase-dot"></div>
                    <div>
                        <strong>Long-term (Years)</strong>
                        <p>Urban tree plantation, green cover expansion, infrastructure reform</p>
                    </div>
                </div>
            </div>
        </div>`;
}
