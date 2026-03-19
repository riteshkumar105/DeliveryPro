from flask import Flask, render_template, request, redirect, url_for, jsonify
import pandas as pd
import joblib
from datetime import datetime, date
import random
import requests

app = Flask(__name__)

# ── Load Datasets ─────────────────────────────────────────────
weather_df = pd.read_csv("dataset/india_massive_weather_dataset_1M_rows.csv")
aqi_df     = pd.read_csv("dataset/huge_district_aqi_dataset_1M.csv")

weather_districts = sorted(weather_df["district"].unique())
aqi_districts     = sorted(aqi_df["district"].unique())

# ── Load Models ───────────────────────────────────────────────
aqi_model   = joblib.load("models/aqi_model.pkl")
aqi_encoder = joblib.load("models/aqi_district_encoder.pkl")

# ── API Keys ──────────────────────────────────────────────────
OPENWEATHER_KEY = "3ee1c2fd01173f687f9d1fa49f30f98d"
AQICN_KEY       = "your_aqicn_key_here"

# ── In-Memory Storage ─────────────────────────────────────────
registered_workers = {}
active_policies    = {}
claims_log         = []
fraud_log          = []

# ── City Coordinates ──────────────────────────────────────────
CITY_COORDS = {
    "mumbai":             {"lat": 19.0760, "lon": 72.8777},
    "delhi":              {"lat": 28.7041, "lon": 77.1025},
    "chennai":            {"lat": 13.0827, "lon": 80.2707},
    "kolkata":            {"lat": 22.5726, "lon": 88.3639},
    "bangalore":          {"lat": 12.9716, "lon": 77.5946},
    "hyderabad":          {"lat": 17.3850, "lon": 78.4867},
    "pune":               {"lat": 18.5204, "lon": 73.8567},
    "ahmedabad":          {"lat": 23.0225, "lon": 72.5714},
    "jaipur":             {"lat": 26.9124, "lon": 75.7873},
    "lucknow":            {"lat": 26.8467, "lon": 80.9462},
    "bhopal":             {"lat": 23.2599, "lon": 77.4126},
    "patna":              {"lat": 25.5941, "lon": 85.1376},
    "guwahati":           {"lat": 26.1445, "lon": 91.7362},
    "bhubaneswar":        {"lat": 20.2961, "lon": 85.8245},
    "kochi":              {"lat": 9.9312,  "lon": 76.2673},
    "agra":               {"lat": 27.1767, "lon": 78.0081},
    "surat":              {"lat": 21.1702, "lon": 72.8311},
    "nagpur":             {"lat": 21.1458, "lon": 79.0882},
    "indore":             {"lat": 22.7196, "lon": 75.8577},
    "coimbatore":         {"lat": 11.0168, "lon": 76.9558},
    "visakhapatnam":      {"lat": 17.6868, "lon": 83.2185},
    "vadodara":           {"lat": 22.3072, "lon": 73.1812},
    "thiruvananthapuram": {"lat": 8.5241,  "lon": 76.9366},
    "chandigarh":         {"lat": 30.7333, "lon": 76.7794},
    "ranchi":             {"lat": 23.3441, "lon": 85.3096},
}


# ═══════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════

def get_aqi_category(aqi_val):
    if aqi_val <= 50:    return "aqi-good",               "Good"
    elif aqi_val <= 100: return "aqi-moderate",            "Moderate"
    elif aqi_val <= 150: return "aqi-unhealthy-sensitive", "Unhealthy for Sensitive Groups"
    elif aqi_val <= 200: return "aqi-unhealthy",           "Unhealthy"
    elif aqi_val <= 300: return "aqi-very-unhealthy",      "Very Unhealthy"
    else:                return "aqi-hazardous",           "Hazardous"


def get_coords(city):
    city_lower = city.lower().strip()
    if city_lower in CITY_COORDS:
        return CITY_COORDS[city_lower]["lat"], CITY_COORDS[city_lower]["lon"]
    try:
        url  = f"https://api.openweathermap.org/geo/1.0/direct?q={city},IN&limit=1&appid={OPENWEATHER_KEY}"
        r    = requests.get(url, timeout=5)
        data = r.json()
        if data and len(data) > 0:
            return data[0]["lat"], data[0]["lon"]
    except:
        pass
    return None, None


def get_onecall_weather(city):
    """
    Uses OpenWeatherMap FREE APIs (no subscription needed):
    - /data/2.5/weather  → current rainfall right now
    - /data/2.5/forecast → 3-hour blocks for 5 days
    """
    lat, lon = get_coords(city)
    if not lat or not lon:
        return None, f"City '{city}' not found. Try: Mumbai, Delhi, Chennai, Kolkata"

    try:
        # ── API 1: Current weather ────────────────────────────
        current_url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?lat={lat}&lon={lon}"
            f"&units=metric"
            f"&appid={OPENWEATHER_KEY}"
        )
        cr   = requests.get(current_url, timeout=10)
        curr = cr.json()

        if curr.get("cod") != 200:
            return None, f"API error: {curr.get('message', 'Unknown error')}"

        rainfall_1hr = curr.get("rain", {}).get("1h", 0)
        current_cond = curr["weather"][0]["main"]
        current_desc = curr["weather"][0]["description"]
        temperature  = curr["main"]["temp"]
        humidity     = curr["main"]["humidity"]

        # ── API 2: 5-day forecast (3hr blocks) ───────────────
        forecast_url = (
            f"https://api.openweathermap.org/data/2.5/forecast"
            f"?lat={lat}&lon={lon}"
            f"&units=metric"
            f"&appid={OPENWEATHER_KEY}"
        )
        fr       = requests.get(forecast_url, timeout=10)
        forecast = fr.json()

        if str(forecast.get("cod")) != "200":
            return None, f"Forecast error: {forecast.get('message', 'Unknown')}"

        # ── Process today's forecast ──────────────────────────
        today         = date.today().strftime("%Y-%m-%d")
        rain_hours    = 0
        total_rain    = 0
        max_intensity = 0
        hourly_detail = []

        for item in forecast["list"]:
            dt_txt  = item["dt_txt"]
            rain_mm = item.get("rain", {}).get("3h", 0)
            cond    = item["weather"][0]["main"]
            temp    = item["main"]["temp"]

            # Hour display label
            try:
                hour_int  = int(dt_txt[11:13])
                ampm      = "AM" if hour_int < 12 else "PM"
                hour_disp = f"{hour_int if hour_int <= 12 else hour_int - 12} {ampm}"
            except:
                hour_disp = dt_txt[11:16]

            if dt_txt.startswith(today):
                if rain_mm > 0 or "Rain" in cond or "Thunder" in cond:
                    rain_hours       += 3
                    total_rain       += rain_mm
                    intensity_per_hr  = rain_mm / 3
                    max_intensity     = max(max_intensity, intensity_per_hr)

                hourly_detail.append({
                    "time":      hour_disp,
                    "rain_mm":   round(rain_mm, 2),
                    "condition": cond,
                    "temp":      round(temp, 1)
                })

        # Include current 1hr rainfall
        if rainfall_1hr > 0:
            total_rain    += rainfall_1hr
            max_intensity  = max(max_intensity, rainfall_1hr)

        # ── Disruption calculation ────────────────────────────
        disruption_hours  = 0
        disruption_reason = ""

        if max_intensity >= 35:
            disruption_hours  = 9
            disruption_reason = f"Flash flood level — {max_intensity:.1f}mm/hr peak intensity. Roads flooded for full day."
        elif max_intensity >= 15:
            disruption_hours  = max(6.5, rain_hours)
            disruption_reason = f"Heavy rain burst — {max_intensity:.1f}mm/hr peak. Workers cannot go out."
        elif max_intensity >= 7.5:
            disruption_hours  = rain_hours
            disruption_reason = f"Sustained heavy rain — {rain_hours} hours of disruption expected."
        elif total_rain > 40:
            disruption_hours  = rain_hours * 0.6
            disruption_reason = f"Prolonged rain — {total_rain:.1f}mm total over {rain_hours} hours."
        elif max_intensity > 0 and total_rain <= 40:
            disruption_hours  = 0
            disruption_reason = f"Light rain only — {total_rain:.1f}mm total. Below 40mm trigger threshold."
        else:
            disruption_hours  = 0
            disruption_reason = "No rain detected today. Clear to work."

        triggered = total_rain > 40 or max_intensity >= 15

        if not triggered:
            payout = 0;   hours_label = "No loss";   hours_desc = "No disruption"
        elif disruption_hours >= 8:
            payout = 500; hours_label = "8+ hours";  hours_desc = "Full Day Lost"
        elif disruption_hours >= 5:
            payout = 300; hours_label = "5–8 hours"; hours_desc = "Most of Day Lost"
        elif disruption_hours >= 2:
            payout = 150; hours_label = "2–5 hours"; hours_desc = "Half Day Lost"
        elif disruption_hours > 0:
            payout = 50;  hours_label = "<2 hours";  hours_desc = "Partial Loss"
        else:
            payout = 0;   hours_label = "No loss";   hours_desc = "No disruption"

        return {
            "city":              city,
            "lat":               lat,
            "lon":               lon,
            "current_rainfall":  round(rainfall_1hr, 2),
            "total_rain_24hr":   round(total_rain, 2),
            "rain_hours":        rain_hours,
            "max_intensity":     round(max_intensity, 2),
            "current_condition": current_cond,
            "description":       current_desc,
            "temperature":       round(temperature, 1),
            "humidity":          humidity,
            "disruption_hours":  round(disruption_hours, 1),
            "disruption_reason": disruption_reason,
            "triggered":         triggered,
            "payout":            payout,
            "hours_label":       hours_label,
            "hours_desc":        hours_desc,
            "hourly_detail":     hourly_detail[:8],
            "source":            "OpenWeatherMap Free API (2.5)"
        }, None

    except requests.exceptions.Timeout:
        return None, "Request timed out. Check internet connection."
    except Exception as e:
        return None, f"Error: {str(e)}"


def get_live_aqi(city):
    url = f"https://api.waqi.info/feed/{city}/?token={AQICN_KEY}"
    try:
        r    = requests.get(url, timeout=5)
        data = r.json()
        if data["status"] == "ok":
            return {
                "city":    city,
                "aqi":     data["data"]["aqi"],
                "station": data["data"]["city"]["name"],
                "source":  "AQICN Live API"
            }, None
        return None, "AQI data not available for this city."
    except Exception as e:
        return None, f"AQI error: {str(e)}"


def estimate_intensity(rainfall_mm, condition):
    condition_lower = condition.lower() if condition else ""
    if "thunder" in condition_lower or "storm" in condition_lower:
        duration_hours = 2
    elif "heavy" in condition_lower:
        duration_hours = 5
    elif "moderate" in condition_lower or "rain" in condition_lower:
        duration_hours = 8
    elif "drizzle" in condition_lower:
        duration_hours = 12
    else:
        duration_hours = 6
    intensity = rainfall_mm / duration_hours if duration_hours > 0 else 0
    return intensity, duration_hours


def calculate_payout_by_hours(rainfall, aqi_val, claim_type, condition=""):
    """
    Trigger condition:
    - Weather: rainfall > 40mm only
    - AQI:     AQI > 200 only

    Uses intensity (mm/hour) to estimate hours lost.
    """
    hours_lost = 0

    if claim_type == "weather":
        if rainfall <= 40:
            hours_lost = 0
        else:
            intensity, rain_duration = estimate_intensity(rainfall, condition)
            if intensity >= 35:
                hours_lost = 9
            elif intensity >= 15:
                hours_lost = 6.5
            elif intensity >= 7.5:
                hours_lost = min(rain_duration, 5)
            elif intensity >= 2.5:
                hours_lost = min(rain_duration * 0.5, 3)
            else:
                hours_lost = min(10, (rainfall - 40) / 10 * 1.5)

    elif claim_type == "aqi":
        if aqi_val <= 200:
            hours_lost = 0
        else:
            hours_lost = min(10, (aqi_val - 200) / 50 * 1.5)

    if hours_lost >= 8:
        return 500, round(hours_lost, 1), "8+ hours",  "Full Day Lost"
    elif hours_lost >= 5:
        return 300, round(hours_lost, 1), "5–8 hours", "Most of Day Lost"
    elif hours_lost >= 2:
        return 150, round(hours_lost, 1), "2–5 hours", "Half Day Lost"
    elif hours_lost > 0:
        return 50,  round(hours_lost, 1), "<2 hours",  "Partial Loss"
    else:
        return 0,   0,                    "No loss",   "No disruption"


def get_worker_risk_profile(policy_id):
    worker_claims = [c for c in claims_log if c["policy_id"] == policy_id]
    if not worker_claims:
        return {
            "total_claims": 0, "total_payout": 0, "claim_frequency": 0,
            "always_max_payout": False, "weekend_bias": False,
            "same_district_bias": False, "risk_score": 0, "risk_level": "LOW"
        }

    total_claims      = len(worker_claims)
    total_payout      = sum(c["payout"] for c in worker_claims)
    max_payout_claims = sum(1 for c in worker_claims if c["payout"] == 500)
    always_max        = (max_payout_claims / total_claims) > 0.8 if total_claims > 3 else False

    weekend_claims = 0
    for c in worker_claims:
        try:
            if datetime.strptime(c["date"], "%Y-%m-%d").weekday() >= 5:
                weekend_claims += 1
        except:
            pass
    weekend_bias = (weekend_claims / total_claims) > 0.7 if total_claims > 3 else False

    districts            = [c["district"] for c in worker_claims]
    most_common_district = max(set(districts), key=districts.count) if districts else ""
    same_district_bias   = (districts.count(most_common_district) / len(districts)) == 1.0 if len(districts) > 5 else False

    today           = date.today()
    claim_frequency = 0
    for c in worker_claims:
        try:
            if (today - datetime.strptime(c["date"], "%Y-%m-%d").date()).days <= 7:
                claim_frequency += 1
        except:
            pass

    risk_score = 0
    if always_max:           risk_score += 30
    if weekend_bias:         risk_score += 20
    if claim_frequency >= 3: risk_score += 30
    if same_district_bias:   risk_score += 10
    if total_claims > 10:    risk_score += 10

    risk_level = "HIGH" if risk_score >= 60 else "MEDIUM" if risk_score >= 30 else "LOW"

    return {
        "total_claims": total_claims, "total_payout": total_payout,
        "claim_frequency": claim_frequency, "always_max_payout": always_max,
        "weekend_bias": weekend_bias, "same_district_bias": same_district_bias,
        "risk_score": risk_score, "risk_level": risk_level
    }


def detect_fraud(policy_id, claim_type, district, check_date, rainfall, aqi_val, hours_lost):
    worker_claims = [c for c in claims_log if c["policy_id"] == policy_id]
    profile       = get_worker_risk_profile(policy_id)

    # CHECK 1: Duplicate
    if any(c["date"] == check_date and c["claim_type"] == claim_type for c in worker_claims):
        return True, "Duplicate claim — already filed for this date and type.", "DUPLICATE", "HIGH"

    # CHECK 2: Inactive user claiming max payout
    policy = active_policies.get(policy_id, {})
    if policy:
        try:
            days_since = (date.today() - datetime.strptime(
                policy["purchased_on"], "%Y-%m-%d").date()).days
            if days_since > 25 and len(worker_claims) == 0 and hours_lost >= 8:
                return True, "Suspicious — policy inactive 25+ days, first claim is maximum payout.", "INACTIVE_MAX", "HIGH"
        except:
            pass

    # CHECK 3: Hours mismatch
    if claim_type == "weather":
        if rainfall < 45 and hours_lost >= 8:
            return True, f"Hours mismatch — {rainfall:.1f}mm insufficient for 8+ hours disruption.", "HOURS_MISMATCH", "HIGH"
        if rainfall < 50 and hours_lost >= 6:
            return True, f"Hours mismatch — {rainfall:.1f}mm does not justify {hours_lost:.0f} hours.", "HOURS_MISMATCH", "MEDIUM"
    elif claim_type == "aqi":
        if aqi_val < 220 and hours_lost >= 8:
            return True, f"Hours mismatch — AQI {aqi_val} insufficient for 8+ hours disruption.", "HOURS_MISMATCH", "HIGH"
        if aqi_val < 250 and hours_lost >= 6:
            return True, f"Hours mismatch — AQI {aqi_val} does not justify {hours_lost:.0f} hours.", "HOURS_MISMATCH", "MEDIUM"

    # CHECK 4: Location mismatch
    if claim_type == "weather":
        district_history = weather_df[
            (weather_df["district"] == district) &
            (weather_df["rainfall_mm"] > 40)
        ]
        if len(district_history) == 0:
            return True, f"Location mismatch — {district} has no recorded heavy rainfall in historical data.", "LOCATION_MISMATCH", "HIGH"
        try:
            claim_month     = datetime.strptime(check_date, "%Y-%m-%d").month
            monthly_history = weather_df[
                (weather_df["district"] == district) &
                (weather_df["rainfall_mm"] > 40) &
                (weather_df["date"].str[5:7] == f"{claim_month:02d}")
            ]
            if len(monthly_history) == 0:
                return True, f"Seasonal mismatch — {district} has no heavy rainfall in this month historically.", "SEASONAL_MISMATCH", "MEDIUM"
        except:
            pass

    # CHECK 5: Frequency abuse
    if profile["claim_frequency"] >= 4:
        return True, f"Frequency abuse — {profile['claim_frequency']} claims in 7 days. Max allowed is 3.", "FREQUENCY_ABUSE", "HIGH"

    # CHECK 6: Behavioral anomaly
    if profile["always_max_payout"] and profile["total_claims"] > 5:
        return True, "Behavioral anomaly — 80%+ claims are maximum payout. Statistically unlikely.", "BEHAVIORAL_ANOMALY", "HIGH"

    # CHECK 7: Weekend bias
    if profile["weekend_bias"] and profile["total_claims"] > 5:
        try:
            if datetime.strptime(check_date, "%Y-%m-%d").weekday() >= 5:
                return True, "Behavioral anomaly — 70%+ claims on weekends. Pattern is suspicious.", "WEEKEND_BIAS", "MEDIUM"
        except:
            pass

    # CHECK 8: Future date
    try:
        if datetime.strptime(check_date, "%Y-%m-%d").date() > date.today():
            return True, "Invalid — cannot file claim for a future date.", "FUTURE_DATE", "HIGH"
    except:
        pass

    # CHECK 9: Expired claim
    try:
        days_ago = (date.today() - datetime.strptime(check_date, "%Y-%m-%d").date()).days
        if days_ago > 7:
            return True, f"Claim expired — must file within 7 days. This date was {days_ago} days ago.", "EXPIRED_CLAIM", "HIGH"
    except:
        pass

    return False, None, None, profile["risk_level"]


# ═══════════════════════════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════════════════════════

@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/main")
def main():
    return render_template("index.html")

@app.route("/login")
def login():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login_post():
    return redirect(url_for("main"))

@app.route("/register_auth", methods=["POST"])
def register_auth():
    return redirect(url_for("worker_register"))

@app.route("/worker_register")
def worker_register():
    return render_template("worker_register.html")

@app.route("/worker_register", methods=["POST"])
def worker_register_post():
    name      = request.form.get("full_name", "")
    worker_id = "WRK" + str(random.randint(10000, 99999))
    registered_workers[worker_id] = {
        "name":          name,
        "phone":         request.form.get("phone", ""),
        "city":          request.form.get("city", ""),
        "platform":      request.form.get("platform", "zomato"),
        "vehicle":       request.form.get("vehicle_type", "bike"),
        "registered_on": str(date.today())
    }
    return render_template("registration_success.html", name=name, worker_id=worker_id)


@app.route("/insurance")
def insurance():
    return render_template("insurance.html",
        weather_districts=weather_districts,
        aqi_districts=aqi_districts)

@app.route("/buy_policy", methods=["POST"])
def buy_policy():
    worker_name = request.form.get("worker_name", "")
    platform    = request.form.get("platform", "zomato")
    plan        = request.form.get("plan", "basic")
    plan_details = {
        "basic": {"premium": 20,  "max_payout": 500,  "label": "Basic"},
        "pro":   {"premium": 50,  "max_payout": 1500, "label": "Pro"},
        "elite": {"premium": 80,  "max_payout": 3000, "label": "Elite"},
    }
    chosen    = plan_details.get(plan, plan_details["basic"])
    policy_id = "POL" + str(random.randint(100000, 999999))
    active_policies[policy_id] = {
        "worker_name":    worker_name,
        "plan":           plan,
        "platform":       platform,
        "premium":        chosen["premium"],
        "max_payout":     chosen["max_payout"],
        "label":          chosen["label"],
        "purchased_on":   str(date.today()),
        "status":         "active",
        "total_claimed":  0,
        "payment_status": "pending"
    }
    return redirect(url_for("payment", policy_id=policy_id))


@app.route("/payment/<policy_id>")
def payment(policy_id):
    policy = active_policies.get(policy_id)
    if not policy:
        return redirect(url_for("insurance"))
    return render_template("payment.html", policy=policy, policy_id=policy_id)

@app.route("/payment_success/<policy_id>", methods=["POST"])
def payment_success(policy_id):
    policy = active_policies.get(policy_id)
    if not policy:
        return redirect(url_for("insurance"))
    active_policies[policy_id]["payment_status"] = "paid"
    active_policies[policy_id]["payment_method"] = request.form.get("payment_method", "upi")
    active_policies[policy_id]["paid_on"]        = str(date.today())
    return redirect(url_for("dashboard", policy_id=policy_id))


@app.route("/dashboard/<policy_id>")
def dashboard(policy_id):
    policy = active_policies.get(policy_id)
    if not policy:
        return redirect(url_for("insurance"))
    worker_claims = [c for c in claims_log if c["policy_id"] == policy_id]
    risk_profile  = get_worker_risk_profile(policy_id)
    return render_template("dashboard.html",
        policy=policy,
        policy_id=policy_id,
        claims=worker_claims,
        risk_profile=risk_profile,
        weather_districts=weather_districts,
        aqi_districts=aqi_districts)


@app.route("/check_trigger/<policy_id>", methods=["POST"])
def check_trigger(policy_id):
    policy = active_policies.get(policy_id)
    if not policy:
        return jsonify({"error": "Policy not found"}), 404

    check_date   = request.form.get("date", str(date.today()))
    claim_type   = request.form.get("claim_type", "weather")
    district_sel = request.form.get("district_selected", "")

    triggers     = []
    total_payout = 0
    rainfall     = 0
    aqi_val      = 0
    hours_lost   = 0
    hours_label  = ""
    hours_desc   = ""
    condition    = ""
    payout       = 0

    if claim_type == "weather":
        weather_data = weather_df[
            (weather_df["date"] == check_date) &
            (weather_df["district"] == district_sel)
        ]
        if len(weather_data) == 0:
            return jsonify({
                "triggered": False, "rainfall": 0, "aqi": 0,
                "date": check_date, "district": district_sel,
                "message": f"No weather data found for {district_sel} on {check_date}. Try a different date."
            })
        row       = weather_data.iloc[0]
        rainfall  = float(row["rainfall_mm"])
        condition = str(row.get("condition", ""))
        payout, hours_lost, hours_label, hours_desc = calculate_payout_by_hours(
            rainfall, 0, "weather", condition)

    elif claim_type == "aqi":
        try:
            d                = datetime.strptime(check_date, "%Y-%m-%d")
            district_encoded = aqi_encoder.transform([district_sel])[0]
            aqi_val          = int(aqi_model.predict([[d.day, d.month, district_encoded]])[0])
            payout, hours_lost, hours_label, hours_desc = calculate_payout_by_hours(
                0, aqi_val, "aqi")
        except Exception as e:
            return jsonify({"error": f"AQI prediction failed: {str(e)}"}), 500

    is_fraud, fraud_reason, fraud_code, risk_level = detect_fraud(
        policy_id, claim_type, district_sel,
        check_date, rainfall, aqi_val, hours_lost)

    if is_fraud:
        fraud_log.append({
            "policy_id":    policy_id,
            "claim_type":   claim_type,
            "district":     district_sel,
            "date":         check_date,
            "fraud_code":   fraud_code,
            "fraud_reason": fraud_reason,
            "timestamp":    datetime.now().strftime("%d %b %Y, %I:%M %p")
        })
        return jsonify({
            "triggered":      False,
            "fraud_detected": True,
            "fraud_code":     fraud_code,
            "fraud_reason":   fraud_reason,
            "risk_level":     risk_level,
            "rainfall":       rainfall,
            "aqi":            aqi_val,
            "date":           check_date,
            "district":       district_sel
        })

    if claim_type == "weather" and payout > 0:
        triggers.append({
            "type":        "HEAVY_RAIN",
            "icon":        "🌧",
            "message":     f"Rainfall {rainfall:.1f}mm ({condition}) — {hours_desc} ({hours_label})",
            "payout":      payout,
            "hours_lost":  hours_lost,
            "hours_label": hours_label,
            "hours_desc":  hours_desc
        })
        total_payout += payout

    elif claim_type == "aqi" and payout > 0:
        _, aqi_category = get_aqi_category(aqi_val)
        triggers.append({
            "type":        "BAD_AQI",
            "icon":        "🌫",
            "message":     f"AQI {aqi_val} ({aqi_category}) — {hours_desc} ({hours_label})",
            "payout":      payout,
            "hours_lost":  hours_lost,
            "hours_label": hours_label,
            "hours_desc":  hours_desc
        })
        total_payout += payout

    total_payout = min(total_payout, policy["max_payout"])

    result = {
        "district":     district_sel,
        "date":         check_date,
        "claim_type":   claim_type,
        "rainfall":     rainfall,
        "aqi":          aqi_val,
        "triggers":     triggers,
        "total_payout": total_payout,
        "hours_lost":   hours_lost,
        "hours_label":  hours_label,
        "hours_desc":   hours_desc,
        "triggered":    len(triggers) > 0,
        "risk_level":   risk_level
    }

    if len(triggers) > 0:
        claim = {
            "claim_id":    "CLM" + str(random.randint(100000, 999999)),
            "policy_id":   policy_id,
            "claim_type":  claim_type,
            "worker_name": policy["worker_name"],
            "district":    district_sel,
            "date":        check_date,
            "rainfall":    rainfall,
            "aqi_val":     aqi_val,
            "hours_lost":  hours_lost,
            "hours_label": hours_label,
            "hours_desc":  hours_desc,
            "triggers":    triggers,
            "payout":      total_payout,
            "status":      "AUTO-APPROVED ✅",
            "risk_level":  risk_level,
            "timestamp":   datetime.now().strftime("%d %b %Y, %I:%M %p")
        }
        claims_log.append(claim)
        active_policies[policy_id]["total_claimed"] += total_payout
        result["claim_id"] = claim["claim_id"]

    return jsonify(result)


# ── Live Weather API (Free 2.5) ───────────────────────────────
@app.route("/api/live_check/<city>")
def live_check(city):
    result, error = get_onecall_weather(city)
    if error:
        return jsonify({"error": error}), 500
    return jsonify(result)


# ── Live AQI API ──────────────────────────────────────────────
@app.route("/api/live_aqi/<city>")
def live_aqi_check(city):
    result, error = get_live_aqi(city)
    if error:
        return jsonify({"error": error}), 500
    return jsonify(result)


# ── Weather Predict ───────────────────────────────────────────
@app.route("/weather")
def weather():
    return render_template("weather.html", districts=weather_districts)

@app.route("/weather_predict", methods=["POST"])
def weather_predict():
    date_val = request.form["date"]
    district = request.form["district"]
    data = weather_df[
        (weather_df["date"] == date_val) &
        (weather_df["district"] == district)
    ]
    if len(data) == 0:
        return render_template("weather_result.html",
            error=f"No weather data found for {district} on {date_val}.",
            show_rain=False)
    row       = data.iloc[0]
    condition = str(row["condition"])
    show_rain = condition.lower() in ["rain", "heavy rain", "thunderstorm"]
    return render_template("weather_result.html",
        district=district, date=date_val,
        temperature=row["temperature_c"],
        humidity=row["humidity"],
        rainfall=row["rainfall_mm"],
        condition=condition,
        show_rain=show_rain,
        error=None)


# ── AQI Predict ───────────────────────────────────────────────
@app.route("/aqi")
def aqi():
    return render_template("aqi.html", districts=aqi_districts)

@app.route("/aqi_predict", methods=["POST"])
def aqi_predict():
    date_val         = request.form["date"]
    district         = request.form["district"]
    d                = datetime.strptime(date_val, "%Y-%m-%d")
    district_encoded = aqi_encoder.transform([district])[0]
    aqi_val          = int(aqi_model.predict([[d.day, d.month, district_encoded]])[0])
    aqi_class, aqi_category = get_aqi_category(aqi_val)
    return render_template("aqi_result.html",
        district=district, date=date_val,
        aqi_value=aqi_val,
        aqi_class=aqi_class,
        aqi_category=aqi_category)


# ── Other Pages ───────────────────────────────────────────────
@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")


if __name__ == "__main__":
    app.run(debug=True)