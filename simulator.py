import random

def generate_data():
    solar_voltage = round(random.uniform(15, 20), 2)
    solar_current = round(random.uniform(0.5, 2.0), 2)
    battery_voltage = round(random.uniform(11, 13), 2)
    battery_percentage = round((battery_voltage - 11) / 2 * 100, 2)
    load_current = round(random.uniform(0.2, 1.5), 2)
    load_power = round(load_current * 230, 2)

    return {
        "solar_voltage": solar_voltage,
        "solar_current": solar_current,
        "battery_voltage": battery_voltage,
        "battery_percentage": battery_percentage,
        "load_current": load_current,
        "load_power": load_power
    }
