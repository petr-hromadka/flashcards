import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

def time_to_seconds(t):
    # Standard check for empty values
    if pd.isna(t):
        return np.nan
    if str(t) == "None":
        return np.nan
    
    try:
        # Splitting HH:MM:SS format
        parts = str(t).split(':')
        h = int(parts[0])
        m = int(parts[1])
        s = float(parts[2])
        return (h * 3600) + (m * 60) + s
    except:
        return np.nan

def regression(csv_file):
    # Load the data and handle spaces in the header
    df = pd.read_csv(csv_file, skipinitialspace=True)
    
    # Standardise 'None' strings into actual Python NaN values
    df = df.replace('None', np.nan)

    # Check for outcome variation
    unique_outcomes = df['remembered'].unique()
    if len(unique_outcomes) < 2:
        return None

    # Convert time columns
    df['delay_sec'] = df['delay'].apply(time_to_seconds)
    df['consolidation_sec'] = df['consolidatin'].apply(time_to_seconds)

    # Select features exactly as they appear in your card attributes
    features = ['first_repetition', 'second_repetition', 'third_repetition', 
                'delay_sec', 'consolidation_sec', 'direction']
    
    X = df[features]
    y = df['remembered']

    # THE FIX FOR MISSING DATA
    # We use the 'mean' strategy: replace None with the average of that column
    # This prevents the model from crashing when data is missing
    imputer = SimpleImputer(strategy='mean')
    X_filled = imputer.fit_transform(X)

    # Standardise the data (crucial for Logistic Regression)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_filled)

    # Fit the model
    model = LogisticRegression()
    model.fit(X_scaled, y)

    # Return the coefficients and intercept as a tuple
    coef_list = model.coef_[0].tolist()
    intercept = model.intercept_[0]
    
    return (coef_list, intercept)