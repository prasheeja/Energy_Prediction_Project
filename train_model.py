import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
import joblib

# ---------------- LOAD DATASET ----------------
data = pd.read_csv("dataset/AI_Energy_Appliance_Weather_3000_FINAL.csv")
print("Dataset loaded successfully ✅")

# ---------------- DATE & TIME FEATURES ----------------
data['datetime'] = pd.to_datetime(data['date'] + " " + data['time'])
data['hour'] = data['datetime'].dt.hour
data['day'] = data['datetime'].dt.day
data['month'] = data['datetime'].dt.month
data['weekday'] = data['datetime'].dt.weekday

# ---------------- ENCODE APPLIANCE ----------------
le = LabelEncoder()
data['appliance_encoded'] = le.fit_transform(data['appliance'])

# ---------------- FEATURES & TARGET ----------------
# ❌ REMOVED temperature & humidity (user does not enter them)
X = data[
    [
        'appliance_encoded',
        'appliance_star_rating',
        'usage_hours',
        'hour',
        'day',
        'month',
        'weekday'
    ]
]

y = data['energy_units_kwh']

# ---------------- TRAIN TEST SPLIT ----------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# ---------------- XGBOOST MODEL ----------------
model = XGBRegressor(
    n_estimators=200,
    learning_rate=0.1,
    max_depth=6,
    random_state=42
)

# ---------------- TRAIN MODEL ----------------
model.fit(X_train, y_train)

# ---------------- PREDICT ----------------
y_pred = model.predict(X_test)

# ---------------- EVALUATION ----------------
mae = mean_absolute_error(y_test, y_pred)
rmse = np.sqrt(mean_squared_error(y_test, y_pred))
r2 = r2_score(y_test, y_pred)

print("\nModel training completed ✅")
print(f"MAE: {mae:.3f}")
print(f"RMSE: {rmse:.3f}")
print(f"R² Score: {r2:.3f}")

# ---------------- SAVE FILES ----------------
joblib.dump(model, "model/energy_xgboost_model.pkl")
joblib.dump(le, "model/appliance_encoder.pkl")
joblib.dump(r2, "model/model_accuracy.pkl")

print("\nModel, encoder and accuracy saved successfully ✅")
