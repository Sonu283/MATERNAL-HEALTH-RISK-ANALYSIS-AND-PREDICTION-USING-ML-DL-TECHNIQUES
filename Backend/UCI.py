
# # api.py
# import joblib
# import pandas as pd
# from fastapi import FastAPI, HTTPException
# from pydantic import BaseModel
# from fastapi.middleware.cors import CORSMiddleware

# # ----------------------------
# # Load Model + Preprocessor
# # ----------------------------
# model = joblib.load("models/random_forest_model.pkl")   # Your trained RandomForest/XGB/etc
# label_encoder = joblib.load("models/label_encoder.pkl")  # The LabelEncoder used in training
# expected_features = joblib.load("models/feature_names.pkl")  # List of features in correct order

# # ----------------------------
# # FastAPI Init
# # ----------------------------
# app = FastAPI()

# # CORS (optional)
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # ----------------------------
# # Input Schema
# # ----------------------------
# class HealthData(BaseModel):
#     Age: float
#     SystolicBP: float
#     DiastolicBP: float
#     BS: float
#     BodyTemp: float
#     HeartRate: float


# # ----------------------------
# # Predict Endpoint
# # ----------------------------
# @app.post("/RISK-predict")
# def predict(data: HealthData):
#     try:
#         # Convert input to DataFrame
#         input_dict = data.dict()
#         df = pd.DataFrame([input_dict])

#         # Reorder columns to match training
#         df = df[expected_features]

#         # Run prediction
#         prediction_encoded = model.predict(df)[0]

#         # Decode label safely
#         try:
#             prediction = label_encoder.inverse_transform([prediction_encoded])[0]
#         except ValueError:
#             # If unseen label appears → handle gracefully
#             prediction = "unknown"

#         return {"prediction": prediction}

#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# api.py
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

# ----------------------------
# Load Model + Preprocessor
# ----------------------------
model = joblib.load("models/random_forest_model.pkl")
label_encoder = joblib.load("models/label_encoder.pkl")
expected_features = joblib.load("models/feature_names.pkl")

# ----------------------------
# FastAPI Init
# ----------------------------
app = FastAPI(title="Maternal Health Risk API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# Input Schema
# ----------------------------
class HealthData(BaseModel):
    Age: float
    SystolicBP: float
    DiastolicBP: float
    BS: float
    BodyTemp: float
    HeartRate: float

# ----------------------------
# Predict Endpoint
# ----------------------------
@app.post("/RISK-predict")
def predict(data: HealthData):
    try:
        input_dict = data.dict()
        df = pd.DataFrame([input_dict])

        # Reorder columns as trained
        df = df[expected_features]

        # Run prediction
        prediction_encoded = model.predict(df)[0]

        # Decode back to label
        try:
            prediction = label_encoder.inverse_transform([prediction_encoded])[0]
        except ValueError:
            prediction = "unknown"

        return {"prediction": prediction}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
