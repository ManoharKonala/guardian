import pandas as pd
import numpy as np
import os

# --- Configuration ---
NUM_RECORDS = 50000
START_DATE = '2025-01-01'
OUTPUT_FILE = os.path.join('src', 'baseline_transactions.csv')

def generate_baseline_data(n_records):
    """Generates a synthetic dataset of normal transactions."""
    print(f"Generating {n_records} normal transactions...")
    
    # 1. Time Series Data
    timestamps = pd.to_datetime(START_DATE) + pd.to_timedelta(np.arange(n_records), unit='min')
    
    # 2. Key Numerical Feature (Normal/Healthy distribution)
    # Simulate purchase prices with a mean of 450 and a standard deviation of 50
    purchase_price = np.random.normal(loc=450.00, scale=50.00, size=n_records)
    purchase_price = np.round(purchase_price.clip(min=10), 2) # Ensure non-negative prices
    
    # 3. Categorical/Integrity Feature
    # Create the user_id array and explicitly set its type to float64 to allow NaN values.
    # This prevents the ValueError: cannot convert float NaN to integer.
    user_id = (np.arange(n_records) % 10000 + 1000).astype(np.float64) 
    
    # Intentionally add a small, non-threatening amount of NULLs (1%)
    null_indices = np.random.choice(n_records, size=int(n_records * 0.01), replace=False)
    user_id[null_indices] = np.nan 
    
    data = pd.DataFrame({
        'timestamp': timestamps,
        'user_id': user_id,
        'purchase_price': purchase_price
    })
    
    data.to_csv(OUTPUT_FILE, index=False)
    print(f"Baseline data saved to {OUTPUT_FILE}")
    return data

if __name__ == '__main__':
    generate_baseline_data(NUM_RECORDS)