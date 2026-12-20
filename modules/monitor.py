import cv2
import numpy as np
import mediapipe as mp
import time
from pathlib import Path


# ============================================================
# VIGILDRIVE DRIVER MONITOR
# ============================================================
#
# Features:
#   1. Face detection
#   2. Eye Aspect Ratio (EAR)
#   3. Mouth Aspect Ratio (MAR)
#   4. Eye-closure timing
#   5. Yawning detection
#   6. Head pose estimation
#   7. Fixed thresholds
#   8. Risk scoring
#
# This is a software prototype for driver monitoring.
# A real vehicle safe-stop system requires automotive-grade
# hardware, redundancy and safety validation.
# ============================================================


# ============================================================
# DEFAULT THRESHOLDS
# ============================================================

# Eye Aspect Ratio
DEFAULT_EAR_THRESHOLD = 0.21

# Mouth Aspect Ratio
# The old 0.60 value was too high for the MAR values
# produced by the current webcam setup.
DEFAULT_MAR_THRESHOLD = 0.30

# Head pose limits
YAW_THRESHOLD = 18
PITCH_THRESHOLD = 18

# Eye closure timing
BLINK_MAX_DURATION = 1.2

# Drowsiness timing
CAUTION_CLOSED_DURATION = 1.2
WARNING_CLOSED_DURATION = 2.5
CRITICAL_CLOSED_DURATION = 4.0


class VigilDriveMonitor:

    # ========================================================
    # INITIALIZATION
    # ========================================================

    def __init__(self):

        # ----------------------------------------------------
        # Find project root
        # ----------------------------------------------------

        project_root = Path(__file__).resolve().parents[1]

        # ----------------------------------------------------
        # MediaPipe model
        # ----------------------------------------------------

        self.model_path = (
            project_root
            / "assets"
            / "models"
            / "face_landmarker.task"
        )

        if not self.model_path.exists():
            raise FileNotFoundError(
                "Face Landmarker model not found:\n"
                f"{self.model_path}"
            )

        # ----------------------------------------------------
        # MediaPipe Tasks API
        # ----------------------------------------------------

        BaseOptions = mp.tasks.BaseOptions

        FaceLandmarker = (
            mp.tasks.vision.FaceLandmarker
        )

        FaceLandmarkerOptions = (
            mp.tasks.vision.FaceLandmarkerOptions
        )

        RunningMode = (
            mp.tasks.vision.RunningMode
        )

        base_options = BaseOptions(
            model_asset_path=str(self.model_path)
        )

        options = FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )

        self.face_landmarker = (
            FaceLandmarker.create_from_options(
                options
            )
        )

        # ----------------------------------------------------
        # Eye closure state
        # ----------------------------------------------------

        self.closed_start_time = None
        self.closed_duration = 0.0

        # ----------------------------------------------------
        # Fixed detection thresholds
        self.ear_threshold = DEFAULT_EAR_THRESHOLD
        self.mar_threshold = DEFAULT_MAR_THRESHOLD


    # ========================================================
    # DISTANCE
    # ========================================================

    def distance(self, p1, p2):

        return np.linalg.norm(
            np.array(p1) - np.array(p2)
        )

    # ========================================================
    # EYE ASPECT RATIO
    # ========================================================

    def calculate_ear(
        self,
        landmarks,
        eye_indices
    ):

        p1 = landmarks[eye_indices[0]]
        p2 = landmarks[eye_indices[1]]
        p3 = landmarks[eye_indices[2]]
        p4 = landmarks[eye_indices[3]]
        p5 = landmarks[eye_indices[4]]
        p6 = landmarks[eye_indices[5]]

        # Vertical distances
        vertical_1 = self.distance(
            (p2.x, p2.y),
            (p6.x, p6.y)
        )

        vertical_2 = self.distance(
            (p3.x, p3.y),
            (p5.x, p5.y)
        )

        # Horizontal distance
        horizontal = self.distance(
            (p1.x, p1.y),
            (p4.x, p4.y)
        )

        if horizontal == 0:
            return 0.0

        ear = (
            vertical_1 + vertical_2
        ) / (
            2.0 * horizontal
        )

        return float(ear)

    # ========================================================
    # MOUTH ASPECT RATIO
    # ========================================================

    def calculate_mar(self, landmarks):

        # Mouth corners
        left = landmarks[61]
        right = landmarks[291]

        # Upper and lower lip
        top = landmarks[13]
        bottom = landmarks[14]

        horizontal = self.distance(
            (left.x, left.y),
            (right.x, right.y)
        )

        vertical = self.distance(
            (top.x, top.y),
            (bottom.x, bottom.y)
        )

        if horizontal == 0:
            return 0.0

        mar = vertical / horizontal

        return float(mar)

    # ========================================================

    def get_head_pose(
        self,
        landmarks,
        width,
        height
    ):

        # ----------------------------------------------------
        # 2D facial points
        # ----------------------------------------------------
        #
        # Points:
        #   1   = nose
        #   152 = chin
        #   33  = left eye
        #   263 = right eye
        #   61  = left mouth
        #   291 = right mouth
        # ----------------------------------------------------

        image_points = np.array(
            [
                [
                    landmarks[1].x * width,
                    landmarks[1].y * height
                ],
                [
                    landmarks[152].x * width,
                    landmarks[152].y * height
                ],
                [
                    landmarks[33].x * width,
                    landmarks[33].y * height
                ],
                [
                    landmarks[263].x * width,
                    landmarks[263].y * height
                ],
                [
                    landmarks[61].x * width,
                    landmarks[61].y * height
                ],
                [
                    landmarks[291].x * width,
                    landmarks[291].y * height
                ]
            ],
            dtype=np.float64
        )

        # ----------------------------------------------------
        # Approximate 3D face model
        # ----------------------------------------------------

        model_points = np.array(
            [
                [0.0, 0.0, 0.0],
                [0.0, -63.6, -12.5],
                [-43.3, 32.7, -26.0],
                [43.3, 32.7, -26.0],
                [-28.9, -28.9, -24.1],
                [28.9, -28.9, -24.1]
            ],
            dtype=np.float64
        )

        # ----------------------------------------------------
        # Camera matrix
        # ----------------------------------------------------

        focal_length = width

        camera_matrix = np.array(
            [
                [
                    focal_length,
                    0,
                    width / 2
                ],
                [
                    0,
                    focal_length,
                    height / 2
                ],
                [
                    0,
                    0,
                    1
                ]
            ],
            dtype=np.float64
        )

        distortion = np.zeros(
            (4, 1)
        )

        # ----------------------------------------------------
        # Solve PnP
        # ----------------------------------------------------

        try:

            success, rotation_vector, translation_vector = (
                cv2.solvePnP(
                    model_points,
                    image_points,
                    camera_matrix,
                    distortion,
                    flags=cv2.SOLVEPNP_ITERATIVE
                )
            )

        except Exception:

            return (
                "LOOKING FORWARD",
                0.0,
                0.0
            )

        if not success:

            return (
                "LOOKING FORWARD",
                0.0,
                0.0
            )

        # ----------------------------------------------------
        # Rotation matrix
        # ----------------------------------------------------

        rotation_matrix, _ = (
            cv2.Rodrigues(
                rotation_vector
            )
        )

        # ----------------------------------------------------
        # Extract angles
        # ----------------------------------------------------

        try:

            angles = cv2.RQDecomp3x3(
                rotation_matrix
            )[0]

            pitch = float(
                angles[0]
            )

            yaw = float(
                angles[1]
            )

        except Exception:

            return (
                "LOOKING FORWARD",
                0.0,
                0.0
            )

        # ----------------------------------------------------
        # Correct webcam interpretation
        # ----------------------------------------------------

        corrected_yaw = -yaw
        corrected_pitch = -pitch

        # ----------------------------------------------------
        # Head status
        # ----------------------------------------------------

        if corrected_yaw > YAW_THRESHOLD:

            status = "LOOKING RIGHT"

        elif corrected_yaw < -YAW_THRESHOLD:

            status = "LOOKING LEFT"

        elif corrected_pitch > PITCH_THRESHOLD:

            status = "LOOKING UP"

        elif corrected_pitch < -PITCH_THRESHOLD:

            status = "LOOKING DOWN"

        else:

            status = "LOOKING FORWARD"

        return (
            status,
            corrected_pitch,
            corrected_yaw
        )

    # ========================================================
    # RISK CALCULATION
    # ========================================================

    def calculate_risk(
        self,
        ear,
        mar,
        head_status,
        closed_duration
    ):

        risk = 0

        # ====================================================
        # 1. EYE CLOSURE / DROWSINESS
        # ====================================================

        # Critical:
        # Eyes closed for 4 seconds or more.
        if closed_duration >= CRITICAL_CLOSED_DURATION:

            risk += 70

        # Warning:
        # Eyes closed for 2.5 to 4 seconds.
        elif closed_duration >= WARNING_CLOSED_DURATION:

            risk += 50

        # Caution:
        # Eyes closed for 1.2 to 2.5 seconds.
        elif closed_duration >= CAUTION_CLOSED_DURATION:

            risk += 30

        # Short eye closure.
        elif closed_duration > 0:

            risk += 5

        # ====================================================
        # 2. YAWNING
        # ====================================================

        if mar > self.mar_threshold:

            risk += 20

        # ====================================================
        # 3. HEAD POSE
        # ====================================================

        # Looking forward is completely normal.
        if head_status == "LOOKING_FORWARD":

            risk += 0

        # Looking down is particularly important because it
        # can indicate distraction or loss of attention.
        elif head_status == "LOOKING_DOWN":

            risk += 20

        # Looking left or right.
        elif head_status in [
            "LOOKING_LEFT",
            "LOOKING_RIGHT"
        ]:

            risk += 15

        # Looking upward.
        elif head_status == "LOOKING_UP":

            risk += 10

        # Unknown state.
        else:

            risk += 5

        # ====================================================
        # SAFETY LIMIT
        # ====================================================

        return min(
            int(risk),
            100
        )

    # ========================================================
    # RISK LEVEL
    # ========================================================

    def get_risk_level(self, score):

        if score <= 20:

            return "SAFE"

        elif score <= 40:

            return "CAUTION"

        elif score <= 70:

            return "WARNING"

        else:

            return "CRITICAL"

    # ========================================================
    # PROCESS FRAME
    # ========================================================

    def process_frame(self, frame):

        height, width = (
            frame.shape[:2]
        )

        # ====================================================
        # Convert BGR -> RGB
        # ====================================================

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # ====================================================
        # MediaPipe image
        # ====================================================

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        # ====================================================
        # Face detection
        # ====================================================

        result = (
            self.face_landmarker.detect(
                mp_image
            )
        )

        # ====================================================
        # NO FACE
        # ====================================================

        if not result.face_landmarks:

            data = {
                "face_detected": False,

                "ear": 0.0,

                "mar": 0.0,

                "head_status": "NO FACE",

                "pitch": 0.0,

                "yaw": 0.0,

                "closed_duration": 0.0,

                "risk_score": 0,

                "risk_level": "SAFE",

                "eyes_closed": False,

                "yawning": False
            }

            cv2.putText(
                frame,
                "NO FACE DETECTED",
                (30, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 0, 255),
                2
            )

            return frame, data

        # ====================================================
        # Get first face
        # ====================================================

        landmarks = (
            result.face_landmarks[0]
        )

        # ====================================================
        # EYE LANDMARKS
        # ====================================================

        left_eye = [
            362,
            385,
            387,
            263,
            373,
            380
        ]

        right_eye = [
            33,
            160,
            158,
            133,
            153,
            144
        ]

        # ====================================================
        # Calculate EAR
        # ====================================================

        left_ear = self.calculate_ear(
            landmarks,
            left_eye
        )

        right_ear = self.calculate_ear(
            landmarks,
            right_eye
        )

        ear = (
            left_ear +
            right_ear
        ) / 2.0

        # ====================================================
        # Calculate MAR
        # ====================================================

        mar = self.calculate_mar(
            landmarks
        )

        # ====================================================
        # EYE CLOSURE TIMER
        # ====================================================

        eyes_closed = (
            ear < self.ear_threshold
        )

        if eyes_closed:

            # Start timer when eyes first close.
            if self.closed_start_time is None:

                self.closed_start_time = (
                    time.time()
                )

            self.closed_duration = (
                time.time()
                -
                self.closed_start_time
            )

        else:

            # Eyes opened again.
            self.closed_start_time = None

            self.closed_duration = 0.0

        # ====================================================
        # YAWNING
        # ====================================================

        yawning = (
            mar > self.mar_threshold
        )

        # ====================================================
        # HEAD POSE
        # ====================================================

        (
            head_status,
            pitch,
            yaw
        ) = self.get_head_pose(
            landmarks,
            width,
            height
        )

        # ====================================================
        # RISK
        # ====================================================

        risk_score = self.calculate_risk(
            ear,
            mar,
            head_status,
            self.closed_duration
        )

        risk_level = self.get_risk_level(
            risk_score
        )

        # ====================================================
        # DRAW FACE LANDMARKS
        # ====================================================

        for landmark in landmarks:

            x = int(
                landmark.x * width
            )

            y = int(
                landmark.y * height
            )

            cv2.circle(
                frame,
                (x, y),
                1,
                (0, 255, 0),
                -1
            )

        # ====================================================
        # DISPLAY EAR
        # ====================================================

        cv2.putText(
            frame,
            f"EAR: {ear:.3f}",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # ====================================================
        # DISPLAY MAR
        # ====================================================

        cv2.putText(
            frame,
            f"MAR: {mar:.3f}",
            (20, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # ====================================================
        # DISPLAY HEAD
        # ====================================================

        cv2.putText(
            frame,
            f"HEAD: {head_status}",
            (20, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # ====================================================
        # DISPLAY RISK
        # ====================================================

        cv2.putText(
            frame,
            f"RISK: {risk_score}/100 {risk_level}",
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2
        )

        # ====================================================
        # DISPLAY EYE STATUS
        # ====================================================

        if eyes_closed:

            cv2.putText(
                frame,
                f"EYES CLOSED: "
                f"{self.closed_duration:.1f}s",
                (20, 235),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 0, 255),
                2
            )

        else:

            cv2.putText(
                frame,
                "EYES: OPEN",
                (20, 235),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0),
                2
            )

        # ====================================================
        # DISPLAY MOUTH STATUS
        # ====================================================

        if yawning:

            cv2.putText(
                frame,
                "YAWNING DETECTED",
                (20, 265),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 165, 255),
                2
            )

        else:

            cv2.putText(
                frame,
                "MOUTH: NORMAL",
                (20, 265),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0),
                2
            )

        # ====================================================
        # DATA
        # ====================================================

        data = {

            "face_detected":
                True,

            "ear":
                float(ear),

            "mar":
                float(mar),

            "head_status":
                head_status,

            "pitch":
                float(pitch),

            "yaw":
                float(yaw),

            "closed_duration":
                float(self.closed_duration),

            "eyes_closed":
                bool(eyes_closed),

            "yawning":
                bool(yawning),

            "risk_score":
                int(risk_score),

            "risk_level":
                risk_level,

            "ear_threshold":
                float(self.ear_threshold),

            "mar_threshold":
                float(self.mar_threshold)
        }

        return frame, data

    # ========================================================
    # CLEANUP
    # ========================================================

    def close(self):

        if self.face_landmarker:

            self.face_landmarker.close()

            self.face_landmarker = None