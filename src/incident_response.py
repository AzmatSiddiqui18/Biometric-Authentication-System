import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any
import os
from pathlib import Path
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
import time


# Configure logging for incident response
incident_logger = logging.getLogger('incident_response')
incident_logger.setLevel(logging.INFO)


class IncidentSeverity(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentType(Enum):
    FAILED_AUTHENTICATION = "FAILED_AUTHENTICATION"
    MULTIPLE_FAILED_ATTEMPTS = "MULTIPLE_FAILED_ATTEMPTS"
    SUSPICIOUS_LIVENESS = "SUSPICIOUS_LIVENESS"
    UNKNOWN_FACE_DETECTED = "UNKNOWN_FACE_DETECTED"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"
    BRUTE_FORCE_ATTEMPT = "BRUTE_FORCE_ATTEMPT"
    SUSPICIOUS_ACTIVITY = "SUSPICIOUS_ACTIVITY"
    ACCOUNT_LOCKOUT = "ACCOUNT_LOCKOUT"
    DATA_BREACH_ATTEMPT = "DATA_BREACH_ATTEMPT"


class IncidentStatus(Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class IncidentResponse:
    def __init__(self, config_file: str = "config/incident_config.json") -> None:
        self.config_file = config_file
        self.incidents_db = "logs/incidents.json"
        self.alert_thresholds = self._load_config()
        self.incidents = self._load_incidents()
        self.lock = threading.Lock()

        self._init_incident_db()

        # Background monitoring
        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._background_monitoring, daemon=True)
        self.monitor_thread.start()

    def _load_config(self) -> Dict[str, Any]:
        default_config = {
            "failed_auth_threshold": 3,
            "time_window_minutes": 15,
            "liveness_failure_threshold": 2,
            "suspicious_activity_threshold": 5,
            "email_alerts": {
                "enabled": False,
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "sender_email": "",
                "sender_password": "",
                "recipient_emails": []
            },
            "auto_lockout": {
                "enabled": True,
                "duration_minutes": 30,
                "threshold": 5
            },
            "notification_channels": ["log", "email"],
            "retention_days": 90
        }
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    cfg = json.load(f)
                # Merge shallow with defaults
                for k, v in default_config.items():
                    if k not in cfg:
                        cfg[k] = v
                return cfg
            else:
                Path(os.path.dirname(self.config_file) or '.').mkdir(exist_ok=True)
                with open(self.config_file, 'w') as f:
                    json.dump(default_config, f, indent=2)
                return default_config
        except Exception as e:
            incident_logger.error(f"Error loading incident config: {e}")
            return default_config

    def _init_incident_db(self) -> None:
        Path('logs').mkdir(exist_ok=True)
        if not os.path.exists(self.incidents_db):
            with open(self.incidents_db, 'w') as f:
                json.dump([], f)

    def _load_incidents(self) -> List[Dict[str, Any]]:
        try:
            with open(self.incidents_db, 'r') as f:
                return json.load(f)
        except Exception as e:
            incident_logger.error(f"Error loading incidents: {e}")
            return []

    def _save_incidents(self) -> None:
        try:
            with open(self.incidents_db, 'w') as f:
                json.dump(self.incidents, f, indent=2)
        except Exception as e:
            incident_logger.error(f"Error saving incidents: {e}")

    def create_incident(
        self,
        incident_type: IncidentType,
        severity: IncidentSeverity,
        description: str,
        user_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        additional_data: Optional[Dict] = None
    ) -> str:
        with self.lock:
            incident_id = f"INC_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.incidents)}"
            incident = {
                "incident_id": incident_id,
                "timestamp": datetime.now().isoformat(),
                "type": incident_type.value,
                "severity": severity.value,
                "status": IncidentStatus.OPEN.value,
                "description": description,
                "user_id": user_id,
                "ip_address": ip_address,
                "additional_data": additional_data or {},
                "resolved_at": None,
                "resolution_notes": None,
                "assigned_to": None
            }
            self.incidents.append(incident)
            self._save_incidents()

            incident_logger.warning(
                f"INCIDENT CREATED: {incident_id} - {incident_type.value} - {severity.value}"
            )

            self._check_immediate_response(incident)
            return incident_id

    def _check_immediate_response(self, incident: Dict[str, Any]) -> None:
        itype = incident["type"]
        if itype == IncidentType.MULTIPLE_FAILED_ATTEMPTS.value:
            self._handle_multiple_failed_attempts(incident)
        elif itype == IncidentType.SUSPICIOUS_LIVENESS.value:
            self._handle_suspicious_liveness(incident)
        elif itype == IncidentType.BRUTE_FORCE_ATTEMPT.value:
            self._handle_brute_force_attempt(incident)
        elif itype == IncidentType.DATA_BREACH_ATTEMPT.value:
            self._handle_critical_incident(incident)

    def _handle_multiple_failed_attempts(self, incident: Dict[str, Any]) -> None:
        user_id = incident.get("user_id")
        if user_id and self.alert_thresholds["auto_lockout"]["enabled"]:
            incident_logger.warning(f"Account lockout triggered for user: {user_id}")
            self._send_alert(incident, "Account lockout triggered due to multiple failed attempts")

    def _handle_suspicious_liveness(self, incident: Dict[str, Any]) -> None:
        incident_logger.warning(f"Suspicious liveness detection: {incident['description']}")
        self._send_alert(incident, "Suspicious liveness detection - possible spoofing attempt")

    def _handle_brute_force_attempt(self, incident: Dict[str, Any]) -> None:
        incident_logger.critical(f"Brute force attack detected: {incident['description']}")
        self._send_alert(incident, "CRITICAL: Brute force attack detected", priority="high")

    def _handle_critical_incident(self, incident: Dict[str, Any]) -> None:
        incident_logger.critical(f"CRITICAL INCIDENT: {incident['description']}")
        self._send_alert(incident, "CRITICAL INCIDENT DETECTED", priority="critical")

    def _send_alert(self, incident: Dict[str, Any], message: str, priority: str = "normal") -> None:
        try:
            incident_logger.info(f"ALERT: {message} - Incident: {incident['incident_id']}")
            email_cfg = self.alert_thresholds.get("email_alerts", {})
            if email_cfg.get("enabled") and email_cfg.get("sender_email"):
                self._send_email_alert(incident, message, priority)
        except Exception as e:
            incident_logger.error(f"Error sending alert: {e}")

    def _send_email_alert(self, incident: Dict[str, Any], message: str, priority: str) -> None:
        try:
            email_config = self.alert_thresholds["email_alerts"]
            smtp_server = os.getenv('EMAIL_HOST', email_config.get('smtp_server'))
            smtp_port = int(os.getenv('EMAIL_PORT', email_config.get('smtp_port', 587)))
            sender_email = os.getenv('EMAIL_USER', email_config.get('sender_email'))
            sender_password = os.getenv('EMAIL_PASSWORD', email_config.get('sender_password'))
            recipients = email_config.get('recipient_emails', [])

            if not (smtp_server and smtp_port and sender_email and sender_password and recipients):
                incident_logger.warning("Email alert not sent: SMTP config or recipients missing")
                return

            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = ", ".join(recipients)
            msg['Subject'] = f"[{priority.upper()}] Security Incident: {incident['type']}"

            body = f"""
            Security Incident Alert

            Incident ID: {incident['incident_id']}
            Type: {incident['type']}
            Severity: {incident['severity']}
            Timestamp: {incident['timestamp']}
            Description: {incident['description']}

            User ID: {incident.get('user_id', 'N/A')}
            IP Address: {incident.get('ip_address', 'N/A')}

            Details:
            {message}
            """
            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
            server.quit()

            incident_logger.info(f"Email alert sent for incident: {incident['incident_id']}")
        except Exception as e:
            incident_logger.error(f"Email alert error: {e}")

    def get_incidents(
        self,
        status: Optional[IncidentStatus] = None,
        severity: Optional[IncidentSeverity] = None,
        incident_type: Optional[IncidentType] = None,
        user_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        with self.lock:
            filtered = self.incidents.copy()
            if status:
                filtered = [i for i in filtered if i["status"] == status.value]
            if severity:
                filtered = [i for i in filtered if i["severity"] == severity.value]
            if incident_type:
                filtered = [i for i in filtered if i["type"] == incident_type.value]
            if user_id:
                filtered = [i for i in filtered if i.get("user_id") == user_id]
            filtered.sort(key=lambda x: x["timestamp"], reverse=True)
            return filtered[:limit]

    def update_incident_status(
        self,
        incident_id: str,
        status: IncidentStatus,
        resolution_notes: Optional[str] = None,
        assigned_to: Optional[str] = None
    ) -> bool:
        with self.lock:
            for inc in self.incidents:
                if inc["incident_id"] == incident_id:
                    inc["status"] = status.value
                    inc["resolved_at"] = datetime.now().isoformat() if status == IncidentStatus.RESOLVED else None
                    inc["resolution_notes"] = resolution_notes
                    inc["assigned_to"] = assigned_to
                    self._save_incidents()
                    incident_logger.info(f"Incident {incident_id} status updated to {status.value}")
                    return True
            return False

    def get_incident_statistics(self) -> Dict[str, Any]:
        with self.lock:
            total = len(self.incidents)
            open_count = len([i for i in self.incidents if i["status"] == IncidentStatus.OPEN.value])
            critical_count = len([i for i in self.incidents if i["severity"] == IncidentSeverity.CRITICAL.value])
            type_counts: Dict[str, int] = {}
            severity_counts: Dict[str, int] = {}
            for i in self.incidents:
                type_counts[i["type"]] = type_counts.get(i["type"], 0) + 1
                severity_counts[i["severity"]] = severity_counts.get(i["severity"], 0) + 1
            last_24h = len([i for i in self.incidents if datetime.fromisoformat(i["timestamp"]) > datetime.now() - timedelta(days=1)])
            return {
                "total_incidents": total,
                "open_incidents": open_count,
                "critical_incidents": critical_count,
                "type_distribution": type_counts,
                "severity_distribution": severity_counts,
                "last_24_hours": last_24h
            }

    def _background_monitoring(self) -> None:
        while self.monitoring_active:
            try:
                self._analyze_patterns()
                self._cleanup_old_incidents()
                time.sleep(60)
            except Exception as e:
                incident_logger.error(f"Background monitoring error: {e}")
                time.sleep(60)

    def _analyze_patterns(self) -> None:
        try:
            window_minutes = self.alert_thresholds.get("time_window_minutes", 15)
            recent = [i for i in self.incidents if datetime.fromisoformat(i["timestamp"]) > datetime.now() - timedelta(minutes=window_minutes)]
            user_attempts: Dict[str, int] = {}
            ip_attempts: Dict[str, int] = {}
            for inc in recent:
                if inc["type"] == IncidentType.FAILED_AUTHENTICATION.value:
                    if inc.get("user_id"):
                        user_attempts[inc["user_id"]] = user_attempts.get(inc["user_id"], 0) + 1
                    if inc.get("ip_address"):
                        ip_attempts[inc["ip_address"]] = ip_attempts.get(inc["ip_address"], 0) + 1
            # Multiple failed attempts
            threshold = self.alert_thresholds.get("failed_auth_threshold", 3)
            for uid, cnt in user_attempts.items():
                if cnt >= threshold:
                    exists = [i for i in recent if i["type"] == IncidentType.MULTIPLE_FAILED_ATTEMPTS.value and i.get("user_id") == uid]
                    if not exists:
                        self.create_incident(
                            incident_type=IncidentType.MULTIPLE_FAILED_ATTEMPTS,
                            severity=IncidentSeverity.HIGH,
                            description=f"Multiple failed authentication attempts for user {uid}",
                            user_id=uid,
                            additional_data={"failed_attempts": cnt}
                        )
            # Suspicious IP activity
            ip_thresh = self.alert_thresholds.get("suspicious_activity_threshold", 5)
            for ip, cnt in ip_attempts.items():
                if cnt >= ip_thresh:
                    exists = [i for i in recent if i["type"] == IncidentType.SUSPICIOUS_ACTIVITY.value and i.get("ip_address") == ip]
                    if not exists:
                        self.create_incident(
                            incident_type=IncidentType.SUSPICIOUS_ACTIVITY,
                            severity=IncidentSeverity.MEDIUM,
                            description=f"Suspicious activity from IP {ip}",
                            ip_address=ip,
                            additional_data={"activity_count": cnt}
                        )
        except Exception as e:
            incident_logger.error(f"Pattern analysis error: {e}")

    def _cleanup_old_incidents(self) -> None:
        try:
            retention_days = int(self.alert_thresholds.get("retention_days", 90))
            cutoff = datetime.now() - timedelta(days=retention_days)
            with self.lock:
                original = len(self.incidents)
                self.incidents = [i for i in self.incidents if datetime.fromisoformat(i["timestamp"]) > cutoff]
                if len(self.incidents) < original:
                    self._save_incidents()
                    incident_logger.info(f"Cleaned up {original - len(self.incidents)} old incidents")
        except Exception as e:
            incident_logger.error(f"Cleanup error: {e}")

    def stop_monitoring(self) -> None:
        self.monitoring_active = False
        if self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)


# Global incident response instance
incident_system = IncidentResponse()


