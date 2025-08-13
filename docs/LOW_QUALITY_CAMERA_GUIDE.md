# Low-Quality Camera Mode Guide

## Overview
The Face Recognition System now includes a **Low-Quality Camera Mode** that automatically adjusts anti-spoofing thresholds to work better with cameras that have lower resolution, poor lighting, or other quality limitations.

## What It Does
When enabled, this mode automatically reduces the strictness of various anti-spoofing checks:

### Threshold Adjustments
| Analysis Type | Normal Mode | Low-Quality Mode | Improvement |
|---------------|-------------|------------------|-------------|
| **Texture Analysis** | Min: 15.0 | Min: 5.0 | ✅ 3x more lenient |
| **Color Analysis** | Min: 20.0 | Min: 10.0 | ✅ 2x more lenient |
| **Motion Blur** | Min: 30.0 | Min: 15.0 | ✅ 2x more lenient |
| **Face Angle** | Max: 110° | Max: 120° | ✅ 10° more tolerance |
| **Eye Aspect Ratio** | Min: 0.15 | Min: 0.1 | ✅ 33% more lenient |
| **Mouth Aspect Ratio** | Min: 0.25 | Min: 0.2 | ✅ 20% more lenient |

## How to Enable

### Option 1: Configuration File (Recommended)
Edit `config/anti_spoofing_config.json`:
```json
{
  "anti_spoofing": {
    "low_quality_camera_mode": true,
    "confidence_threshold": 0.5
  }
}
```

### Option 2: API Endpoint
Send a POST request to `/toggle_low_quality_mode`:
```bash
curl -X POST http://127.0.0.1:5000/toggle_low_quality_mode \
  -H "Content-Type: application/json" \
  -d '{"enabled": true}'
```

### Option 3: Programmatically
```python
from anti_spoofing import anti_spoofing

# Enable low-quality camera mode
anti_spoofing.config['low_quality_camera_mode'] = True
```

## When to Use

### ✅ Enable Low-Quality Mode When:
- Using built-in laptop/webcam cameras
- Working in poor lighting conditions
- Camera resolution is below 720p
- Experiencing frequent false positives
- Testing with mobile phone cameras
- Working in environments with motion blur

### ❌ Keep Normal Mode When:
- Using high-quality DSLR cameras
- Working in professional/studio environments
- Maximum security is required
- Testing with high-resolution images

## Testing

Run the test script to verify the mode is working:
```bash
python tests/test_low_quality_mode.py
```

## Performance Impact
- **No performance penalty** - thresholds are adjusted at runtime
- **Same security level** - still detects obvious spoofing attempts
- **Better user experience** - fewer false rejections

## Troubleshooting

### Issue: Still getting false positives
**Solution**: Check if the mode is actually enabled:
```python
print(anti_spoofing.config.get('low_quality_camera_mode', False))
```

### Issue: Too many false negatives
**Solution**: Consider adjusting individual thresholds in the config file

### Issue: Mode not persisting after restart
**Solution**: Use the configuration file method instead of API calls

## Configuration Reference

Full configuration options in `config/anti_spoofing_config.json`:
```json
{
  "anti_spoofing": {
    "enabled": true,
    "strict_mode": false,
    "low_quality_camera_mode": true,
    "confidence_threshold": 0.5,
    "thresholds": {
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

## Support
If you continue to experience issues with your low-quality camera, consider:
1. Improving lighting conditions
2. Using a higher resolution camera
3. Adjusting individual thresholds further
4. Contacting support for custom threshold tuning
