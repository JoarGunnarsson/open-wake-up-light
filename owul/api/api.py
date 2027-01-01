from owul.database.database import database
from owul.mqtt import mqtt_client
from owul.alarm import alarm

from flask import Flask, abort, request
from flask_restx import Api, Namespace, Resource, fields

import datetime
import time
import uuid

app = Flask(__name__)

api = Api(app)
ns = Namespace('')


def ensure_hw_device_exists(device_address):
    existing_device_adresses = mqtt_client.get_device_addresses()
    if device_address not in existing_device_adresses:
        abort(400, f"Requested device '{device_address}' does not seem to be paired")


def ensure_device_group_exists(device_group_id):
    existing_device_groups = get_device_groups()
    if device_group_id not in existing_device_groups:
        abort(400, f"Requested Device Group '{device_group_id}' does not seem to be configured")

    for device_address in existing_device_groups[device_group_id]["ieee_addresses"]:
        ensure_hw_device_exists(device_address)


@app.route("/time", methods=["GET"])
def get_time():
    return {"time": str(alarm.current_time())}
    

@app.route("/device_groups", methods=["GET"])
def get_device_groups():
    return database.get_device_groups()


@app.route("/available_device_addresses", methods=["GET"])
def get_available_addresses():
    return mqtt_client.get_device_addresses()


@app.route("/device_groups/<device_group_id>", methods=["GET"])
def get_device(device_group_id):
    ensure_device_group_exists(device_group_id)

    device_groups = database.get_device_groups()


    return device_groups[device_group_id]


def update_device_group_common(data, device_groups, device_group_id):
    new_name = data["name"]
    for group_id, group in device_groups.items():
        if group_id != device_group_id and group["name"] == new_name:
            abort(400, f"A Device Group with the name '{new_name}' already exists")

    device_addresses = data["ieee_addresses"]
    for address in device_addresses:
        ensure_hw_device_exists(address)

    if device_group_id not in device_groups:
        device_groups[device_group_id] = {}

    device_groups[device_group_id]["name"] = data["name"]
    device_groups[device_group_id]["ieee_addresses"] = device_addresses
    device_groups[device_group_id]["type"] = data["type"]
    database.update("device_groups", device_groups)

    return {}


@app.route("/device_groups/<device_group_id>", methods=["PUT"])
def update_device_group(device_group_id):
    device_groups = database.get_device_groups()
    if device_group_id not in device_groups:
        abort(400, f"No Device Group is associated with unique identifier '{device_group_id}'")

    data = request.get_json()
    update_device_group_common(data, device_groups, device_group_id)

    return {}


@app.route("/device_groups/create", methods=["POST"])
def create_device_group():
    data = request.get_json()
    device_group_name = data["name"]

    device_groups = database.get_device_groups()
    if device_group_name in device_groups:
        abort(400, f"Device Group '{device_group_name}' already exists")
    

    device_group_id = str(uuid.uuid4())
    update_device_group_common(data, device_groups, device_group_id)

    return {}


@app.route("/device_groups/<device_group_id>", methods=["DELETE"])
def delete_device(device_group_id):
    alarms = database.get("alarms")
    for alarm in alarms.values():
        if device_group_id == alarm["device_group_id"]:
            abort(400, "Cannot delete a Device Group that is used by one or more alarms")

    device_groups = database.get_device_groups()
    if device_group_id not in device_groups:
        abort(400, f"Cannot delete a non-existent Device Group {device_group_id} {device_groups.keys()}")

    ensure_device_group_exists(device_group_id)

    del device_groups[device_group_id]
    database.update("device_groups", device_groups)
    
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

@api.route("/control/<device_group_id>")
class ControlDevice(Resource):
    @api.expect(device_control_model, validate=True)
    def put(self, device_group_id):

        ensure_device_group_exists(device_group_id)
        device_addresses = database.get_device_groups()[device_group_id]["ieee_addresses"]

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
        'device_group_id': fields.String(required = True),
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
        'device_group_id': fields.String(required = True),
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
        ensure_device_group_exists(data["device_group_id"])

        existing_alarms = database.get("alarms")
        new_alarm = alarm.create_alarm(data)

        time_until_alarm = alarm.time_until_alarm(new_alarm)

        existing_alarms[new_alarm["id"]] = new_alarm
        database.update("alarms", existing_alarms)

        return {"time_left": time_until_alarm}
