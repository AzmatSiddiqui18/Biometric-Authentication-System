# Biometric Authentication System — Face Verification & Incident Monitoring

A Python/Flask face-authentication application that combines DeepFace-based face matching with configurable anti-spoofing checks, a browser interface and an incident-monitoring workflow.

The project is structured as a local web application: users enroll face samples, submit an image for authentication and administrators review recorded security events.

## Capabilities

- **Face enrollment:** register a user with multiple face images.
- **Face verification:** compare a submitted face against an enrolled identity using DeepFace and the ArcFace model.
- **Anti-spoofing checks:** configurable checks covering image texture, colour variation, depth-related signals, reflections, motion blur and facial geometry.
- **Low-quality camera mode:** a reduced-cost path for cameras where advanced checks are unreliable or too expensive.
- **Incident monitoring:** record failed authentication, suspicious liveness results, unknown-face attempts and system errors.
- **Admin dashboard:** filter and review incidents, inspect summary statistics and update incident status.
- **Email notifications:** SMTP-based enrollment/authentication notifications and incident alerts.

## Architecture

```text
Browser
  |
  v
Flask application (src/app.py)
  |
  +--> Face verification (DeepFace / ArcFace)
  |
  +--> Anti-spoofing analysis (src/anti_spoofing.py)
  |
  +--> Incident response (src/incident_response.py)
  |       |
  |       +--> Incident records / logs
  |       +--> SMTP notifications
  |
  v
Enrollment, authentication and admin UI
```

## API surface

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/enroll` | Enroll a user with multiple images |
| POST | `/authenticate` | Authenticate a submitted image |
| POST | `/anti_spoofing_analysis` | Run anti-spoofing analysis |
| POST | `/toggle_low_quality_mode` | Toggle reduced-cost camera mode |
| GET | `/get_camera_mode` | Read current camera mode |
| GET | `/admin/incidents` | Filter incident records |
| GET | `/admin/incidents/stats` | Retrieve incident summary |
| POST | `/admin/incidents/{incident_id}/status` | Update incident status |

## Stack

- Python
- Flask and Flask-CORS
- DeepFace with ArcFace
- OpenCV
- MediaPipe and MTCNN dependencies
- JSON-based incident/configuration storage
- SMTP email delivery
- HTML/CSS/JavaScript web interface

## Screenshots

No screenshot files are currently committed in the repository. Add real captures of enrollment, successful/failed authentication and the admin incident dashboard when available. The template source is present at `src/Templates/index.html`.

## Local setup

### Requirements

- Python 3.10 recommended
- Webcam or IP camera
- Build tools required by dlib / computer-vision dependencies
- SMTP credentials only if email notifications are to be tested

Create and activate a virtual environment:

```bash
git clone https://github.com/AzmatSiddiqui18/Biometric-Authentication-System.git
cd Biometric-Authentication-System
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Linux/macOS:

```bash
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Open `http://localhost:5000` if the Flask server starts on its configured default port.

Configure SMTP and security settings using environment variables or the example configuration files. Use an application-specific SMTP password; do not commit credentials.

## Configuration and documentation

- `config/incident_config.json.example` — incident-response configuration template.
- `docs/ADVANCED_ANTI_SPOOFING_GUIDE.md` — anti-spoofing configuration notes.
- `docs/LOW_QUALITY_CAMERA_GUIDE.md` — reduced-quality camera mode.
- `docs/SMTP_SETUP_GUIDE.md` — mail delivery setup.
- `PROJECT_STRUCTURE.md` — source layout.

## Security and evaluation notes

Anti-spoofing heuristics are not equivalent to a validated liveness detector. Texture, reflection and geometry checks can fail under different devices, lighting and attack conditions. Before real deployment, test against printed photos, screen replays and varied camera quality; measure false-accept and false-reject rates; protect biometric templates and incident records; restrict admin endpoints; add rate limiting; and use HTTPS.

This repository is an engineering prototype and should not be used as a production identity system without independent security and biometric evaluation.
