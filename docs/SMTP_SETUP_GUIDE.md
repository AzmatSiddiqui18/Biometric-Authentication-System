# SMTP Setup Guide for Incident Response System

This guide will help you configure SMTP email alerts for your Face Recognition System's incident response system.

## 🚀 Quick Start (Gmail)

### 1. Enable 2-Factor Authentication
- Go to [Google Account Settings](https://myaccount.google.com/)
- Navigate to Security → 2-Step Verification
- Enable if not already active

### 2. Generate App Password
- In 2-Step Verification, click "App passwords"
- Select "Mail" and "Other (Custom name)"
- Name it "Face Recognition System"
- Copy the 16-character password

### 3. Update Configuration
Edit `incident_config.json` or set environment variables (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USER`, `EMAIL_PASSWORD`):

```json
"email_alerts": {
  "enabled": true,
  "smtp_server": "smtp.gmail.com",
  "smtp_port": 587,
  "sender_email": "your-email@gmail.com",
  "sender_password": "your-16-char-app-password",
  "recipient_emails": ["admin@yourcompany.com", "security@yourcompany.com"]
}
```

### 4. Test Configuration
```bash
python test_smtp.py
```

## 📧 Email Provider Configurations

### Gmail
```json
"smtp_server": "smtp.gmail.com",
"smtp_port": 587,
"use_tls": true
```

### Outlook/Hotmail
```json
"smtp_server": "smtp-mail.outlook.com",
"smtp_port": 587,
"use_tls": true
```

### Yahoo
```json
"smtp_server": "smtp.mail.yahoo.com",
"smtp_port": 587,
"use_tls": true
```

### Custom SMTP Server
```json
"smtp_server": "mail.yourcompany.com",
"smtp_port": 587,
"use_tls": true
```

## 🔧 Configuration Options

### Email Alert Settings
- `enabled`: Set to `true` to enable email alerts
- `smtp_server`: Your SMTP server address
- `smtp_port`: SMTP port (usually 587 for TLS, 465 for SSL)
- `sender_email`: Email address sending alerts
- `sender_password`: Password or app password
- `recipient_emails`: Array of email addresses to receive alerts

### Alert Thresholds
- `failed_auth_threshold`: Number of failed attempts before alert
- `time_window_minutes`: Time window for pattern analysis
- `liveness_failure_threshold`: Liveness detection failures before alert

## 🧪 Testing Your Setup

### 1. Run the Test Script
```bash
python test_smtp.py
```

### 2. Check for Success
✅ You should see:
- Connection successful
- Authentication successful
- Test email sent
- Confirmation message

### 3. Verify Email Received
Check your recipient email for the test message.

## 🚨 Troubleshooting

### Authentication Failed
- **Gmail**: Use App Password, not regular password
- **Outlook**: Check if "Less secure apps" is enabled
- **Custom**: Verify username/password with your email provider

### Connection Failed
- Check firewall settings
- Verify SMTP server and port
- Ensure network connectivity

### Email Not Received
- Check spam/junk folder
- Verify recipient email addresses
- Check sender email reputation

## 📋 Security Best Practices

### 1. Use App Passwords
- Never use your main account password
- Generate unique app passwords for each service
- Rotate passwords regularly

### 2. Limit Recipients
- Only send alerts to authorized personnel
- Use distribution lists for team notifications
- Avoid sending to personal email addresses

### 3. Monitor Alerts
- Review alert logs regularly
- Investigate false positives
- Update thresholds based on usage patterns

## 🔄 Advanced Configuration

### Custom Email Templates
You can modify the email format in `incident_response.py`:

```python
def _send_email_alert(self, incident, message, priority):
    # Customize email body format
    body = f"""
    🚨 Security Alert
    
    Priority: {priority.upper()}
    Incident: {incident['type']}
    Time: {incident['timestamp']}
    
    {message}
    
    Details: {incident['description']}
    """
```

### Rate Limiting
Add rate limiting to prevent email spam:

```json
"email_alerts": {
  "rate_limit": {
    "max_emails_per_hour": 10,
    "max_emails_per_day": 50
  }
}
```

## 📱 Mobile Notifications

Consider integrating with:
- **Slack**: For team notifications
- **Microsoft Teams**: Enterprise collaboration
- **Discord**: Community alerts
- **SMS**: Critical incident alerts

## 🎯 Next Steps

1. ✅ Configure SMTP settings
2. ✅ Test email functionality
3. ✅ Enable email alerts
4. ✅ Test incident response
5. ✅ Monitor and adjust thresholds

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review your email provider's SMTP documentation
3. Verify network and firewall settings
4. Test with the provided test script

---

**Note**: Keep your SMTP credentials secure and never commit them to version control. Consider using environment variables for production deployments.

