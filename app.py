import cv2
import time

from modules.monitor import VigilDriveMonitor
from modules.alerts import AlertManager


# ============================================================
# VIGILDRIVE - REAL TIME DRIVER MONITORING
# ============================================================

monitor = VigilDriveMonitor()
alerts = AlertManager()

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: CAMERA COULD NOT BE OPENED")
    monitor.close()
    exit()


# ============================================================
# SETTINGS
# ============================================================

last_print = 0
last_alert_state = ""


# ============================================================
# MAIN LOOP
# ============================================================

try:

    while True:

        ret, frame = camera.read()

        if not ret:
            print("ERROR: Could not read camera frame.")
            break

        # ----------------------------------------------------
        # PROCESS FRAME
        # ----------------------------------------------------

        frame, data = monitor.process_frame(frame)

        # ====================================================
        # NORMAL MONITORING MODE - FIXED THRESHOLDS
        # ====================================================

        # ------------------------------------------------
        # GET DATA SAFELY
        # ------------------------------------------------

        ear = data.get("ear", 0.0)
        mar = data.get("mar", 0.0)

        pitch = data.get("pitch", 0.0)
        yaw = data.get("yaw", 0.0)

        head_status = data.get(
            "head_status",
            "UNKNOWN"
        )

        risk_score = data.get(
            "risk_score",
            0
        )

        risk_level = data.get(
            "risk_level",
            "SAFE"
        )

        # ------------------------------------------------
        # DETERMINE EYE STATUS
        # ------------------------------------------------

        if data.get("eyes_closed", False):
            eye_status = "CLOSED"

        elif ear > 0:
            eye_status = "OPEN"

        else:
            eye_status = "UNKNOWN"

        # ------------------------------------------------
        # DETERMINE MOUTH STATUS
        # ------------------------------------------------

        if data.get("yawning", False):
            mouth_status = "YAWNING"

        elif mar > 0:
            mouth_status = "NORMAL"

        else:
            mouth_status = "UNKNOWN"

        # ------------------------------------------------
        # ALERT SYSTEM
        # ------------------------------------------------

        if risk_level != last_alert_state:

            alerts.update(risk_level)

            last_alert_state = risk_level

        # ------------------------------------------------
        # DISPLAY PANEL
        # ------------------------------------------------

        panel_x = 10
        panel_y = 10
        panel_w = 400
        panel_h = 390

        cv2.rectangle(
            frame,
            (panel_x, panel_y),
            (panel_x + panel_w, panel_y + panel_h),
            (20, 20, 20),
            -1
        )

        # Title

        cv2.putText(
            frame,
            "VIGILDRIVE",
            (25, 42),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            "REAL-TIME DRIVER MONITORING",
            (25, 68),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (200, 200, 200),
            1
        )

        # ------------------------------------------------
        # EYES
        # ------------------------------------------------

        cv2.putText(
            frame,
            f"EAR: {ear:.3f}",
            (25, 105),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"EYES: {eye_status}",
            (25, 135),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        # ------------------------------------------------
        # MOUTH
        # ------------------------------------------------

        cv2.putText(
            frame,
            f"MAR: {mar:.3f}",
            (25, 170),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"MOUTH: {mouth_status}",
            (25, 198),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        # ------------------------------------------------
        # HEAD
        # ------------------------------------------------

        cv2.putText(
            frame,
            f"PITCH: {pitch:.1f}",
            (25, 233),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame,
            f"YAW: {yaw:.1f}",
            (25, 260),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame,
            f"HEAD: {head_status}",
            (25, 290),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        # ------------------------------------------------
        # RISK
        # ------------------------------------------------

        cv2.putText(
            frame,
            f"RISK SCORE: {risk_score}",
            (25, 325),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"STATUS: {risk_level}",
            (25, 360),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        # ------------------------------------------------
        # TERMINAL STATUS
        # ------------------------------------------------

        current_time = time.time()

        if current_time - last_print >= 1:

            print(
                f"EAR: {ear:.3f} | "
                f"MAR: {mar:.3f} | "
                f"HEAD: {head_status} | "
                f"RISK: {risk_score} | "
                f"STATUS: {risk_level}"
            )

            last_print = current_time

        # ----------------------------------------------------
        # SHOW CAMERA
        # ----------------------------------------------------

        cv2.imshow(
            "VigilDrive - Driver Monitoring",
            frame
        )

        # ----------------------------------------------------
        # KEYBOARD
        # ----------------------------------------------------

        key = cv2.waitKey(1) & 0xFF

        # Q = Quit

        if key == ord("q"):
            break



# ============================================================
# CLEANUP
# ============================================================

finally:

    alerts.stop_alarm()

    camera.release()

    cv2.destroyAllWindows()

    monitor.close()

    print()
    print("==============================================")
    print("          VIGILDRIVE STOPPED")
    print("==============================================")