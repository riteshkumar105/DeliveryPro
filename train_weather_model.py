import pandas as pd
import joblib
import os

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier

os.makedirs("models", exist_ok=True)

# load dataset
df = pd.read_csv("dataset/india_massive_weather_dataset_1M_rows.csv")

# convert date
df["date"] = pd.to_datetime(df["date"])

df["day"] = df["date"].dt.day
df["month"] = df["date"].dt.month

# encode district
district_encoder = LabelEncoder()
df["district"] = district_encoder.fit_transform(df["district"])

# encode weather condition
condition_encoder = LabelEncoder()
df["condition"] = condition_encoder.fit_transform(df["condition"])

# features
X = df[
    [
        "day",
        "month",
        "district",
        "temperature_c",
        "humidity",
        "rainfall_mm",
    ]
]

# target
y = df["condition"]

X_train,X_test,y_train,y_test = train_test_split(
    X,y,test_size=0.2,random_state=42
)

model = RandomForestClassifier(n_estimators=200)

model.fit(X_train,y_train)

joblib.dump(model,"models/weather_model.pkl")
joblib.dump(district_encoder,"models/weather_district_encoder.pkl")
joblib.dump(condition_encoder,"models/weather_condition_encoder.pkl")

print("Weather model trained successfully")
