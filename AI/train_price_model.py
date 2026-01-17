import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import OneHotEncoder
import joblib

# ---------------- LOAD DATA ----------------
df = pd.read_csv('AI/main_real_estate_dataset.csv')

# ---------------- NUMERIC FEATURES ----------------
numeric_features = [
    'area',
    'bedrooms',
    'bathrooms',

    # Apartment
    'apartment_floors',
    'apartment_elevators',
    'apartment_services_distance',

    # Villa
    'villa_floors',
    'villa_services_distance',

    # Townhouse
    'townhouse_floors',
    'townhouse_services_distance',

    # Commercial
    'commercial_floor_number',
    'commercial_internet_speed'
]

# Replace NaN with 0 (CRITICAL)
df[numeric_features] = df[numeric_features].fillna(0)

X_num = df[numeric_features].values

# ---------------- CATEGORICAL FEATURES ----------------
cat_features = ['location', 'property_type']

encoder = OneHotEncoder(
    sparse_output=False,
    handle_unknown='ignore'
)

X_cat = encoder.fit_transform(df[cat_features])

# ---------------- FINAL FEATURE MATRIX ----------------
X = np.hstack([X_num, X_cat])

# ---------------- TARGET ----------------
y = df['price'].values

# ---------------- TRAIN MODEL ----------------
model = LinearRegression()
model.fit(X, y)

# ---------------- SAVE ARTIFACTS ----------------
joblib.dump(model, 'AI/price_model.joblib')
joblib.dump(encoder, 'AI/encoder.joblib')

print("✅ Model trained on unified dataset and saved successfully")
print(f"Features used: {X.shape[1]}")
