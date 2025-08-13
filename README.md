# Face Recognition System (with Anti-Spoofing, Incident Response, Admin Dashboard, Email Alerts)

A secure face recognition system with:
- Face enrollment/authentication (DeepFace ArcFace)
- Anti-spoofing with low-quality camera mode (basic liveness)
- Incident response with email alerts and admin dashboard
- Web UI for end-to-end operation

## Features

- **Face Recognition**: DeepFace-based face recognition using ArcFace model
- **Advanced Anti-Spoofing**: Multiple detection techniques including texture analysis, 3D structure analysis, reflection detection, and more
- **Low-Quality Camera Mode**: Optimized settings for low-quality cameras, skipping intensive checks
- **Real-time Monitoring**: Incident tracking and security monitoring
- **Web Interface**: User-friendly web interface for enrollment and authentication
- **Security Logging**: Comprehensive logging for security analysis

## System Requirements

### Hardware Requirements
- **Minimum**: 4GB RAM, 2GB GPU memory
- **Recommended**: 8GB RAM, 4GB GPU memory
- **Camera**: Any webcam or IP camera

### Software Requirements
- **Python**: 3.10 recommended
- **Operating System**: Windows 10/11, Linux (Ubuntu 18.04+), macOS 10.14+

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd face-recognition-system
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configuration

#### Create config directory
```bash
mkdir config
```

#### Create anti_spoofing_config.json
```json
{
    "anti_spoofing": {
        "enabled": true,
        "strict_mode": false,
        "low_quality_camera_mode": false,
        "confidence_threshold": 0.5,
        "thresholds": {
            "texture_variance": 15.0,
            "color_variance": 20.0,
            "depth_variance": 0.0001,
            "reflection_threshold": 0.3,
            "motion_blur_threshold": 50.0,
            "face_angle_threshold": 85,
            "eye_aspect_ratio_range": [0.2, 0.4],
            "mouth_aspect_ratio_range": [0.3, 0.6],
            "low_quality_camera": {
                "texture_variance_min": 5.0,
                "color_variance_min": 10.0,
                "depth_variance_min": 0.00001,
                "reflection_threshold_max": 0.8,
                "motion_blur_threshold_min": 15.0,
                "face_angle_threshold_max": 120,
                "eye_aspect_ratio_min": 0.1,
                "mouth_aspect_ratio_min": 0.2
            }
        }
    }
}
```

### 5. Create Directory Structure
```bash
# Create necessary directories
mkdir logs
mkdir uploads
mkdir temp

# Create log files
touch logs/face_auth.log
touch logs/users.json
```

## Configuration

### Environment Variables
Set environment variables (optional overrides for SMTP):

```bash
# Email configuration (for incident alerts)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password

# Security settings
SECRET_KEY=your-secret-key-here
DEBUG=False
```

### Anti-Spoofing Configuration
The system uses a comprehensive anti-spoofing system with configurable parameters:

- **Low-Quality Camera Mode**: Reduces detection sensitivity for low-quality cameras
- **Strict Mode**: Enables all detection techniques for maximum security
- **Confidence Threshold**: Adjusts the confidence level for authentication

## Usage

### Starting the Application

#### Windows
```bash
# Using the provided batch file
start.bat

# Or manually
python main.py
```

#### Linux/macOS
```bash
# Using the provided shell script
chmod +x start.sh
./start.sh

# Or manually
python3 main.py
```

### Web Interface

1. **Open your browser** and navigate to `http://localhost:5000`
2. **User Enrollment**: Upload 3+ photos of the user for enrollment
3. **Authentication**: Upload a single photo for authentication
4. **Settings**: Toggle low-quality camera mode as needed

### API Endpoints

#### User Enrollment
```http
POST /enroll
Content-Type: multipart/form-data

Form Data:
- images[]: Multiple image files (minimum 3)
- user_id: Unique identifier for the user
- email: User email address (for alerts)
```

#### User Authentication
```http
POST /authenticate
Content-Type: multipart/form-data

Form Data:
- image: Single image file
- user_id: User identifier to authenticate against
```

#### Anti-Spoofing Analysis
```http
POST /anti_spoofing_analysis
Content-Type: multipart/form-data

Form Data:
- image: Image file to analyze
```

#### Toggle Low-Quality Mode
```http
POST /toggle_low_quality_mode
Content-Type: application/json

JSON Body:
{
    "enabled": true/false
}
```

#### Camera Mode Status
```http
GET /get_camera_mode
```

#### Admin Incidents API
```http
GET /admin/incidents?status=&severity=&type=&user_id=&limit=
POST /admin/incidents/{incident_id}/status   { "status": "RESOLVED" }
GET /admin/incidents/stats
POST /admin/maintenance/cleanup_incidents
POST /admin/maintenance/reset_database
```

## Advanced Configuration

### Low-Quality Camera Mode

When enabled, this mode performs ONLY a basic liveness check (fast) and skips advanced analyses.

### Threshold Tuning

Adjust thresholds in `config/anti_spoofing_config.json`:

- **texture_variance**: Lower values detect printed photos
- **color_variance**: Detects unnatural color patterns
- **depth_variance**: 3D structure validation
- **reflection_threshold**: Screen reflection detection
- **motion_blur_threshold**: Blur detection sensitivity

### Security & Incident Monitoring

The system logs all security events with IP address:
- Failed authentications
- Suspicious liveness detection
- Unknown face attempts
- System errors

Check `logs/face_auth.log` for detailed logs.

## Troubleshooting

### Common Issues

#### 1. Camera Not Detected
```bash
# Check camera availability
python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"
```

#### 2. Memory Issues
```bash
# Reduce batch size for enrollment
# Modify MIN_ENROLLMENT_PHOTOS in app.py
```

#### 3. Slow Performance
- Enable low-quality camera mode
- Reduce image resolution
- Close other applications using GPU

#### 4. Anti-Spoofing Too Sensitive
- Adjust thresholds in configuration
- Enable low-quality camera mode
- Check camera quality and lighting

### Debug Mode

Enable debug logging:
```bash
# Set debug environment variable
set DEBUG=True (Windows)
export DEBUG=True (Linux/macOS)

# Run with debug
python main.py
```

## Performance Optimization

### GPU Acceleration
```bash
# Install CUDA support
pip install tensorflow-gpu
# Ensure CUDA and cuDNN are properly configured
```

### Memory Management
- Use smaller image sizes
- Implement batch processing
- Regular cleanup of temp folders

## Security Best Practices

1. **Regular Updates**: Keep dependencies updated
2. **Access Control**: Implement proper user authentication
3. **Data Protection**: Encrypt sensitive user data
4. **Monitoring**: Regular review of security logs
5. **Backup**: Regular backup of user database

## Admin Dashboard
- Use the Admin tab in the UI to:
  - Filter incidents (status, severity, type, user)
  - View IP addresses of incidents
  - Update incident status (resolve/investigate/close)
  - View summary stats

## Email Alerts
- Enrollment success email is sent to the enrolled user
- Authentication success email is sent to the user
- Incident alerts can also be sent to security recipients (configure in `config/incident_config.json` or environment)
- Test SMTP: `python tests/test_smtp.py config/incident_config.json`

## Maintenance
- Reset databases: `POST /admin/maintenance/reset_database`
- Cleanup incidents per retention policy: `POST /admin/maintenance/cleanup_incidents`

## Notes
- Recommended Python 3.10 for TensorFlow/MediaPipe compatibility
- Ensure `logs/` exists (auto-created) and check `logs/face_auth.log` for runtime info/errors

## License
This project is provided as-is for educational and research purposes. Ensure compliance with local privacy laws and regulations.