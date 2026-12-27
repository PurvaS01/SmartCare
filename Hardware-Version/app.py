
from flask import Flask, render_template, jsonify, request, url_for
import serial
import threading
import time
import uuid
from datetime import datetime

app = Flask(__name__)

# ==========================================
# BED MANAGEMENT
# ==========================================

beds = {
    "Bed 1": "Available",
    "Bed 2": "Available",
    "Bed 3": "Available",
    "Bed 4": "Available",
    "Bed 5": "Available",
    "Bed 6": "Available",
    "Bed 7": "Available",
    "Bed 8": "Available"
}

ALLOWED_STATUSES = [
    "Available", "Occupied", "Cleaning", "Reserved"
]

# ==========================================
# NOISE MONITORING
# ==========================================

noise_level = 0
noise_status = "Sensor Offline"
last_noise_received = 0.0
noise_totals = {"Silent": 0.0, "Noise Detected": 0.0}
noise_events = []
noise_active = None
noise_cursor = 0.0

def noise_advance(now, incoming=None):
    global noise_cursor, noise_active
    # Called under data_lock; never count time beyond the heartbeat timeout.
    end = min(now, last_noise_received + 3) if last_noise_received else now
    if noise_cursor and noise_status in noise_totals:
        noise_totals[noise_status] += max(0, end - noise_cursor)
    expired = not last_noise_received or now > last_noise_received + 3
    if noise_active and (expired or incoming == "Silent"):
        stop = end if expired else now
        noise_active["duration"] = round(max(0, stop - noise_active["mono"]), 1)
        noise_active["end"] = datetime.fromtimestamp(noise_active["wall"] + noise_active["duration"]).strftime("%d-%m-%Y %H:%M:%S")
        noise_active["result"] = "Sensor offline" if expired else "Quiet restored"
        noise_active = None
    if incoming == "Noise Detected" and noise_active is None:
        noise_active = {"mono": now, "wall": time.time(), "start": datetime.now().strftime("%d-%m-%Y %H:%M:%S"), "end": None, "result": "Active"}
        noise_events.insert(0, noise_active)
    noise_cursor = now


# ==========================================
# EMERGENCY ALERTS
# ==========================================

emergencies = []
next_alert_id = 1

# ==========================================
# ARDUINO CONNECTION
# ==========================================

ARDUINO_PORT = "COM5"
BAUD_RATE = 9600

arduino = None
serial_lock = threading.Lock()
data_lock = threading.Lock()
admissions = {}
reservations = {}
bed_history = []

def bed_event(bed, action, patient=None):
    bed_history.insert(0, {"bed": bed, "action": action, "patient": patient, "time": datetime.now().strftime("%d-%m-%Y %H:%M:%S")})


def send_command(command):
    if arduino is None or not arduino.is_open:
        print("Arduino not connected:", command)
        return False

    try:
        with serial_lock:
            arduino.write(
                (command + "\n").encode("utf-8")
            )
            arduino.flush()

        print("Arduino command sent:", command)
        return True

    except Exception as error:
        print("Serial write error:", error)
        return False


# ==========================================
# READ ARDUINO DATA
# ==========================================

def read_arduino():
    global noise_level
    global noise_status
    global last_noise_received
    global next_alert_id

    while True:
        try:
            if arduino is None or not arduino.is_open:
                time.sleep(0.5)
                continue

            line = arduino.readline().decode(
                "utf-8", errors="ignore"
            ).strip()

            if not line:
                continue

            # NOISE STATUS
            if line.startswith("NOISE:"):
                try:
                    value = int(
                        line.split(":", 1)[1].strip()
                    )

                    if value in (0, 1):
                        with data_lock:
                            now = time.monotonic()
                            incoming = "Noise Detected" if value else "Silent"
                            noise_advance(now, incoming)
                            last_noise_received = now
                            noise_status = incoming

                except ValueError:
                    print("Invalid noise message:", line)

            # SOUND SENSOR READING
            elif line.startswith("Sound:"):
                try:
                    part = line.split(
                        ":", 1
                    )[1].split("/")[0].strip()

                    with data_lock:
                        noise_level = int(part)

                except (ValueError, IndexError):
                    print("Invalid sound reading:", line)

            # EMERGENCY BUTTON
            elif line.startswith("BUTTON:"):
                raw_bed = line.split(":", 1)[1].strip()

                normalized = raw_bed.lower()
                normalized = normalized.replace("_", " ")
                normalized = normalized.replace("-", " ")
                normalized = " ".join(normalized.split())

                if normalized in ("bed 1", "bed1", "1"):
                    bed = "Bed 1"

                elif normalized in ("bed 2", "bed2", "2"):
                    bed = "Bed 2"

                else:
                    print("Unknown bed:", raw_bed)
                    continue

                with data_lock:
                    alert = {
                        "id": next_alert_id,
                        "bed": bed,
                        "time": datetime.now().strftime(
                            "%d-%m-%Y %H:%M:%S"
                        ),
                        "message": "Emergency button pressed",
                        "acknowledged": False,
                        "created_ts": time.time(),
                        "acknowledged_ts": None,
                        "resolved_ts": None,
                        "acknowledged_at": None,
                        "resolved_at": None
                    }

                    emergencies.insert(0, alert)
                    next_alert_id += 1

                print("EMERGENCY LOGGED:", bed)

            else:
                print("Arduino:", line)

        except Exception as error:
            print("Serial reader error:", error)
            time.sleep(1)


# ==========================================
# WEBSITE PAGES
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/opd/register")
def patient_opd_page():
    return render_template("patient_opd.html")


@app.route("/opd/track/<patient_id>")
def track_patient_page(patient_id):
    return render_template(
        "patient_tracking.html",
        patient_id=patient_id
    )


# ==========================================
# BED MANAGEMENT API
# ==========================================

@app.route("/api/beds", methods=["GET", "POST"])
def beds_api():

    if request.method == "GET":
        with data_lock:
            return jsonify(dict(beds))

    data = request.get_json(silent=True) or {}

    bed = data.get("bed")
    status = data.get("status")

    if bed not in beds:
        return jsonify({
            "error": "Unknown bed"
        }), 400

    if status not in ALLOWED_STATUSES:
        return jsonify({
            "error": "Invalid status"
        }), 400

    with data_lock:
        if status == "Reserved" or bed in reservations:
            return jsonify(error="Use the reservation form or cancel the existing reservation first."), 409
        if bed in admissions and status != "Occupied":
            return jsonify({"error": "Transfer or discharge the admitted patient first."}), 409
        arduino_sent = send_command("BED:" + status.upper()) if bed == "Bed 1" else None
        message = "Website updated; check hardware if command failed." if bed == "Bed 1" else "Virtual bed updated on website only."
        if beds[bed] != status:
            bed_event(bed, "Status: " + status)
        beds[bed] = status
        current_beds = dict(beds)

    return jsonify({
        "success": True,
        "bed": bed,
        "status": status,
        "beds": current_beds,
        "arduino_sent": arduino_sent,
        "message": message
    })


@app.route("/api/admissions", methods=["GET", "POST"])
def admissions_api():
    with data_lock:
        if request.method == "GET":
            return jsonify({"admissions": admissions, "reservations": reservations, "history": bed_history, "beds": beds, "doctors": doctors})
        d = request.get_json(silent=True) or {}
        bed, action = d.get("bed"), d.get("action")
        if bed not in beds:
            return jsonify(error="Unknown bed"), 400
        changes = {}
        if action == "reserve":
            name = str(d.get("name", "")).strip()
            if beds[bed] != "Available" or bed in admissions or bed in reservations:
                return jsonify(error="Only available beds can be reserved."), 409
            if not name or len(name)>100:
                return jsonify(error="Enter a valid patient name."), 400
            reservations[bed] = {"name": name, "date": str(d.get("date", ""))[:10], "remarks": str(d.get("remarks", ""))[:200]}
            changes[bed] = "Reserved"
            bed_event(bed, "Reserved", reservations[bed].copy())
        elif action == "cancel":
            if bed not in reservations: return jsonify(error="No reservation."), 409
            bed_event(bed, "Reservation cancelled", reservations.pop(bed))
            changes[bed] = "Available"
        elif action == "admit":
            if bed in admissions or beds[bed] not in ("Available", "Reserved"):
                return jsonify(error="Choose an available or reserved bed."), 409
            name = str(d.get("name", "")).strip()
            if bed in reservations and name != reservations[bed]["name"]:
                return jsonify(error="This bed is reserved for another patient."), 409
            doctor = d.get("doctor")
            try: age = int(d.get("age"))
            except (ValueError, TypeError): age = -1
            if not name or len(name)>100 or not 0 <= age <= 120 or doctor not in doctors:
                return jsonify(error="Enter valid name, age and doctor."), 400
            patient = {"id": "SC-" + uuid.uuid4().hex[:10].upper(), "name": name, "age": age, "doctor": doctors[doctor]["name"], "admitted": datetime.now().strftime("%d-%m-%Y %H:%M:%S")}
            reservations.pop(bed, None)
            admissions[bed] = patient
            changes[bed] = "Occupied"
            bed_event(bed, "Admitted", patient.copy())
        elif action == "discharge":
            if bed not in admissions: return jsonify(error="No admitted patient."), 409
            patient = admissions.pop(bed)
            changes[bed] = "Cleaning"
            bed_event(bed, "Discharged", patient.copy())
        elif action == "transfer":
            target = d.get("target")
            if bed not in admissions or target not in beds or target == bed or target in admissions or beds[target] != "Available":
                return jsonify(error="Transfer requires an available destination bed."), 409
            patient = admissions.pop(bed)
            admissions[target] = patient
            changes.update({bed: "Cleaning", target: "Occupied"})
            bed_event(bed, "Transferred to " + target, patient.copy())
            bed_event(target, "Transferred from " + bed, patient.copy())
        else: return jsonify(error="Invalid action"), 400
        beds.update(changes)
        sent = send_command("BED:" + changes["Bed 1"].upper()) if "Bed 1" in changes else None
        return jsonify(success=True, arduino_sent=sent)


# ==========================================
# NOISE MONITORING API
# ==========================================

@app.route("/api/noise")
def noise_api():

    with data_lock:
        now = time.monotonic()
        noise_advance(now)
        online = bool(last_noise_received and now - last_noise_received <= 3)
        total = sum(noise_totals.values())
        history = [{"start": e["start"], "end": e["end"], "result": e["result"],
                    "duration": e.get("duration", round(max(0, now-e["mono"]), 1))} for e in noise_events[:100]]
        return jsonify({"level": noise_level if online else 0,
            "status": noise_status if online else "Sensor Offline",
            "violations": len(noise_events), "noisy_seconds": round(noise_totals["Noise Detected"], 1),
            "quiet_percent": round(100 * noise_totals["Silent"] / total, 1) if total else None,
            "current_seconds": round(now-noise_active["mono"], 1) if noise_active else 0,
            "history": history})


# ==========================================
# CONNECTION STATUS API
# ==========================================

@app.route("/api/connection")
def connection_api():

    with data_lock:
        receiving_data = (
            last_noise_received > 0
            and time.monotonic() - last_noise_received <= 3
        )

    connected = (
        arduino is not None
        and arduino.is_open
        and receiving_data
    )

    return jsonify({
        "arduino_connected": connected,
        "port": ARDUINO_PORT
    })


# ==========================================
# EMERGENCY API
# ==========================================

@app.route("/api/emergencies")
def get_emergencies():
    with data_lock:
        return jsonify(emergencies)


@app.route(
    "/api/emergencies/<int:alert_id>/acknowledge",
    methods=["POST"]
)
def acknowledge_emergency(alert_id):

    with data_lock:

        for alert in emergencies:

            if alert["id"] == alert_id:

                if not alert["acknowledged"]:
                    alert["acknowledged"] = True
                    alert["acknowledged_ts"] = time.time()
                    alert["acknowledged_at"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")

                return jsonify({
                    "success": True,
                    "alert": alert
                })

    return jsonify({
        "error": "Alert not found"
    }), 404


@app.route("/api/emergencies/<int:alert_id>/resolve", methods=["POST"])
def resolve_emergency(alert_id):
    with data_lock:
        for alert in emergencies:
            if alert["id"] == alert_id:
                if not alert["acknowledged"]:
                    return jsonify(error="Acknowledge the alert first"), 409
                if alert["resolved_ts"] is None:
                    alert["resolved_ts"] = time.time()
                    alert["resolved_at"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
                return jsonify(success=True, alert=alert)
    return jsonify(error="Alert not found"), 404


# ==========================================
# OPD DOCTORS
# ==========================================

doctors = {
    "dr_sharma": {
        "name": "Dr. Sharma",
        "specialty": "General Physician"
    },
    "dr_patil": {
        "name": "Dr. Patil",
        "specialty": "Orthopedic"
    },
    "dr_mehta": {
        "name": "Dr. Mehta",
        "specialty": "Pediatrician"
    },
    "dr_deshmukh": {
        "name": "Dr. Deshmukh",
        "specialty": "Gynecologist"
    }
}

opd_patients = []

next_tokens = {
    doctor_id: 1 for doctor_id in doctors
}


@app.route("/api/opd/doctors")
def get_doctors():
    return jsonify(doctors)


# ==========================================
# OPD PATIENT REGISTRATION
# ==========================================

@app.route("/api/opd/register", methods=["POST"])
def register_patient():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    mobile = str(data.get("mobile", "")).strip()
    doctor_id = data.get("doctor_id")

    try:
        age = int(data.get("age"))

    except (TypeError, ValueError):
        return jsonify({
            "error": "Please enter a valid age"
        }), 400

    if not name:
        return jsonify({
            "error": "Patient name is required"
        }), 400

    if age < 0 or age > 120:
        return jsonify({
            "error": "Please enter a valid age"
        }), 400

    if not mobile.isdigit() or len(mobile) != 10:
        return jsonify({
            "error": "Enter a valid 10-digit mobile number"
        }), 400

    if doctor_id not in doctors:
        return jsonify({
            "error": "Please select a valid doctor"
        }), 400

    with data_lock:

        token = next_tokens[doctor_id]
        next_tokens[doctor_id] += 1

        patient = {
            "id": str(uuid.uuid4()),
            "token": token,
            "name": name,
            "age": age,
            "mobile": mobile,
            "doctor_id": doctor_id,
            "doctor_name": doctors[doctor_id]["name"],
            "specialty": doctors[doctor_id]["specialty"],
            "status": "Waiting",
            "rejoined": False,
            "registered_at": datetime.now().strftime(
                "%d-%m-%Y %H:%M:%S"
            ),
            "called_at": None,
            "completed_at": None
        }

        opd_patients.append(patient)

        waiting = [
            p for p in opd_patients
            if p["doctor_id"] == doctor_id
            and p["status"] == "Waiting"
        ]

        position = next(
            (
                i for i, p in enumerate(waiting, start=1)
                if p["id"] == patient["id"]
            ),
            None
        )

    tracking_url = url_for(
        "track_patient_page",
        patient_id=patient["id"]
    )

    return jsonify({
        "success": True,
        "message": "Registration successful",
        "patient": patient,
        "token": patient["token"],
        "patient_id": patient["id"],
        "waiting_position": position,
        "tracking_url": tracking_url
    }), 201


# ==========================================
# PATIENT TRACKING API
# ==========================================

@app.route("/api/opd/patient/<patient_id>")
def patient_status(patient_id):

    with data_lock:

        patient = next(
            (
                p for p in opd_patients
                if p["id"] == patient_id
            ),
            None
        )

        if patient is None:
            return jsonify({
                "error": "Patient not found"
            }), 404

        waiting = [
            p for p in opd_patients
            if p["doctor_id"] == patient["doctor_id"]
            and p["status"] == "Waiting"
        ]

        position = None

        if patient["status"] == "Waiting":
            position = next(
                (
                    i for i, p in enumerate(waiting, start=1)
                    if p["id"] == patient_id
                ),
                None
            )

        return jsonify({
            "patient_id": patient["id"],
            "token": patient["token"],
            "doctor_name": patient["doctor_name"],
            "specialty": patient["specialty"],
            "status": patient["status"],
            "waiting_position": position,
            "rejoined": patient.get("rejoined", False),
            "registered_at": patient["registered_at"],
            "called_at": patient["called_at"],
            "completed_at": patient["completed_at"]
        })


# ==========================================
# OPD QUEUE API
# ==========================================

@app.route("/api/opd/queue")
def opd_queue():

    doctor_id = request.args.get("doctor_id")

    if doctor_id and doctor_id not in doctors:
        return jsonify({
            "error": "Unknown doctor"
        }), 400

    with data_lock:

        result = {}

        selected_doctors = (
            [doctor_id]
            if doctor_id
            else list(doctors.keys())
        )

        for current_doctor in selected_doctors:

            patients = [
                p.copy() for p in opd_patients
                if p["doctor_id"] == current_doctor
            ]

            result[current_doctor] = {
                "doctor": doctors[current_doctor],
                "patients": patients,

                "waiting": sum(
                    1 for p in patients
                    if p["status"] == "Waiting"
                ),

                "called": sum(
                    1 for p in patients
                    if p["status"] == "Called"
                ),

                "completed": sum(
                    1 for p in patients
                    if p["status"] == "Completed"
                )
            }

        return jsonify(result)


# ==========================================
# CALL NEXT PATIENT
# ==========================================

@app.route("/api/opd/call-next", methods=["POST"])
def call_next_patient():

    data = request.get_json(silent=True) or {}
    doctor_id = data.get("doctor_id")

    if doctor_id not in doctors:
        return jsonify({
            "error": "Select a valid doctor"
        }), 400

    with data_lock:

        already_called = any(
            p["doctor_id"] == doctor_id
            and p["status"] == "Called"
            for p in opd_patients
        )

        if already_called:
            return jsonify({
                "error": "Finish or update the currently called patient first"
            }), 409

        patient = next(
            (
                p for p in opd_patients
                if p["doctor_id"] == doctor_id
                and p["status"] == "Waiting"
            ),
            None
        )

        if patient is None:
            return jsonify({
                "error": "No waiting patients for this doctor"
            }), 404

        patient["status"] = "Called"

        patient["called_at"] = datetime.now().strftime(
            "%d-%m-%Y %H:%M:%S"
        )

        return jsonify({
            "success": True,
            "message": "Next patient called",
            "patient": patient
        })


# ==========================================
# COMPLETE PATIENT
# ==========================================

@app.route(
    "/api/opd/complete/<patient_id>",
    methods=["POST"]
)
def complete_patient(patient_id):

    with data_lock:

        patient = next(
            (
                p for p in opd_patients
                if p["id"] == patient_id
            ),
            None
        )

        if patient is None:
            return jsonify({
                "error": "Patient not found"
            }), 404

        if patient["status"] != "Called":
            return jsonify({
                "error": "Only a called patient can be completed"
            }), 400

        patient["status"] = "Completed"

        patient["completed_at"] = datetime.now().strftime(
            "%d-%m-%Y %H:%M:%S"
        )

        return jsonify({
            "success": True,
            "message": "Consultation completed",
            "patient": patient
        })


# ==========================================
# START SMARTCARE SERVER
# ==========================================

@app.route("/api/opd/action/<patient_id>/<action>", methods=["POST"])
def opd_action(patient_id, action):
    with data_lock:
        patient = next((p for p in opd_patients if p["id"] == patient_id), None)
        if patient is None:
            return jsonify(error="Patient not found"), 404
        status = patient["status"]
        allowed = {"unattended": ("Called",), "reports": ("Called",),
                   "ready": ("Awaiting Reports",), "report-call": ("Report Ready",),
                   "cancel": ("Waiting", "Called", "Unattended", "Awaiting Reports", "Report Ready"),
                   "rejoin": ("Unattended",)}
        if status not in allowed.get(action, ()):
            return jsonify(error="Action unavailable for current status"), 409
        if action == "rejoin":
            if patient.get("rejoined"):
                return jsonify(error="Rejoin already used; contact reception"), 409
            waiting = [p for p in opd_patients if p["doctor_id"] == patient["doctor_id"] and p["status"] == "Waiting"]
            opd_patients.remove(patient)
            if waiting:
                anchor = waiting[min(5, len(waiting))-1]
                opd_patients.insert(opd_patients.index(anchor)+1, patient)
            else:
                opd_patients.append(patient)
            patient["rejoined"] = True
            patient["status"] = "Waiting"
        elif action == "report-call":
            if any(p["doctor_id"] == patient["doctor_id"] and p["status"] == "Called" for p in opd_patients):
                return jsonify(error="Finish current consultation first"), 409
            patient["status"] = "Called"
            patient["called_at"] = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        else:
            patient["status"] = {"unattended":"Unattended", "reports":"Awaiting Reports", "ready":"Report Ready", "cancel":"Cancelled"}[action]
        return jsonify(success=True, status=patient["status"])


if __name__ == "__main__":

    try:

        arduino = serial.Serial(
            ARDUINO_PORT,
            BAUD_RATE,
            timeout=1,
            write_timeout=1
        )

        time.sleep(3)

        print("Arduino connected on", ARDUINO_PORT)

        threading.Thread(
            target=read_arduino,
            daemon=True
        ).start()

        send_command("BED:AVAILABLE")

    except Exception as error:

        print("Arduino connection failed:", error)
        print("Check COM5 and close Arduino Serial Monitor.")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
