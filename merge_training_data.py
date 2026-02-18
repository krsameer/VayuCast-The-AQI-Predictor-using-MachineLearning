"""
Merge real-time extreme weather data with synthetic training dataset
"""
import pandas as pd
import numpy as np
from datetime import datetime
import os

print("=" * 70)
print("🔄 MERGING REAL-TIME DATA WITH TRAINING DATASET")
print("=" * 70)

# Load existing synthetic training data
print("\n📂 Loading synthetic training data...")
synthetic_df = pd.read_csv('data/aqi_training_data.csv')
print(f"   ✓ Loaded {len(synthetic_df):,} synthetic records")
print(f"   ✓ Date range: {synthetic_df['timestamp'].min()} to {synthetic_df['timestamp'].max()}")

# Load real-time data
print("\n📂 Loading real-time extreme weather data...")
realtime_file = 'data/realtime_extreme_weather.csv'

if os.path.exists(realtime_file):
    realtime_df = pd.read_csv(realtime_file)
    print(f"   ✓ Loaded {len(realtime_df):,} real-time records")
    
    # Show season breakdown
    print("\n📊 Real-time data breakdown:")
    season_counts = realtime_df['season'].value_counts()
    for season, count in season_counts.items():
        print(f"   • {season}: {count} records")
    
    # Replicate real-time data to increase representation
    # Since we only have ~18 current samples, replicate them with slight variations
    # to represent similar conditions across different times
    print("\n🔄 Augmenting real-time data with variations...")
    
    augmented_records = []
    for _, row in realtime_df.iterrows():
        # Original record
        augmented_records.append(row.to_dict())
        
        # Create 10 variations with slight random noise
        for _ in range(10):
            varied_row = row.copy()
            
            # Add realistic variations (±10% for pollutants, ±5°C for temp, etc.)
            varied_row['aqi'] = max(15, row['aqi'] + np.random.normal(0, row['aqi'] * 0.1))
            varied_row['pm2_5'] = max(0, row['pm2_5'] + np.random.normal(0, row['pm2_5'] * 0.1))
            varied_row['pm10'] = max(0, row['pm10'] + np.random.normal(0, row['pm10'] * 0.1))
            varied_row['no2'] = max(0, row['no2'] + np.random.normal(0, row['no2'] * 0.1))
            varied_row['so2'] = max(0, row['so2'] + np.random.normal(0, row['so2'] * 0.1))
            varied_row['co'] = max(0, row['co'] + np.random.normal(0, row['co'] * 0.1))
            varied_row['o3'] = max(0, row['o3'] + np.random.normal(0, row['o3'] * 0.1))
            
            varied_row['temperature'] = row['temperature'] + np.random.normal(0, 3)
            varied_row['humidity'] = max(20, min(95, row['humidity'] + np.random.normal(0, 5)))
            varied_row['wind_speed'] = max(0, row['wind_speed'] + np.random.normal(0, 2))
            varied_row['rainfall'] = max(0, row['rainfall'] + np.random.exponential(0.1))
            
            augmented_records.append(varied_row)
    
    realtime_augmented = pd.DataFrame(augmented_records)
    print(f"   ✓ Augmented to {len(realtime_augmented):,} records")
    
    # Align column names with synthetic data
    print("\n🔧 Aligning columns...")
    
    # Ensure timestamp is datetime
    if 'timestamp' not in realtime_augmented.columns:
        realtime_augmented['timestamp'] = datetime.now()
    
    realtime_augmented['timestamp'] = pd.to_datetime(realtime_augmented['timestamp'])
    
    # Select only columns that exist in synthetic data
    common_cols = [col for col in synthetic_df.columns if col in realtime_augmented.columns]
    realtime_aligned = realtime_augmented[common_cols].copy()
    
    print(f"   ✓ Matched {len(common_cols)} common columns")
    
    # Convert timestamps to consistent format
    synthetic_df['timestamp'] = pd.to_datetime(synthetic_df['timestamp'])
    realtime_aligned['timestamp'] = pd.to_datetime(realtime_aligned['timestamp'])
    
    # Combine datasets
    print("\n🔗 Merging datasets...")
    merged_df = pd.concat([synthetic_df, realtime_aligned], ignore_index=True)
    
    # Sort by timestamp
    merged_df = merged_df.sort_values('timestamp').reset_index(drop=True)
    
    print(f"   ✓ Total records: {len(merged_df):,}")
    print(f"   ✓ Real-time contribution: {len(realtime_aligned):,} ({len(realtime_aligned)/len(merged_df)*100:.2f}%)")
    
    # Save merged dataset
    output_file = 'data/aqi_training_data_enhanced.csv'
    merged_df.to_csv(output_file, index=False)
    
    print(f"\n💾 Saved enhanced dataset to: {output_file}")
    print(f"   File size: {os.path.getsize(output_file) / (1024*1024):.1f} MB")
    
    # Statistics
    print("\n📈 Enhanced Dataset Statistics:")
    print(f"   Total records: {len(merged_df):,}")
    print(f"   Date range: {merged_df['timestamp'].min()} to {merged_df['timestamp'].max()}")
    print(f"   AQI Range: {merged_df['aqi'].min():.1f} - {merged_df['aqi'].max():.1f}")
    print(f"   Mean AQI: {merged_df['aqi'].mean():.1f}")
    print(f"   Median AQI: {merged_df['aqi'].median():.1f}")
    
    print("\n🏙️  City-wise Mean AQI:")
    city_means = merged_df.groupby('city')['aqi'].mean().sort_values(ascending=False)
    for city, mean_aqi in city_means.items():
        print(f"   {city:15s}: {mean_aqi:.1f}")
    
    # Create backup of original and update main file
    print("\n💾 Updating main training file...")
    backup_file = 'data/aqi_training_data_synthetic_only.csv'
    synthetic_df.to_csv(backup_file, index=False)
    print(f"   ✓ Backed up synthetic data to: {backup_file}")
    
    merged_df.to_csv('data/aqi_training_data.csv', index=False)
    print(f"   ✓ Updated main training file: data/aqi_training_data.csv")
    
    print("\n" + "=" * 70)
    print("✅ DATA MERGE COMPLETE!")
    print("=" * 70)
    print("\n📋 Next Steps:")
    print("   1. Run: python train_model.py")
    print("   2. Model will now learn from real-world extreme events")
    print("   3. Expected improvements:")
    print("      • Better Diwali spike predictions")
    print("      • Accurate stubble burning pollution")
    print("      • Monsoon AQI drop patterns")
    print("=" * 70)
    
else:
    print(f"\n❌ Real-time data file not found: {realtime_file}")
    print("   Please run: python collect_extreme_weather_data.py first")
