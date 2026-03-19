# 🚴 DeliveryPro — AI-Powered Parametric Insurance for Gig Workers

> Automatic income protection for Zomato, Swiggy, and Amazon delivery partners — powered by real weather data, ML models, and a 9-layer fraud detection engine.

---

## 📌 What is DeliveryPro?

DeliveryPro is a web application that provides parametric insurance to gig delivery workers in India. When heavy rain or toxic air quality stops a worker from delivering, the system automatically detects the disruption using real data and pays out compensation — no manual claim, no paperwork, no waiting.

**The core problem it solves:**
Gig workers on platforms like Zomato, Swiggy, and Amazon earn daily. When external disruptions like heavy rainfall or poor air quality hit, they lose income with zero compensation from platforms. DeliveryPro gives them a safety net.

---

## 🎯 How It Works

```
Worker signs up → pays ₹20/week premium → policy activated
        ↓
Heavy rain or bad AQI hits their district
        ↓
Worker opens dashboard → selects district and date
        ↓
AI engine checks real data from 1M+ row dataset
        ↓
Fraud detection runs 9 checks automatically
        ↓
If triggered → payout approved instantly (₹50 to ₹500)
No manual claim. No agent. No delay.
```

---

## 💸 Payout Tiers

The payout is based on estimated working hours lost — calculated from rainfall intensity using IMD (India Meteorological Department) standards.

| Working Hours Lost | Payout                  |
| ------------------ | ----------------------- |
| 8+ hours           | ₹500 — Full Day Lost    |
| 5–8 hours          | ₹300 — Most of Day Lost |
| 2–5 hours          | ₹150 — Half Day Lost    |
| Less than 2 hours  | ₹50 — Partial Loss      |
| No disruption      | ₹0 — No claim           |

**Trigger conditions:**

- Weather claim: Rainfall > 40mm in selected district
- AQI claim: AQI > 200 (Very Unhealthy) in selected district

---

## 🛡 Weekly Plans

| Plan  | Weekly Premium | Max Payout |
| ----- | -------------- | ---------- |
| Basic | ₹20            | ₹500       |
| Pro   | ₹50            | ₹1,500     |
| Elite | ₹80            | ₹3,000     |

---

## 🤖 Fraud Detection Engine

The system runs 9 automatic fraud checks on every claim:

1. **Duplicate Claim** — same date and type already filed
2. **Inactive User** — policy dormant 25+ days, first claim is max payout
3. **Hours Mismatch** — rainfall/AQI data doesn't support claimed severity
4. **Location Mismatch** — district has no historical heavy rainfall
5. **Seasonal Mismatch** — district historically dry in that month
6. **Frequency Abuse** — 4+ claims filed in 7 days
7. **Behavioral Anomaly** — 80%+ of all claims are max payout
8. **Weekend Bias** — 70%+ of claims always fall on weekends
9. **Future/Expired Date** — claiming for future or date older than 7 days

---

## 🧠 Tech Stack

| Layer       | Technology                                    |
| ----------- | --------------------------------------------- |
| Backend     | Python, Flask                                 |
| Frontend    | HTML, CSS, JavaScript, Jinja2 Templates       |
| ML Models   | scikit-learn (Random Forest)                  |
| Auth        | Firebase Authentication (Email + Google)      |
| Database    | Firebase Firestore                            |
| Weather API | OpenWeatherMap Free API (2.5)                 |
| AQI API     | AQICN API                                     |
| Data        | 1M+ row weather dataset + 1M+ row AQI dataset |

---

## 📁 Project Structure

```
DeliveryPro/
│
├── app.py                          # Main Flask application
│
├── dataset/
│   ├── india_massive_weather_dataset_1M_rows.csv
│   └── huge_district_aqi_dataset_1M.csv
│
├── models/
│   ├── aqi_model.pkl
│   ├── aqi_district_encoder.pkl
│   ├── weather_model.pkl
│   ├── weather_district_encoder.pkl
│   └── weather_condition_encoder.pkl
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── worker_register.html
│   ├── registration_success.html
│   ├── insurance.html
│   ├── payment.html
│   ├── dashboard.html
│   ├── weather.html
│   ├── weather_result.html
│   ├── aqi.html
│   ├── aqi_result.html
│   ├── about.html
│   └── contact.html
│
├── static/
│   ├── style.css
│   ├── animations.js
│   └── app.js
│
├── train_aqi_model.py
├── train_weather_model.py
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup and Installation

### Step 1 — Clone the repository

```bash
git clone https://github.com/your-username/deliverypro.git
cd deliverypro
```

### Step 2 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3 — Add your API keys

Open `app.py` and replace the placeholder keys:

```python
OPENWEATHER_KEY = "your_openweathermap_api_key"
AQICN_KEY       = "your_aqicn_api_key"
```

**Get your free API keys:**

- OpenWeatherMap: https://openweathermap.org/api (free tier)
- AQICN: https://aqicn.org/api (free token)

### Step 4 — Add your datasets

Place these two CSV files in the `dataset/` folder:

- `india_massive_weather_dataset_1M_rows.csv`
- `huge_district_aqi_dataset_1M.csv`

### Step 5 — Train the ML models

```bash
python train_aqi_model.py
python train_weather_model.py
```

This creates the `.pkl` model files in the `models/` folder.

### Step 6 — Run the app

```bash
python app.py
```

Open your browser and go to:

```
http://127.0.0.1:5000
```

---

## 🔥 Key Features

### ✅ Parametric Insurance

No manual claim process. The system checks real data automatically and approves payout if the trigger condition is met.

### ✅ ML-Based AQI Prediction

A Random Forest model trained on 1M+ AQI records predicts air quality for any district by day and month.

### ✅ Real Rainfall Data

1M+ rows of real district-level rainfall data across India. The system looks up actual recorded rainfall — not estimates.

### ✅ Intensity-Based Payout

Same rainfall mm can cause different disruptions. A thunderstorm delivering 45mm in 2 hours causes more disruption than drizzle over 12 hours. The system accounts for this using IMD intensity classification.

### ✅ Historical District Lookup

Workers can check any past date for any district to see what rainfall was recorded and what payout would have been approved.

### ✅ Live Weather Check

Using OpenWeatherMap Free API, workers can check current weather conditions for any Indian city in real time.

### ✅ Firebase Authentication

Secure sign-up and sign-in with email/password or Google. Worker profile auto-filled on insurance form.

### ✅ AI Risk Profile

Dashboard shows each worker's behavioral risk profile — total claims, weekly frequency, and risk level (LOW / MEDIUM / HIGH).

### ✅ Dark Glassmorphism UI

Professional dark UI with glass card design, particle animations, floating weather icons, and smooth scroll reveals.

---

## 📊 Data Sources

| Dataset               | Size     | Coverage                                                  |
| --------------------- | -------- | --------------------------------------------------------- |
| India Weather Dataset | 1M+ rows | District-level rainfall, temperature, humidity, condition |
| India AQI Dataset     | 1M+ rows | District-level air quality index across India             |

---

## 🌧 Rainfall Intensity Logic

The system uses IMD (India Meteorological Department) classification to estimate hours of disruption from daily rainfall:

| Condition Type | Estimated Duration | Intensity Calculation |
| -------------- | ------------------ | --------------------- |
| Thunderstorm   | 2 hours            | rainfall ÷ 2          |
| Heavy Rain     | 5 hours            | rainfall ÷ 5          |
| Moderate Rain  | 8 hours            | rainfall ÷ 8          |
| Drizzle        | 12 hours           | rainfall ÷ 12         |

If intensity exceeds 35mm/hr → flash flood → full day disruption → ₹500
If intensity exceeds 15mm/hr → heavy burst → most of day → ₹300

---

## 🚀 Supported Platforms

- 🍕 Zomato — food delivery partners
- 🛵 Swiggy and Blinkit — delivery partners
- 📦 Amazon Flex — delivery agents

---

## 🔐 Firebase Configuration

The app uses Firebase for authentication and Firestore for worker profile storage. To set up your own Firebase project:

1. Go to https://console.firebase.google.com
2. Create a new project
3. Enable Email/Password and Google authentication
4. Create a Firestore database
5. Replace the Firebase config in `login.html` and `base.html` with your own config

---

## 📱 Pages

| Route              | Page                 |
| ------------------ | -------------------- |
| `/`                | Redirects to login   |
| `/login`           | Sign in / Sign up    |
| `/main`            | Home page            |
| `/worker_register` | Worker registration  |
| `/insurance`       | Buy insurance policy |
| `/payment/<id>`    | Payment page         |
| `/dashboard/<id>`  | Worker dashboard     |
| `/weather`         | Weather lookup       |
| `/aqi`             | AQI prediction       |
| `/about`           | About page           |
| `/contact`         | Contact page         |

---

## 🧪 API Endpoints

| Endpoint                     | Method | Description                                     |
| ---------------------------- | ------ | ----------------------------------------------- |
| `/check_trigger/<policy_id>` | POST   | Run fraud detection + parametric trigger check  |
| `/api/live_check/<city>`     | GET    | Live weather check using OpenWeatherMap         |
| `/api/live_aqi/<city>`       | GET    | Live AQI check using AQICN                      |
| `/api/historical_weather`    | POST   | Historical district weather lookup from dataset |

---

## 📦 Requirements

```
flask
pandas
numpy
scikit-learn
joblib
requests
python-dotenv
```

---

## 💡 Future Improvements

- Replace in-memory storage with PostgreSQL or SQLite database
- Add Razorpay real payment integration
- Add SMS notification via Fast2SMS after payout
- Add background auto-trigger thread that checks all active policies hourly
- Build React frontend for better real-time experience
- Add PWA support so workers can install it on their phones

---

## 👨‍💻 Built By

**Ritesh Kumar**
Built for hackathon — AI-powered parametric insurance for India's gig economy workers.

---

## 📄 License

This project is open source and available under the MIT License.

---

## ⭐ Show Your Support

If you found this project useful, please give it a star on GitHub. It helps others find the project too.
