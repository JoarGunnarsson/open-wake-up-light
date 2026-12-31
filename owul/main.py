from owul.mqtt import mqtt_client
from owul.database.database import database
from owul.alarm import alarm
from owul.api.api import app

import threading
import time
import os


def update_alarms(alarms: dict):
    for id, alarm_json in alarms.items():
        if not alarm.is_active(alarm_json):
            continue

        alarm.tick(alarm_json)
        alarms[id] = alarm_json


def run_alarms():
    alarms = database.get("alarms")
    if alarms is None:
        database.update("alarms", {})
        alarms = {}

    while True:
        alarms = database.get("alarms")
        current_time = time.monotonic()
        desired_wake_time = current_time + alarm.SLEEP_TIME

        update_alarms(alarms)
        database.update("alarms", alarms)

        time.sleep(max(0, desired_wake_time - time.monotonic()))


def main():
    device_addresses = mqtt_client.get_device_addresses()
    print(f"Found the following paired devices: {device_addresses}", flush=True)

    alarm_thread = threading.Thread(target=run_alarms, daemon=True)
    alarm_thread.start()

    debug_mode = os.getenv("HOT_RELOAD") in ("true", "1")

    app.run(host="0.0.0.0", port=9000, debug=debug_mode)


if __name__ == "__main__":
    main()
