import pandas as pd
import joblib
import os

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestRegressor

os.makedirs("models", exist_ok=True)

df = pd.read_csv("dataset/huge_district_aqi_dataset_1M.csv")

df["date"] = pd.to_datetime(df["date"])

df["day"] = df["date"].dt.day
df["month"] = df["date"].dt.month

encoder = LabelEncoder()
df["district"] = encoder.fit_transform(df["district"])

X = df[["day","month","district"]]
y = df["aqi"]

X_train,X_test,y_train,y_test = train_test_split(
    X,y,test_size=0.2,random_state=42
)

model = RandomForestRegressor(n_estimators=200)

model.fit(X_train,y_train)

joblib.dump(model,"models/aqi_model.pkl")
joblib.dump(encoder,"models/aqi_district_encoder.pkl")

print("AQI model trained")
