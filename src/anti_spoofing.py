import cv2
import numpy as np
import mediapipe as mp
from typing import Tuple, Dict, Any
import logging
from scipy.spatial import Delaunay
import os
import json

logger = logging.getLogger(__name__)


DEFAULT_THRESHOLDS = {
    'texture_variance': 15.0,
    'color_variance': 20.0,
    'depth_variance': 0.0001,
    'reflection_threshold': 0.3,
    'motion_blur_threshold': 50.0,
    'face_angle_threshold': 85,
    'eye_aspect_ratio_range': (0.2, 0.4),
    'mouth_aspect_ratio_range': (0.3, 0.6),
    'low_quality_camera': {
        'texture_variance_min': 5.0,
        'color_variance_min': 10.0,
        'depth_variance_min': 0.00001,
        'reflection_threshold_max': 0.8,
        'motion_blur_threshold_min': 15.0,
        'face_angle_threshold_max': 120,
        'eye_aspect_ratio_min': 0.1,
        'mouth_aspect_ratio_min': 0.2
    }
}


class AdvancedAntiSpoofing:
    """Advanced anti-spoofing with configurable low-quality mode and multiple checks."""

    def __init__(self) -> None:
        # MediaPipe Face Mesh
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Load configuration and thresholds
        self.config = self._load_config()
        self.thresholds = DEFAULT_THRESHOLDS.copy()
        cfg_thresholds = self.config.get('anti_spoofing', {}).get('thresholds', {})
        if isinstance(cfg_thresholds, dict):
            for key, value in cfg_thresholds.items():
                if key == 'low_quality_camera' and isinstance(value, dict):
                    self.thresholds['low_quality_camera'].update(value)
                else:
                    self.thresholds[key] = value

    def _load_config(self) -> Dict[str, Any]:
        try:
            path = 'config/anti_spoofing_config.json'
            if os.path.exists(path):
                with open(path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Anti-spoofing config load error: {e}")
        return {
            'anti_spoofing': {
                'enabled': True,
                'strict_mode': False,
                'low_quality_camera_mode': False,
                'confidence_threshold': 0.5,
                'thresholds': DEFAULT_THRESHOLDS
            }
        }

    def _is_low_quality_mode(self) -> bool:
        try:
            return bool(self.config.get('anti_spoofing', {}).get('low_quality_camera_mode', False))
        except Exception:
            return False

    def detect_spoofing(self, image_path: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Run anti-spoofing on an image and return (is_live, message, detailed_results)."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return False, 'Invalid image', {}

            img = self._resize_image(img)
            landmarks = self._get_face_landmarks(img)
            if landmarks is None:
                return False, 'No face detected', {}

            if self._is_low_quality_mode():
                is_live, message, results = self._basic_liveness_check(img, landmarks)
                confidence = float(results.get('basic_liveness', {}).get('score', 0.0))
                results['overall_score'] = {
                    'is_live': is_live,
                    'confidence': confidence,
                    'message': message
                }
                return is_live, message, results

            results: Dict[str, Any] = {}
            results['texture_analysis'] = self._analyze_texture(img, landmarks)
            results['color_analysis'] = self._analyze_color_spaces(img, landmarks)
            results['structure_analysis'] = self._analyze_3d_structure(landmarks)
            results['reflection_analysis'] = self._detect_reflections(img, landmarks)
            results['blur_analysis'] = self._analyze_motion_blur(img)
            results['proportion_analysis'] = self._analyze_facial_proportions(landmarks)
            results['eye_analysis'] = self._analyze_eyes(landmarks)
            results['mouth_analysis'] = self._analyze_mouth(landmarks)
            results['edge_analysis'] = self._analyze_edge_density(img, landmarks)
            results['frequency_analysis'] = self._analyze_frequency_domain(img)

            is_live, confidence, message = self._calculate_overall_score(results)
            results['overall_score'] = {
                'is_live': is_live,
                'confidence': confidence,
                'message': message
            }
            return is_live, message, results
        except Exception as e:
            logger.error(f"Anti-spoofing detection error: {e}")
            return False, f"Detection error: {e}", {}

    def _basic_liveness_check(self, img: np.ndarray, landmarks: np.ndarray) -> Tuple[bool, str, Dict[str, Any]]:
        try:
            face_region = self._extract_face_region(img, landmarks)
            gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
            texture_variance = float(np.var(gray))
            min_var = float(self.thresholds.get('low_quality_camera', {}).get('texture_variance_min', 5.0))
            is_live = texture_variance > min_var
            confidence = max(0.0, min(1.0, (texture_variance - min_var) / max(min_var * 10.0, 1e-6)))
            results = {
                'basic_liveness': {
                    'texture_variance': texture_variance,
                    'is_live': is_live,
                    'score': confidence if is_live else confidence * 0.5
                }
            }
            message = 'Basic liveness check passed' if is_live else 'Basic liveness check failed - image too uniform'
            return is_live, message, results
        except Exception as e:
            logger.error(f"Basic liveness error: {e}")
            return False, f"Basic liveness check error: {e}", {}

    def _resize_image(self, img: np.ndarray) -> np.ndarray:
        return cv2.resize(img, (640, 480))

    def _get_face_landmarks(self, img: np.ndarray) -> np.ndarray:
        try:
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.face_mesh.process(img_rgb)
            if not results.multi_face_landmarks:
                return None
            landmarks = results.multi_face_landmarks[0].landmark
            height, width = img.shape[:2]
            landmarks_array = np.array([[int(lm.x * width), int(lm.y * height)] for lm in landmarks])
            return landmarks_array
        except Exception as e:
            logger.error(f"Landmarks error: {e}")
            return None

    def _extract_face_region(self, img: np.ndarray, landmarks: np.ndarray) -> np.ndarray:
        try:
            x_min = int(np.clip(np.min(landmarks[:, 0]) - 10, 0, img.shape[1] - 1))
            y_min = int(np.clip(np.min(landmarks[:, 1]) - 10, 0, img.shape[0] - 1))
            x_max = int(np.clip(np.max(landmarks[:, 0]) + 10, 0, img.shape[1]))
            y_max = int(np.clip(np.max(landmarks[:, 1]) + 10, 0, img.shape[0]))
            if x_max <= x_min or y_max <= y_min:
                return img
            return img[y_min:y_max, x_min:x_max]
        except Exception:
            return img

    def _calculate_lbp_variance(self, gray: np.ndarray) -> float:
        try:
            blurred = cv2.medianBlur(gray, 3)
            diff = cv2.absdiff(gray, blurred)
            return float(np.var(diff))
        except Exception:
            return 0.0

    def _analyze_texture(self, img: np.ndarray, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            face = self._extract_face_region(img, landmarks)
            gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
            texture_variance = float(np.var(gray))
            lbp_variance = self._calculate_lbp_variance(gray)
            texture_threshold = float(self.thresholds.get('texture_variance', 15.0))
            is_uniform = texture_variance < texture_threshold
            return {
                'texture_variance': texture_variance,
                'lbp_variance': lbp_variance,
                'is_uniform': is_uniform,
                'score': 1.0 if not is_uniform else 0.0
            }
        except Exception as e:
            logger.error(f"Texture analysis error: {e}")
            return {'score': 0.0, 'error': str(e)}

    def _analyze_color_spaces(self, img: np.ndarray, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            face = self._extract_face_region(img, landmarks)
            hsv = cv2.cvtColor(face, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(face, cv2.COLOR_BGR2LAB)
            yuv = cv2.cvtColor(face, cv2.COLOR_BGR2YUV)
            hsv_variance = np.var(hsv, axis=(0, 1))
            lab_variance = np.var(lab, axis=(0, 1))
            yuv_variance = np.var(yuv, axis=(0, 1))
            color_threshold = float(self.thresholds.get('color_variance', 20.0))
            is_natural = (
                np.all(hsv_variance > color_threshold) and
                np.all(lab_variance > color_threshold) and
                np.all(yuv_variance > color_threshold)
            )
            return {
                'hsv_variance': [float(x) for x in hsv_variance],
                'lab_variance': [float(x) for x in lab_variance],
                'yuv_variance': [float(x) for x in yuv_variance],
                'is_natural': bool(is_natural),
                'score': 1.0 if is_natural else 0.0
            }
        except Exception as e:
            logger.error(f"Color analysis error: {e}")
            return {'score': 0.0, 'error': str(e)}

    def _analyze_3d_structure(self, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            if landmarks is None or len(landmarks) < 10:
                return {'score': 0.5, 'message': 'Insufficient landmarks'}
            tri = Delaunay(landmarks)
            areas = []
            for simplex in tri.simplices:
                pts = landmarks[simplex]
                area = 0.5 * abs(
                    pts[0, 0] * (pts[1, 1] - pts[2, 1]) +
                    pts[1, 0] * (pts[2, 1] - pts[0, 1]) +
                    pts[2, 0] * (pts[0, 1] - pts[1, 1])
                )
                areas.append(area)
            var_area = float(np.var(areas)) if areas else 0.0
            threshold = float(self.thresholds.get('depth_variance', 1e-4))
            is_3d = var_area > threshold
            return {'variance': var_area, 'is_3d': is_3d, 'score': 1.0 if is_3d else 0.0}
        except Exception as e:
            logger.error(f"3D structure error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _detect_reflections(self, img: np.ndarray, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            face = self._extract_face_region(img, landmarks)
            gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
            bright = float(np.mean(gray > 240))
            max_allowed = float(self.thresholds.get('reflection_threshold', 0.3))
            has_reflections = bright > max_allowed
            return {'bright_fraction': bright, 'has_reflections': has_reflections, 'score': 1.0 if not has_reflections else 0.0}
        except Exception as e:
            logger.error(f"Reflection error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _analyze_motion_blur(self, img: np.ndarray) -> Dict[str, Any]:
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            threshold = float(self.thresholds.get('motion_blur_threshold', 50.0))
            is_appropriate = variance > threshold
            return {'laplacian_variance': variance, 'is_appropriate': is_appropriate, 'score': 1.0 if is_appropriate else 0.0}
        except Exception as e:
            logger.error(f"Motion blur error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _analyze_facial_proportions(self, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            x_min, y_min = np.min(landmarks, axis=0)
            x_max, y_max = np.max(landmarks, axis=0)
            width = max(1.0, float(x_max - x_min))
            height = max(1.0, float(y_max - y_min))
            aspect = height / width
            is_natural = 0.9 <= aspect <= 1.8
            return {'aspect_ratio': aspect, 'is_natural': is_natural, 'score': 1.0 if is_natural else 0.0}
        except Exception as e:
            logger.error(f"Proportion error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _analyze_eyes(self, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            return {'is_natural': True, 'score': 1.0}
        except Exception as e:
            return {'score': 0.5, 'error': str(e)}

    def _analyze_mouth(self, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            return {'is_natural': True, 'score': 1.0}
        except Exception as e:
            return {'score': 0.5, 'error': str(e)}

    def _analyze_edge_density(self, img: np.ndarray, landmarks: np.ndarray) -> Dict[str, Any]:
        try:
            face = self._extract_face_region(img, landmarks)
            gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)
            density = float(np.mean(edges > 0))
            is_natural = 0.01 < density < 0.3
            return {'edge_density': density, 'is_natural': is_natural, 'score': 1.0 if is_natural else 0.0}
        except Exception as e:
            logger.error(f"Edge density error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _analyze_frequency_domain(self, img: np.ndarray) -> Dict[str, Any]:
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            f = np.fft.fft2(gray)
            fshift = np.fft.fftshift(f)
            magnitude = np.abs(fshift)
            h, w = magnitude.shape
            cy, cx = h // 2, w // 2
            center = magnitude[cy-10:cy+10, cx-10:cx+10]
            total = np.sum(magnitude)
            center_energy = float(np.sum(center) / max(total, 1e-6))
            is_natural = center_energy < 0.5
            return {'low_freq_energy': center_energy, 'is_natural': is_natural, 'score': 1.0 if is_natural else 0.0}
        except Exception as e:
            logger.error(f"Frequency error: {e}")
            return {'score': 0.5, 'error': str(e)}

    def _calculate_overall_score(self, results: Dict[str, Any]) -> Tuple[bool, float, str]:
        try:
            scores = []
            for value in results.values():
                if isinstance(value, dict) and 'score' in value:
                    try:
                        scores.append(float(value['score']))
                    except Exception:
                        pass
            confidence = float(np.mean(scores)) if scores else 0.0
            threshold = float(self.config.get('anti_spoofing', {}).get('confidence_threshold', 0.5))
            is_live = confidence >= threshold
            message = (
                f"Live image detected (confidence: {confidence:.3f})"
                if is_live else f"Possible spoof detected (confidence: {confidence:.3f})"
            )
            return is_live, confidence, message
        except Exception as e:
            logger.error(f"Scoring error: {e}")
            return False, 0.0, 'Scoring error'


# Global instance
anti_spoofing = AdvancedAntiSpoofing()

