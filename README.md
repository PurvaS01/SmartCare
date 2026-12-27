# 🏥 SmartCare 2.0

### Intelligent Healthcare Through IoT and Digital Innovation

[![Live Demo](https://img.shields.io/badge/Live_Demo-Explore_SmartCare-00C853?style=for-the-badge&logo=vercel)](https://smart-care-online.vercel.app)

![Achievement](https://img.shields.io/badge/Aavishkar-Zonal_Round_Winner-gold?style=for-the-badge)
![Finalist](https://img.shields.io/badge/Research-Final_Round_Qualified-blue?style=for-the-badge)

![Arduino](https://img.shields.io/badge/Arduino-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![IoT](https://img.shields.io/badge/Technology-IoT-blue)
![Vercel](https://img.shields.io/badge/Vercel-000000?logo=vercel)

## 🏆 Research Achievement

**Aavishkar Research Convention 2026–27**

- Zonal Round Winner
- Successfully qualified for the Final Round
- Research-based IoT healthcare innovation
- Developed by Team Destiny

## 📖 About SmartCare

SmartCare is an IoT-enabled hospital management research prototype designed to address real-world challenges in hospital operations, patient assistance and ward management.

The system integrates Arduino-based hardware with a digital hospital dashboard to demonstrate automated noise monitoring, emergency response, bed management and OPD queue management.

SmartCare bridges physical hospital infrastructure and digital management through an integrated hardware-software approach.

## 🔍 Research and Problem Identification

The project was developed following hospital surveys and observations conducted at:

- Minatai Thackeray Hospital, Nerul
- Matoshri Hospital, Khandeshwar
- Lifeline Hospital, Panvel

The research focused on identifying practical challenges such as:

- Excessive noise in general wards
- Delays in responding to patient assistance requests
- Lack of easily accessible bed status information
- Manual hospital management processes
- Patient waiting and queue management challenges

SmartCare was designed to explore technological solutions to these problems.

## ✨ Key Features

| Module | Functionality |
|---|---|
| Smart Bed Management | Monitor eight beds with colour-coded availability statuses |
| Patient Admission | Register admitted patients and assign beds |
| Bed Reservation | Reserve and cancel hospital bed reservations |
| Patient Transfer | Transfer patients between available beds |
| Discharge Management | Update bed status after patient discharge |
| Noise Monitoring | Automatically detect excessive noise using an analog sound sensor |
| Noise Analytics | Monitor alert duration, noise events and quiet environment percentage |
| Emergency Response | Receive bed-specific emergency assistance requests |
| Emergency Analytics | Track acknowledgement and resolution of emergency alerts |
| OPD Registration | Register patients and generate doctor-specific tokens |
| Digital Queue Management | Manage waiting patients and consultation status |
| Live Patient Tracking | Display token status and waiting position |
| Report Management | Manage patients awaiting medical reports |
| Online Simulator | Demonstrate system functionality without physical hardware |

## ⚙️ System Architecture

```mermaid
flowchart TD
    A[Analog Sound Sensor] --> D[Arduino Nano]
    B[Emergency Button - Bed 1] --> D
    C[Emergency Button - Bed 2] --> D
    D --> E[Noise Indicator LEDs]
    D --> F[Bed Status LEDs]
    D <-->|Serial Communication| G[Python Flask Server]
    G <--> H[Hospital Dashboard]
    G <--> I[OPD Registration]
    G <--> J[Patient Token Tracking]
    K[Online Demo] --> L[Browser-Based Hardware Simulation]
    L --> M[Interactive Hospital Dashboard]
```

## 🔌 Hardware Components

- Arduino Nano — ATmega328P
- Analog sound sensor
- Red, green, yellow and blue LEDs
- Emergency push buttons
- Resistors
- Breadboard
- Jumper wires
- USB serial connection

## 📍 Arduino Pin Configuration

| Component | Pin |
|---|---|
| Bed Available — Green LED | D2 |
| Bed Cleaning — Yellow LED | D3 |
| Bed Occupied — Red LED | D4 |
| Bed Reserved — Blue LED | D5 |
| Noise Alert — Red LED | D6 |
| Silent Environment — Green LED | D7 |
| Emergency Button — Bed 1 | D8 |
| Emergency Button — Bed 2 | D9 |
| Analog Sound Sensor | A0 |

## 🚦 Smart Bed Indicators

| Colour | Bed Status |
|---|---|
| 🟢 Green | Available |
| 🔴 Red | Occupied |
| 🟡 Yellow | Cleaning |
| 🔵 Blue | Reserved |

Bed 1 is integrated with physical LED indicators, while Beds 2–8 are managed virtually through the hospital dashboard.

## 🔊 Intelligent Noise Monitoring

The noise monitoring module uses automatic baseline calibration and continuous analog sound sensor readings.

1. The sensor establishes a quiet-environment baseline during startup.
2. A sensitivity threshold is calculated automatically.
3. Excessive sound activates the red warning LED.
4. The warning remains active until eight consecutive seconds without excessive noise have passed.
5. The green LED indicates restoration of a quiet environment.
6. Noise events and relative sensor readings are transmitted to the dashboard.

Sensor readings represent relative analog variation rather than calibrated decibel measurements.

## 🚨 Emergency Response Workflow

```mermaid
flowchart LR
    A[Patient Presses Button] --> B[Arduino Detects Request]
    B --> C[Hospital Dashboard Alert]
    C --> D[Staff Acknowledgement]
    D --> E[Patient Assistance]
    E --> F[Alert Resolution]
```

The dashboard records emergency events, acknowledgement timestamps and resolution timestamps to demonstrate response monitoring.

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Microcontroller | Arduino Nano |
| Embedded Programming | Arduino C++ |
| Backend | Python Flask |
| Frontend | HTML, CSS, JavaScript |
| Hardware Communication | PySerial |
| Serial Baud Rate | 9600 |
| Online Simulation | Browser-based JavaScript |
| Deployment | Vercel |
| Version Control | Git and GitHub |

## 📂 Repository Structure

```text
SmartCare/
├── Hardware-Version/
│   ├── Finalardavshikar.ino
│   ├── app.py
│   ├── requirements.txt
│   ├── README.txt
│   └── templates/
│       ├── index.html
│       ├── patient_opd.html
│       └── patient_tracking.html
├── Online-Demo/
│   ├── public/
│   └── vercel.json
├── .gitignore
└── README.md
```

## 🚀 Getting Started

### Option 1 — Online Demonstration

Visit the interactive simulator:

**https://smart-care-online.vercel.app**

The online version allows users to explore SmartCare without connecting physical Arduino hardware.

### Option 2 — Run the Hardware Version

Clone the repository:

```bash
git clone https://github.com/SiddheshD2901/SmartCare.git
cd SmartCare/Hardware-Version
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Configure the Arduino:

1. Open `Finalardavshikar.ino` in Arduino IDE.
2. Select Arduino Nano.
3. Select the appropriate processor and COM port.
4. Connect the components according to the pin configuration.
5. Upload the Arduino sketch.
6. Close the Arduino Serial Monitor.
7. Update `ARDUINO_PORT` in `app.py` if necessary.

Start the Flask server:

```bash
python app.py
```

Open:

```text
http://localhost:5000
```

## 🌍 Sustainable Development Goals

- SDG 3 — Good Health and Well-being
- SDG 9 — Industry, Innovation and Infrastructure

## 🔮 Future Scope

- Secure authentication and role-based hospital access
- Persistent database integration
- Wireless IoT communication
- Multi-ward monitoring
- Mobile notifications for emergency requests
- Integration with hospital information systems
- Advanced hospital operational analytics
- Calibrated environmental noise measurement

## 👨‍💻 Development Team

### Team Destiny

**Siddhesh Dhanawade — Team Leader & Developer**

GitHub: [SiddheshD2901](https://github.com/SiddheshD2901)

**Purva Joshi — Team Member & Developer**

GitHub: [PurvaS01](https://github.com/PurvaS01)

## ⚠️ Research Prototype Disclaimer

SmartCare is an academic research prototype and is not a certified medical device or production-ready hospital management system.

The online demonstration uses simulated hardware events and browser-based demo data. It does not monitor actual hospital equipment.

The original Flask backend uses temporary in-memory records and requires authentication, secure persistent storage and further validation before real-world deployment.

Only fictional patient information should be entered into the demonstration.

---

**SmartCare — Smarter Hospitals, Better Patient Care.**

Built with innovation, research and teamwork by Team Destiny.
