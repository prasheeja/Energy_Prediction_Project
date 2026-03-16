print("app.py started")
from flask import Flask, render_template, request, redirect, session, jsonify
import sqlite3
import joblib
import pandas as pd
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = "energy_secret_key"
model = joblib.load("model/energy_xgboost_model.pkl")
encoder = joblib.load("model/appliance_encoder.pkl")
model_accuracy = joblib.load("model/model_accuracy.pkl")

# =========================
# HOME
# =========================
@app.route("/")
def home():
    return render_template("home.html")

# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        conn = sqlite3.connect("energy_project.db")
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = u
            return redirect("/dashboard")

        return "Invalid username or password"

    return render_template("login.html")

# =========================
# REGISTER
# =========================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            conn = sqlite3.connect("energy_project.db")
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (request.form["username"], request.form["password"])
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except sqlite3.IntegrityError:
            return render_template("register.html", error="Username already exists")

    return render_template("register.html")

# =========================
# DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")
    return render_template("dashboard.html")

# =========================
# ENERGY INPUT
# =========================
@app.route("/energy-input")
def energy_input():
    if "user" not in session:
        return redirect("/login")
    return render_template("energy_input.html")

# =========================
# PREDICT
# =========================
@app.route("/predict", methods=["POST"])
def predict():
    if "user" not in session:
        return redirect("/login")

    date = request.form["date"]
    start_time = request.form["start_time"]
    start_dt = datetime.strptime(start_time, "%H:%M")

    appliances = request.form.getlist("appliance[]")
    quantities = request.form.getlist("quantity[]")
    hours = request.form.getlist("hours[]")
    minutes = request.form.getlist("minutes[]")
    seconds = request.form.getlist("seconds[]")
    stars = request.form.getlist("star[]")

    total_energy = 0.0
    highest_energy = 0.0
    highest_appliance = ""
    appliance_results = []

    for i in range(len(appliances)):
        appliance = appliances[i].strip()
        qty = int(quantities[i]) if quantities[i] else 1
        h = int(hours[i]) if hours[i] else 0
        m = int(minutes[i]) if minutes[i] else 0
        s = int(seconds[i]) if seconds[i] else 0
        star = int(stars[i]) if stars[i] else 3

        usage_hours = (h + m/60 + s/3600) * qty

        encoded = encoder.transform([appliance])[0]

        df = pd.DataFrame([{
            "appliance_encoded": encoded,
            "appliance_star_rating": star,
            "usage_hours": usage_hours,
            "hour": start_dt.hour,
            "day": int(date.split("-")[2]),
            "month": int(date.split("-")[1]),
            "weekday": datetime.strptime(date, "%Y-%m-%d").weekday()
        }])

        energy = round(float(model.predict(df)[0]), 2)
        total_energy += energy

        if energy > highest_energy:
            highest_energy = energy
            highest_appliance = appliance

        appliance_results.append({
            "appliance": appliance,
            "energy": energy
        })

    total_energy = round(total_energy, 2)
    # Electricity cost calculation
    cost_per_unit = 6
    total_cost = round(total_energy * cost_per_unit, 2)

    # appliance-wise JSON
    appliance_data = {a["appliance"]: a["energy"] for a in appliance_results}
    appliance_data_json = json.dumps(appliance_data)

    # anomaly detection
    conn = sqlite3.connect("energy_project.db")
    cur = conn.cursor()
    cur.execute(
        "SELECT AVG(total_energy) FROM history WHERE username=?",
        (session["user"],)
    )
    avg_energy = cur.fetchone()[0]

    anomaly_detected = avg_energy and total_energy > avg_energy * 1.2

    # =========================
    # RULE-BASED SUGGESTIONS
    # =========================
    suggestions = []

    if anomaly_detected:
        suggestions.append("Your energy usage is higher than usual.")

        if highest_appliance:
            suggestions.append(
                f"{highest_appliance} consumes the highest energy. Try reducing its usage time."
            )

        if total_energy > 10:
            suggestions.append("Consider using 5-star rated appliances to save electricity.")

        if len(appliance_results) > 5:
            suggestions.append("Too many appliances running simultaneously increases energy usage.")

    # save history
    cur.execute("""
        INSERT INTO history 
        (username, date, total_energy, highest_appliance, appliance_data)
        VALUES (?,?,?,?,?)
    """, (session["user"], date, total_energy, highest_appliance, appliance_data_json))

    conn.commit()
    conn.close()

    return render_template(
        "result.html",
        prediction=total_energy,
        appliance_results=appliance_results,
        highest_appliance=highest_appliance,
        total_cost=total_cost,
        cost_per_unit=cost_per_unit,
        anomaly_message="⚠️ Anomaly detected" if anomaly_detected else None,
        suggestions=suggestions,
        accuracy=model_accuracy

    )

# =========================
# HISTORY
# =========================
@app.route("/history")
def history():
    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("energy_project.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT date, total_energy, highest_appliance, created_at
        FROM history
        WHERE username=?
        ORDER BY created_at DESC
    """, (session["user"],))
    rows = cur.fetchall()
    conn.close()

    return render_template("history.html", history=rows)
# =========================
# INSIGHTS
# =========================
@app.route("/insights")
def insights():
    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("energy_project.db")
    cur = conn.cursor()

    # ✅ Get total energy per day for last 7 days
    cur.execute("""
        SELECT date, SUM(total_energy) as daily_total
        FROM history
        WHERE username = ?
        GROUP BY date
        ORDER BY date DESC
        LIMIT 7
    """, (session["user"],))

    rows = cur.fetchall()
    conn.close()

    # Reverse so oldest → newest
    rows.reverse()

    dates = [row[0] for row in rows]
    energies = [round(row[1], 2) for row in rows]

    return render_template(
        "visual.html",
        dates=dates,
        energies=energies
    )
# =========================
# Cost  summary
# =========================
@app.route("/cost")
def cost_summary():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("energy_project.db")
    cur = conn.cursor()

    cost_per_unit = 6

    # Daily totals
    cur.execute("""
        SELECT date, SUM(total_energy)
        FROM history
        WHERE username=?
        GROUP BY date
        ORDER BY date DESC
    """, (session["user"],))

    daily_rows = cur.fetchall()

    records = []

    for date, energy in daily_rows:

        energy = round(energy,2)
        cost = round(energy * cost_per_unit,2)

        records.append({
            "date": date,
            "energy": energy,
            "cost": cost
        })


    # Monthly totals
    cur.execute("""
        SELECT substr(date,1,7), SUM(total_energy)
        FROM history
        WHERE username=?
        GROUP BY substr(date,1,7)
    """, (session["user"],))

    month_rows = cur.fetchall()

    months = []
    monthly_costs = []

    for month, energy in month_rows:

        months.append(month)
        monthly_costs.append(round(energy * cost_per_unit,2))

    conn.close()

    return render_template(
        "cost.html",
        records=records,
        months=months,
        monthly_costs=monthly_costs
    )
# =========================
# CALENDAR POPUP (VISUAL)
# =========================
@app.route("/dashboard/date/<date>")
def dashboard_date_details(date):
    print("ROUTE CALLED")
    print("Clicked date:", date)

    if "user" not in session:
        return jsonify({"found": False})

    conn = sqlite3.connect("energy_project.db")
    cur = conn.cursor()

    # Get ALL records for that date
    cur.execute("""
        SELECT total_energy, appliance_data
        FROM history
        WHERE username=? AND date LIKE ?
    """, (session["user"], f"%{date}%"))

    rows = cur.fetchall()
    conn.close()

    if not rows:
        return jsonify({"found": False})

    total_energy_sum = 0
    combined_appliances = {}

    for total_energy, appliance_data in rows:
        print("Rows:", rows)
        print("Combined appliances:", combined_appliances)


        total_energy_sum += total_energy

        if appliance_data:
            appliances = json.loads(appliance_data)

            for name, value in appliances.items():
                if name in combined_appliances:
                    combined_appliances[name] += value
                else:
                    combined_appliances[name] = value

    return jsonify({
        "found": True,
        "total_energy": round(total_energy_sum, 2),
        "appliances": combined_appliances
    })





# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")
    # TEMPORARY - Clear old history data (run once)


if __name__ == "__main__":
    app.run(debug=True)
