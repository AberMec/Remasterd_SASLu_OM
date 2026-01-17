import joblib
import numpy as np

# Load trained artifacts ONCE
model = joblib.load('AI/price_model.joblib')
encoder = joblib.load('AI/encoder.joblib')

def predict_price(
    area,
    bedrooms,
    bathrooms,
    location,
    property_type,

    # Apartment
    apartment_floors=None,
    apartment_elevators=None,
    apartment_services_distance=None,

    # Villa
    villa_floors=None,
    villa_services_distance=None,

    # Townhouse
    townhouse_floors=None,
    townhouse_services_distance=None,

    # Commercial
    commercial_floor_number=None,
    commercial_internet_speed=None
):
    """
    Predict property price based on unified real estate dataset
    """

    # ---------- NUMERIC FEATURES ----------
    numeric_features = [
        float(area),
        int(bedrooms),
        int(bathrooms),

        apartment_floors or 0,
        apartment_elevators or 0,
        apartment_services_distance or 0,

        villa_floors or 0,
        villa_services_distance or 0,

        townhouse_floors or 0,
        townhouse_services_distance or 0,

        commercial_floor_number or 0,
        commercial_internet_speed or 0,
    ]

    # ---------- CATEGORICAL FEATURES ----------
    X_cat = encoder.transform([[location, property_type]])

    # ---------- FINAL FEATURE VECTOR ----------
    X = np.hstack([numeric_features, X_cat[0]])

    # ---------- PREDICTION ----------
    pred = model.predict([X])[0]

    # Round to nearest 1,000 OMR
    return int(round(pred, -3))
