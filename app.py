from flask import Flask, jsonify
from flask_cors import CORS
from simulator import generate_data  # replace with sensors.py later

app = Flask(__name__)
CORS(app)

@app.route("/data")
def get_data():
    return jsonify(generate_data())

@app.route("/alerts")
def get_alerts():
    data = generate_data()
    alerts = []
    if data['battery_percentage'] < 20:
        alerts.append("⚠️ Battery will run out soon – reduce usage")
    if data['solar_voltage'] < 16:
        alerts.append("⚠️ Solar panel underperforming")
    if data['load_power'] > 250:
        alerts.append("⚡ High load detected")
    return jsonify({"alerts": alerts, "data": data})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
