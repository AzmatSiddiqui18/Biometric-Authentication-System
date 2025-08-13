import os
import json
import cv2
import numpy as np
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from deepface import DeepFace
from datetime import datetime
import logging
from pathlib import Path
import shutil
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import timedelta

from incident_response import incident_system, IncidentType, IncidentSeverity, IncidentStatus
from anti_spoofing import anti_spoofing


# Ensure logs directory exists before configuring logging
Path('logs').mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/face_auth.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


app = Flask(__name__, template_folder='Templates')
CORS(app)


# Constants
UPLOAD_FOLDER = 'uploads'
USERS_DB = 'logs/users.json'
TEMP_FOLDER = 'temp'
AUTH_THRESHOLD = 0.4
MIN_ENROLLMENT_PHOTOS = 3


# Create necessary directories
for folder in [UPLOAD_FOLDER, TEMP_FOLDER, 'logs']:
    Path(folder).mkdir(exist_ok=True)


# Initialize users database if it doesn't exist
if not os.path.exists(USERS_DB):
    with open(USERS_DB, 'w') as f:
        json.dump({}, f)


def load_users():
    with open(USERS_DB, 'r') as f:
        return json.load(f)


def save_users(users):
    with open(USERS_DB, 'w') as f:
        json.dump(users, f)

# Lockout management
LOCKS_DB = 'logs/locks.json'


def _ensure_locks_db():
    Path('logs').mkdir(exist_ok=True)
    if not os.path.exists(LOCKS_DB):
        with open(LOCKS_DB, 'w') as f:
            json.dump({}, f)


def load_locks():
    _ensure_locks_db()
    with open(LOCKS_DB, 'r') as f:
        return json.load(f)


def save_locks(locks):
    with open(LOCKS_DB, 'w') as f:
        json.dump(locks, f, indent=2)


def is_user_locked(user_id: str) -> bool:
    try:
        locks = load_locks()
        entry = locks.get(user_id)
        if not entry:
            return False
        locked_until = entry.get('locked_until')
        if not locked_until:
            return False
        return datetime.fromisoformat(locked_until) > datetime.now()
    except Exception:
        return False


def register_failed_attempt(user_id: str):
    locks = load_locks()
    entry = locks.get(user_id, {'failed_count': 0})
    entry['failed_count'] = int(entry.get('failed_count', 0)) + 1
    entry['last_failed_at'] = datetime.now().isoformat()
    locks[user_id] = entry
    save_locks(locks)
    return entry['failed_count']


def clear_failed_attempts(user_id: str):
    locks = load_locks()
    if user_id in locks:
        locks[user_id]['failed_count'] = 0
        locks[user_id]['last_failed_at'] = datetime.now().isoformat()
    else:
        locks[user_id] = {'failed_count': 0, 'last_failed_at': datetime.now().isoformat()}
    save_locks(locks)


def lock_user(user_id: str, duration_minutes: int):
    locks = load_locks()
    until = datetime.now() + timedelta(minutes=duration_minutes)
    entry = locks.get(user_id, {})
    entry['locked_until'] = until.isoformat()
    entry['failed_count'] = int(entry.get('failed_count', 0))
    locks[user_id] = entry
    save_locks(locks)


def get_user_image_folder(user_id):
    user_folder = os.path.join(UPLOAD_FOLDER, user_id)
    Path(user_folder).mkdir(exist_ok=True)
    return user_folder


def get_face_encoding(image_path):
    try:
        result = DeepFace.represent(image_path, model_name="ArcFace")
        if not result or not isinstance(result, list) or len(result) == 0:
            logger.error("No face detected in image")
            return None
        embedding = result[0].get("embedding")
        if embedding is None:
            logger.error("No embedding found in result")
            return None
        # Convert to numpy array and ensure it's 1D
        embedding = np.array(embedding, dtype=np.float32)
        if embedding.ndim > 1:
            embedding = embedding.flatten()
        # Normalize the embedding
        norm = np.linalg.norm(embedding)
        if norm == 0:
            logger.error("Zero norm embedding")
            return None
        embedding = embedding / norm
        return embedding
    except Exception as e:
        logger.error(f"Error getting face encoding: {str(e)}")
        return None


def _get_client_ip() -> str:
    try:
        if 'X-Forwarded-For' in request.headers:
            forwarded = request.headers.get('X-Forwarded-For', '')
            if forwarded:
                return forwarded.split(',')[0].strip()
        return request.remote_addr or ''
    except Exception:
        return ''


def _load_anti_spoofing_config():
    path = 'config/anti_spoofing_config.json'
    try:
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f)
    except Exception as e:
        logger.warning(f"Failed to read anti-spoofing config: {e}")
    return { 'anti_spoofing': { 'low_quality_camera_mode': False, 'confidence_threshold': 0.5 } }


def _save_anti_spoofing_config(cfg):
    Path('config').mkdir(exist_ok=True)
    with open('config/anti_spoofing_config.json', 'w') as f:
        json.dump(cfg, f, indent=2)


def _send_user_email(to_email: str, subject: str, body: str) -> bool:
    try:
        email_cfg = incident_system.alert_thresholds.get('email_alerts', {})
        if not email_cfg.get('enabled'):
            return False
        smtp_server = os.getenv('EMAIL_HOST', email_cfg.get('smtp_server'))
        smtp_port = int(os.getenv('EMAIL_PORT', email_cfg.get('smtp_port', 587)))
        sender_email = os.getenv('EMAIL_USER', email_cfg.get('sender_email'))
        sender_password = os.getenv('EMAIL_PASSWORD', email_cfg.get('sender_password'))
        if not (smtp_server and smtp_port and sender_email and sender_password and to_email):
            return False
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        logger.warning(f"User email send failed: {e}")
        return False


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/enroll', methods=['POST'])
def enroll():
    try:
        if 'images[]' not in request.files:
            return jsonify({'error': 'No images provided'}), 400

        files = request.files.getlist('images[]')
        user_id = request.form.get('user_id')
        user_email = request.form.get('email')

        if not user_id:
            return jsonify({'error': 'User ID is required'}), 400
        if not user_email:
            return jsonify({'error': 'User email is required'}), 400

        if len(files) < MIN_ENROLLMENT_PHOTOS:
            return jsonify({'error': f'At least {MIN_ENROLLMENT_PHOTOS} photos are required for enrollment'}), 400

        # Create user folder
        user_folder = get_user_image_folder(user_id)

        # Process each image
        embeddings = []
        image_paths = []

        for i, file in enumerate(files):
            try:
                # Save the uploaded image
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                image_path = os.path.join(user_folder, f"photo_{i+1}_{timestamp}.jpg")
                file.save(image_path)
                image_paths.append(image_path)

                # Anti-spoofing (low-quality mode will do basic liveness)
                is_live, message, _ = anti_spoofing.detect_spoofing(image_path)
                if not is_live:
                    # Cleanup on failure
                    for path in image_paths:
                        if os.path.exists(path):
                            os.remove(path)
                    incident_system.create_incident(
                        incident_type=IncidentType.SUSPICIOUS_LIVENESS,
                        severity=IncidentSeverity.MEDIUM,
                        description=f"Failed liveness during enrollment for {user_id}",
                        user_id=user_id,
                        ip_address=_get_client_ip(),
                        additional_data={'message': message}
                    )
                    return jsonify({'error': message}), 400

                # Get face encoding
                embedding = get_face_encoding(image_path)
                if embedding is not None and embedding.size > 0:
                    embeddings.append(embedding)
                else:
                    raise Exception("Invalid embedding generated")

            except Exception as e:
                # Cleanup on failure
                for path in image_paths:
                    if os.path.exists(path):
                        os.remove(path)
                return jsonify({'error': f'Failed to process image {i+1}: {str(e)}'}), 400

        if not embeddings:
            return jsonify({'error': 'Failed to generate valid face encodings'}), 400

        # Calculate average embedding
        avg_embedding = np.mean(embeddings, axis=0)
        avg_embedding = avg_embedding / np.linalg.norm(avg_embedding)

        # Save user data
        users = load_users()
        users[user_id] = {
            'embedding': avg_embedding.tolist(),
            'enrolled_at': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'num_photos': len(files),
            'image_paths': image_paths,
            'email': user_email
        }
        save_users(users)

        _send_user_email(
            to_email=user_email,
            subject='Enrollment successful',
            body=f'Hello {user_id}, your enrollment was successful on {datetime.now().isoformat()}.'
        )

        return jsonify({'message': 'User enrolled successfully'}), 200

    except Exception as e:
        logger.error(f"Enrollment error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/authenticate', methods=['POST'])
def authenticate():
    temp_path = None
    try:
        if 'image' not in request.files:
            logger.error("No image provided in request")
            return jsonify({'error': 'No image provided'}), 400

        file = request.files['image']
        if file.filename == '':
            logger.error("Empty filename in request")
            return jsonify({'error': 'No image selected'}), 400
        user_id_form = request.form.get('user_id')

        # Save the uploaded image temporarily
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        temp_path = os.path.join(TEMP_FOLDER, f"auth_{timestamp}.jpg")
        try:
            file.save(temp_path)
            logger.info(f"Saved temporary image to: {temp_path}")
        except Exception as e:
            logger.error(f"Failed to save image: {str(e)}")
            return jsonify({'error': 'Failed to save image'}), 500

        # Load users database
        try:
            users = load_users()
            if not users:
                logger.warning("No users found in database")
                return jsonify({'error': 'No users enrolled in the system'}), 404
        except Exception as e:
            logger.error(f"Failed to load users database: {str(e)}")
            return jsonify({'error': 'Failed to load users database'}), 500

        # Check lock status
        if user_id_form and is_user_locked(user_id_form):
            return jsonify({'authenticated': False, 'message': 'Account is locked. Please contact admin.'}), 423

        # Anti-spoofing
        try:
            is_live, message, _ = anti_spoofing.detect_spoofing(temp_path)
            if not is_live:
                logger.warning(f"Liveness check failed: {message}")
                incident_system.create_incident(
                    incident_type=IncidentType.SUSPICIOUS_LIVENESS,
                    severity=IncidentSeverity.MEDIUM,
                    description=f"Liveness failure during auth",
                    ip_address=_get_client_ip(),
                    additional_data={'message': message, 'user_id': user_id_form}
                )
                return jsonify({'error': message}), 400
        except Exception as e:
            logger.error(f"Liveness detection error: {str(e)}")
            return jsonify({'error': 'Failed to perform liveness detection'}), 500

        # Get face encoding
        try:
            current_embedding = get_face_encoding(temp_path)
            if current_embedding is None:
                logger.error("Failed to get face encoding")
                return jsonify({'error': 'Failed to process face encoding'}), 400
            logger.info(f"Successfully got face encoding with shape: {current_embedding.shape}")
        except Exception as e:
            logger.error(f"Face encoding error: {str(e)}")
            return jsonify({'error': 'Failed to process face encoding'}), 500

        # Compare with all stored embeddings
        best_match = None
        best_score = float('inf')
        match_scores = []
        for stored_user_id, user_data in users.items():
            try:
                stored_embedding = np.array(user_data['embedding'], dtype=np.float32)
                if current_embedding.shape != stored_embedding.shape:
                    logger.warning(
                        f"Shape mismatch for user {stored_user_id} - Current: {current_embedding.shape}, Stored: {stored_embedding.shape}"
                    )
                    continue
                similarity = np.dot(current_embedding, stored_embedding) / (
                    np.linalg.norm(current_embedding) * np.linalg.norm(stored_embedding)
                )
                distance = 1 - similarity
                match_scores.append((stored_user_id, distance))
                if distance < best_score:
                    best_score = distance
                    best_match = stored_user_id
            except Exception as e:
                logger.error(f"Error comparing with user {stored_user_id}: {str(e)}")
                continue

        if not best_match:
            logger.warning("No valid matches found")
            incident_system.create_incident(
                incident_type=IncidentType.FAILED_AUTHENTICATION,
                severity=IncidentSeverity.MEDIUM,
                description="No matching user found",
                ip_address=_get_client_ip()
            )
            # Count toward lockout if user_id was provided
            if user_id_form:
                failed = register_failed_attempt(user_id_form)
                threshold = incident_system.alert_thresholds.get('auto_lockout', {}).get('threshold', 5)
                duration = incident_system.alert_thresholds.get('auto_lockout', {}).get('duration_minutes', 30)
                if failed >= threshold:
                    lock_user(user_id_form, duration)
                    incident_system.create_incident(
                        incident_type=IncidentType.ACCOUNT_LOCKOUT,
                        severity=IncidentSeverity.HIGH,
                        description=f"Account lockout triggered for user {user_id_form}",
                        user_id=user_id_form,
                        ip_address=_get_client_ip(),
                        additional_data={'failed_attempts': failed, 'lock_minutes': duration}
                    )
            return jsonify({'authenticated': False, 'message': 'No matching user found'}), 401

        match_scores.sort(key=lambda x: x[1])
        if best_score <= AUTH_THRESHOLD:
            logger.info(
                f"Authentication successful for user: {best_match} with score: {1-best_score:.4f}"
            )
            # Reset failed counter on success
            if user_id_form:
                clear_failed_attempts(user_id_form)
            user_email = users.get(best_match, {}).get('email')
            if user_email:
                _send_user_email(
                    to_email=user_email,
                    subject='Authentication successful',
                    body=f'Hello {best_match}, you authenticated successfully on {datetime.now().isoformat()}.'
                )
            return jsonify({
                'authenticated': True,
                'user_id': best_match,
                'confidence': 1 - best_score,
                'all_matches': [{'user_id': uid, 'confidence': 1 - dist} for uid, dist in match_scores[:3]]
            }), 200
        else:
            logger.warning(
                f"Authentication failed - Best match {best_match} with distance {best_score:.4f} exceeds threshold {AUTH_THRESHOLD}"
            )
            incident_system.create_incident(
                incident_type=IncidentType.FAILED_AUTHENTICATION,
                severity=IncidentSeverity.MEDIUM,
                description=f"Failed authentication for {best_match}",
                user_id=best_match,
                ip_address=_get_client_ip(),
                additional_data={'confidence': float(1 - best_score)}
            )
            # Lockout after N consecutive failures
            if user_id_form:
                failed = register_failed_attempt(user_id_form)
                threshold = incident_system.alert_thresholds.get('auto_lockout', {}).get('threshold', 5)
                duration = incident_system.alert_thresholds.get('auto_lockout', {}).get('duration_minutes', 30)
                if failed >= threshold:
                    lock_user(user_id_form, duration)
                    incident_system.create_incident(
                        incident_type=IncidentType.ACCOUNT_LOCKOUT,
                        severity=IncidentSeverity.HIGH,
                        description=f"Account lockout triggered for user {user_id_form}",
                        user_id=user_id_form,
                        ip_address=_get_client_ip(),
                        additional_data={'failed_attempts': failed, 'lock_minutes': duration}
                    )
            return jsonify({
                'authenticated': False,
                'message': 'Face not recognized',
                'best_match': best_match,
                'confidence': 1 - best_score,
                'all_matches': [{'user_id': uid, 'confidence': 1 - dist} for uid, dist in match_scores[:3]]
            }), 401
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception as e:
                logger.warning(f"Failed to remove temporary file: {e}")


@app.route('/delete_user', methods=['POST'])
def delete_user():
    try:
        data = request.get_json(silent=True) or {}
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({'error': 'User ID is required'}), 400

        users = load_users()
        if user_id not in users:
            return jsonify({'error': 'User not found'}), 404

        # Delete user's image folder
        user_folder = get_user_image_folder(user_id)
        if os.path.exists(user_folder):
            shutil.rmtree(user_folder)

        # Remove user from database
        del users[user_id]
        save_users(users)

        return jsonify({'message': 'User deleted successfully'}), 200

    except Exception as e:
        logger.error(f"Delete user error: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/get_camera_mode', methods=['GET'])
def get_camera_mode():
    cfg = _load_anti_spoofing_config()
    enabled = bool(cfg.get('anti_spoofing', {}).get('low_quality_camera_mode', False))
    return jsonify({'enabled': enabled}), 200


@app.route('/toggle_low_quality_mode', methods=['POST'])
def toggle_low_quality_mode():
    data = request.get_json(silent=True) or {}
    enabled = bool(data.get('enabled', False))
    cfg = _load_anti_spoofing_config()
    if 'anti_spoofing' not in cfg:
        cfg['anti_spoofing'] = {}
    cfg['anti_spoofing']['low_quality_camera_mode'] = enabled
    _save_anti_spoofing_config(cfg)
    # Update in-memory instance
    anti_spoofing.config = cfg
    return jsonify({'message': f'Low-quality camera mode set to {enabled}'}), 200


@app.route('/anti_spoofing_analysis', methods=['POST'])
def anti_spoofing_analysis():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image provided'}), 400
        file = request.files['image']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
        temp_path = os.path.join(TEMP_FOLDER, f"temp_analysis_{timestamp}.jpg")
        file.save(temp_path)
        try:
            is_live, message, detailed_results = anti_spoofing.detect_spoofing(temp_path)
            if not is_live:
                incident_system.create_incident(
                    incident_type=IncidentType.SUSPICIOUS_LIVENESS,
                    severity=IncidentSeverity.HIGH,
                    description="Anti-spoofing analysis detected potential spoofing",
                    ip_address=_get_client_ip(),
                    additional_data={'detailed_results': detailed_results}
                )
            confidence = float(detailed_results.get('overall_score', {}).get('confidence', 0.0)) if isinstance(detailed_results, dict) else 0.0
            return jsonify({
                'is_live': is_live,
                'message': message,
                'confidence': confidence,
                'detailed_results': detailed_results
            }), 200
        finally:
            try:
                os.remove(temp_path)
            except Exception:
                pass
    except Exception as e:
        logger.error(f"Anti-spoofing analysis error: {e}")
        return jsonify({'error': str(e)}), 500


# Admin incidents APIs
@app.route('/admin/incidents', methods=['GET'])
def list_incidents():
    try:
        status_param = request.args.get('status')
        sev_param = request.args.get('severity')
        type_param = request.args.get('type')
        user_id = request.args.get('user_id')
        limit = int(request.args.get('limit', 100))
        status_enum = IncidentStatus(status_param) if status_param in {s.value for s in IncidentStatus} else None
        severity_enum = IncidentSeverity(sev_param) if sev_param in {s.value for s in IncidentSeverity} else None
        type_enum = IncidentType(type_param) if type_param in {t.value for t in IncidentType} else None
        data = incident_system.get_incidents(
            status=status_enum,
            severity=severity_enum,
            incident_type=type_enum,
            user_id=user_id,
            limit=limit
        )
        return jsonify({'incidents': data}), 200
    except Exception as e:
        logger.error(f"Error listing incidents: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/incidents/<incident_id>/status', methods=['POST'])
def update_incident_status(incident_id: str):
    try:
        payload = request.get_json(silent=True) or {}
        status_str = payload.get('status')
        notes = payload.get('resolution_notes')
        assigned_to = payload.get('assigned_to')
        if status_str not in {s.value for s in IncidentStatus}:
            return jsonify({'error': 'Invalid status'}), 400
        ok = incident_system.update_incident_status(
            incident_id=incident_id,
            status=IncidentStatus(status_str),
            resolution_notes=notes,
            assigned_to=assigned_to
        )
        if not ok:
            return jsonify({'error': 'Incident not found'}), 404
        return jsonify({'message': 'Incident status updated'}), 200
    except Exception as e:
        logger.error(f"Error updating incident status: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/incidents/stats', methods=['GET'])
def incident_stats():
    try:
        stats = incident_system.get_incident_statistics()
        return jsonify(stats), 200
    except Exception as e:
        logger.error(f"Error getting incident stats: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/maintenance/cleanup_incidents', methods=['POST'])
def cleanup_incidents():
    try:
        incident_system._cleanup_old_incidents()
        return jsonify({'message': 'Cleanup executed'}), 200
    except Exception as e:
        logger.error(f"Error cleaning incidents: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/maintenance/reset_database', methods=['POST'])
def reset_database():
    try:
        with open(USERS_DB, 'w') as f:
            json.dump({}, f)
        with open(incident_system.incidents_db, 'w') as f:
            json.dump([], f)
        return jsonify({'message': 'User and incident databases reset'}), 200
    except Exception as e:
        logger.error(f"Error resetting databases: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/maintenance/full_reset', methods=['POST'])
def full_system_reset():
    try:
        # Purge folders
        for folder in [UPLOAD_FOLDER, TEMP_FOLDER]:
            if os.path.exists(folder):
                shutil.rmtree(folder, ignore_errors=True)
            Path(folder).mkdir(exist_ok=True)
        # Clean logs
        Path('logs').mkdir(exist_ok=True)
        for name in os.listdir('logs'):
            path = os.path.join('logs', name)
            try:
                if os.path.isfile(path):
                    if name == 'face_auth.log' or name == 'logs/face_auth.log':
                        open(path, 'w').close()
                    else:
                        os.remove(path)
                elif os.path.isdir(path):
                    shutil.rmtree(path, ignore_errors=True)
            except Exception as e:
                logger.warning(f'Error cleaning log entry {path}: {e}')
        # Recreate empty DBs
        with open(USERS_DB, 'w') as f:
            json.dump({}, f)
        with open(incident_system.incidents_db, 'w') as f:
            json.dump([], f)
        return jsonify({'message': 'Full system reset complete'}), 200
    except Exception as e:
        logger.error(f'Full reset error: {e}')
        return jsonify({'error': str(e)}), 500


@app.route('/admin/locks', methods=['GET'])
def list_locks():
    try:
        locks = load_locks()
        items = []
        for user_id, entry in locks.items():
            locked_until = entry.get('locked_until')
            is_locked = False
            if locked_until:
                try:
                    is_locked = datetime.fromisoformat(locked_until) > datetime.now()
                except Exception:
                    is_locked = False
            items.append({
                'user_id': user_id,
                'failed_count': int(entry.get('failed_count', 0)),
                'locked_until': locked_until,
                'is_locked': is_locked
            })
        # Sort locked first, then failed_count desc
        items.sort(key=lambda x: (not x['is_locked'], -x['failed_count']))
        return jsonify({'locks': items}), 200
    except Exception as e:
        logger.error(f"Error listing locks: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/admin/locks/unlock', methods=['POST'])
def unlock_user():
    try:
        data = request.get_json(silent=True) or {}
        user_id = data.get('user_id')
        if not user_id:
            return jsonify({'error': 'User ID is required'}), 400
        locks = load_locks()
        if user_id in locks:
            locks[user_id]['failed_count'] = 0
            locks[user_id]['locked_until'] = None
            locks[user_id]['last_failed_at'] = datetime.now().isoformat()
            save_locks(locks)
        return jsonify({'message': f'User {user_id} unlocked'}), 200
    except Exception as e:
        logger.error(f"Error unlocking user: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)


