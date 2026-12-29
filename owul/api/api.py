from owul.database.database import database
from owul.mqtt import mqtt_client
from owul.alarm import alarm

from flask import Flask, abort, request
from flask_restx import Api, Namespace, Resource, fields

import datetime
import time


app = Flask(__name__)

api = Api(app)
ns = Namespace('')


def ensure_hw_device_exists(device_address):
    existing_device_adresses = mqtt_client.get_device_addresses()
    if device_address not in existing_device_adresses:
        abort(400, f"Requested device '{device_address}' does not seem to be paired")


def ensure_sw_device_exists(device_name):
    existing_devices = get_devices()
    if device_name not in existing_devices:
        abort(400, f"Requested device '{device_name}' does not seem to be configured")

    for device_address in existing_devices[device_name]["ieee_addresses"]:
        ensure_hw_device_exists(device_address)


@app.route("/time", methods=["GET"])
def get_time():
    return {"time": str(alarm.current_time())}


def get_available_device_addresses():
    return mqtt_client.get_device_addresses()
    

@app.route("/devices", methods=["GET"])
def get_devices():
    return database.get_devices()


@app.route("/available_device_addresses", methods=["GET"])
def get_unassigned_devices():
    return  get_available_device_addresses()


@app.route("/devices/<device_name>", methods=["GET"])
def get_device(device_name):
    ensure_sw_device_exists(device_name)

    devices = database.get("devices", {})


    return devices[device_name]


def update_device_common(data, devices, device_name):
    device_addresses = data["ieee_addresses"]
    for address in device_addresses:
        ensure_hw_device_exists(address)

    device_type = data.get("device_type")

    devices[device_name]["ieee_addresses"] = device_addresses
    devices[device_name]["type"] = device_type
    database.update("devices", devices)

    return {}


@app.route("/devices/<device_name>", methods=["PUT"])
def update_device(device_name):
    devices = database.get("devices", {})
    if device_name not in devices:
        abort(400, f"Device '{device_name}' does not exist")

    data = request.get_json()
    update_device_common(data, devices, device_name)

    return {}


@app.route("/devices/create", methods=["POST"])
def create_device():
    data = request.get_json()
    device_name = data["device_name"]

    devices = database.get("devices", {})
    if device_name in devices:
        abort(400, f"Device '{device_name}' already exists")
    
    devices[device_name] = {}
        
    update_device_common(data, devices, device_name)

    return {}


@app.route("/devices/<device_name>", methods=["DELETE"])
def delete_device(device_name):
    alarms = database.get("alarms")
    for alarm in alarms.values():
        if device_name == alarm["device"]:
            abort(400, "Cannot delete a device that is used by one or more alarms")

    ensure_sw_device_exists(device_name)

    devices = database.get("devices", {})
    del devices[device_name]
    database.update("devices", devices)
    
    return {}


action_params_model = api.model(
    'ActionParams', 
    {
        'state': fields.String(enum=["ON", "OFF", "TOGGLE"]),
        'brightness': fields.Integer(),
        'start_brightness': fields.Integer(),
        'stop_brightness': fields.Integer(),    
    }, strict=True
)

action_field = fields.String(
    enum=[alarm.AlarmActions.STATE, alarm.AlarmActions.BRIGHTNESS, alarm.AlarmActions.GRADUAL_BRIGHTNESS],
    required=True
)

device_control_model = api.model(
    'DeviceControl', 
    {
        'action': action_field,
        'params': fields.Nested(action_params_model, required=True)
    }, strict=True
)

@api.route("/control/<device_name>")
class ControlDevice(Resource):
    @api.expect(device_control_model, validate=True)
    def put(self, device_name):

        ensure_sw_device_exists(device_name)
        device_addresses = database.get("devices")[device_name]["ieee_addresses"]

        data = request.get_json()
        action = data["action"]
        params = data["params"]
        if action == alarm.AlarmActions.GRADUAL_BRIGHTNESS:
            abort(400, "Device control does not support gradual_brightness")

        while not alarm.do_action_on_device(action, params, device_addresses, None):
            time.sleep(alarm.SLEEP_TIME)
    
        return {}


@app.get("/alarms")
def get_alarms():
    return database.get("alarms", {})


@app.get("/alarms/next_alarm")
def get_next_alarm():
    min_time_left = None
    closest_datetime = None

    current_time = alarm.current_time()
    for alarm_data in database.get("alarms").values():
        if not alarm_data["is_active"]:
            continue

        time_left = alarm.parse_datetime_string(alarm_data["next_activation"]) - current_time
        if time_left < datetime.timedelta(seconds=0):
            print("Something has gone wrong, alarm with next activation in the past is still active", flush=True)
            continue

        if min_time_left is None or time_left < min_time_left:
            min_time_left = time_left
            closest_datetime = alarm_data["next_activation"]

    if min_time_left is not None:
        min_time_left = min_time_left.total_seconds()

    return  {"datetime": closest_datetime, "time_left": min_time_left}


@app.get("/alarms/<id>")
def get_alarm_data(id):
    alarms = database.get("alarms", {})
    if id not in alarms:
        abort(400, "An alarm with that id does not exist")

    return alarms[id]


@app.delete("/alarms/delete/<id>")
def delete_alarm(id):
    alarms = database.get("alarms")
    if id not in alarms:
        abort(400, "An alarm with that id does not exist")

    # If an alarm is already active, this will not turn it off
    del alarms[id]
    database.update("alarms", alarms)
    return {}


weekday_field_model = api.model(
    'Weekday', 
    {
        'day': fields.String(required=True),
        'value': fields.Boolean(required=True),
    }, strict=True
)

date_data_model = api.model(
    'Date',
    {
        'time': fields.String(required=True),
        'weekdays': fields.List(fields.Nested(weekday_field_model, required=True))
    }, strict=True
)

new_alarm_model = api.model(
    'AlarmCreation', 
    {
        'name': fields.String(required = True),
        'device': fields.String(required = True),
        'action': action_field,
        'params': fields.Nested(action_params_model, required=True),
        'is_active': fields.Boolean(required=True),
        'date': fields.Nested(date_data_model, required=True),
        'minutes_before': fields.Integer(required = True),
    }, strict=True
)

complete_alarm_model = api.model(
    'Alarm', 
    {
        'name': fields.String(required = True),
        'device': fields.String(required = True),
        'action': fields.String(required = True),
        'params': fields.Nested(action_params_model, required=True),
        'is_active': fields.Boolean(required=True),
        'date': fields.Nested(date_data_model, required=True),
        'minutes_before': fields.Integer(required = True),
        'next_activation': fields.String(required=True),
        "id": fields.String(required=True),
    }, strict=True
)

@api.route("/alarms/update/<alarm_id>")
class AlarmEdit(Resource):
    @api.expect(complete_alarm_model, validate=True)
    def put(self, alarm_id):
        # TODO: Perhaps always set it to active when updating it?
        alarms = database.get("alarms")
        if alarm_id not in alarms:
            abort(400, "Cannot set the alarm state of a non-existent alarm")

        alarm_data = request.get_json()
        existing_alarms = database.get("alarms")
        if alarm_data["is_active"]:
            alarm_data["next_activation"] = alarm.next_alarm_datetime(alarm_data)
        else:
            alarm_data["next_activation"] = ""

        existing_alarms[alarm_id] |= alarm_data
        database.update("alarms", existing_alarms)
        return {}


@api.route("/alarms/create")
class AlarmCreation(Resource):
    @api.expect(new_alarm_model, validate=True)
    def post(self):
        data = request.get_json()
        ensure_sw_device_exists(data["device"])

        existing_alarms = database.get("alarms")
        new_alarm = alarm.create_alarm(data)

        time_until_alarm = alarm.time_until_alarm(new_alarm)

        existing_alarms[new_alarm["id"]] = new_alarm
        database.update("alarms", existing_alarms)

        return {"time_left": time_until_alarm}
