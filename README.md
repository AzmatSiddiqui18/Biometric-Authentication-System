<div align="center">

<img src="./assets/biometric-authentication-system-banner.svg" alt="Biometric Authentication System project banner" width="100%"/>

</div>

<div align="center">

# Biometric Authentication System

**Flask face verification, anti-spoofing checks and incident monitoring.**

[![Python](https://img.shields.io/badge/Python-3.10-3776AB?logo=python&logoColor=white)](https://python.org/) [![Flask](https://img.shields.io/badge/Flask-Web_API-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/) [![OpenCV](https://img.shields.io/badge/OpenCV-Vision-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/) [![DeepFace](https://img.shields.io/badge/DeepFace-ArcFace-6A5ACD)](https://github.com/serengil/deepface)

<img src="https://skillicons.dev/icons?i=python,flask,opencv,html,css,js" alt="Python, Flask, OpenCV, HTML, CSS and JavaScript" />

</div>

## Features

- Multi-image face enrollment.
- DeepFace verification using ArcFace.
- Configurable image-based anti-spoofing heuristics.
- Reduced-cost mode for lower-quality cameras.
- Incident log and admin dashboard.
- SMTP notifications for selected events.

## Request flow

~~~text
Browser -> Flask
             +--> DeepFace / ArcFace verification
             +--> Anti-spoofing checks
             +--> Incident logging
             +--> SMTP notifications
~~~

## Authentication pipeline

![Biometric enrollment and verification pipeline](./screenshots/authentication-flow.svg)

## API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /enroll | Register a user |
| POST | /authenticate | Verify a face |
| POST | /anti_spoofing_analysis | Run anti-spoofing checks |
| GET | /admin/incidents | List incidents |
| GET | /admin/incidents/stats | Incident summary |
| POST | /admin/incidents/{id}/status | Update incident status |

## Run locally

**Requirements:** Python 3.10 recommended, webcam/IP camera, build tools for computer-vision dependencies.

~~~bash
git clone https://github.com/AzmatSiddiqui18/Biometric-Authentication-System.git
cd Biometric-Authentication-System
python -m venv .venv
~~~

Windows:

~~~powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
~~~

Linux/macOS:

~~~bash
source .venv/bin/activate
pip install -r requirements.txt
python main.py
~~~

Open http://localhost:5000 if the app starts on its configured default port.

## Configuration guides

- **config/incident_config.json.example** — incident response settings
- **docs/SMTP_SETUP_GUIDE.md** — email configuration
- **docs/ADVANCED_ANTI_SPOOFING_GUIDE.md** — anti-spoofing options
- **docs/LOW_QUALITY_CAMERA_GUIDE.md** — low-quality camera mode

## Project layout

~~~text
src/
├── app.py
├── anti_spoofing.py
├── incident_response.py
└── Templates/
    └── index.html
config/                 # Example configuration
docs/                   # Setup and feature guides
requirements.txt
~~~

**Security note:** anti-spoofing checks are heuristics, not a validated liveness detector. Protect biometric data, restrict admin routes, rate-limit authentication and test against print/replay attacks before any real deployment. Not intended as a production identity system.
