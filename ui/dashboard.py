import streamlit as st
import cv2
import sys
import time

from pathlib import Path
from collections import deque

# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# PROJECT MODULES
# ============================================================

from modules.monitor import VigilDriveMonitor
from modules.phone_detection import PhoneDetector
from modules.alerts import AlertManager
from modules.response_check import ResponseChecker

from modules.geo_alerts import GeoAlertManager
from modules.emergency_services import EmergencyServices
from modules.sos_manager import SOSManager

from simulation.safe_stop import SafeStopSimulation


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="VigilDrive | Intelligent Driver Safety",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# SESSION STATE
# ============================================================

def initialize_session():

    defaults = {

        "running": False,

        "monitor": None,
        "camera": None,
        "alerts": None,
        "phone_detector": None,
        "response_checker": None,
        "safe_stop": None,

        # Driver response
        "response_state": "NOT_ACTIVE",
        "emergency_active": False,
        "safe_stop_speed": 80,

        # Phone
        "phone_data": {
            "phone_detected": False,
            "phone_count": 0,
            "phone_confidence": 0.0,
            "boxes": []
        },

        "phone_frame_counter": 0,

        # Driver data
        "last_data": {
            "face_detected": False,
            "ear": 0.0,
            "mar": 0.0,
            "head_status": "NO FACE",
            "pitch": 0.0,
            "yaw": 0.0,
            "closed_duration": 0.0,
            "eyes_closed": False,
            "yawning": False,
            "risk_score": 0,
            "risk_level": "SAFE"
        },

        "risk_history": deque(maxlen=100),

        # ====================================================
        # GEO LOCATION
        # ====================================================

        "latitude": 17.385000,
        "longitude": 78.486700,

        "geo_data": {
            "zone_detected": False,
            "warning": False,
            "name": "No zone",
            "type": "NONE",
            "distance_meters": None,
            "distance_km": None,
            "message": "No safety zone detected."
        },

        # ====================================================
        # SOS
        # ====================================================

        "sos_manager": None,
        "emergency_services": None,

        "sos_countdown_active": False,
        "sos_countdown": 0,
        "sos_triggered": False,

        "sos_message": "",
        "sos_result": None,

        "error_message": ""
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


initialize_session()


# ============================================================
# INITIALIZE SOS / EMERGENCY OBJECTS
# ============================================================

if st.session_state.sos_manager is None:

    st.session_state.sos_manager = SOSManager(
        countdown_seconds=10
    )


if st.session_state.emergency_services is None:

    st.session_state.emergency_services = (
        EmergencyServices()
    )


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🚗 VigilDrive")

    st.caption(
        "Intelligent Driver Monitoring & Safety System"
    )

    st.divider()

    # ========================================================
    # CONTROL
    # ========================================================

    st.subheader("🎛️ CONTROL CENTER")

    start_clicked = st.button(
        "▶ START MONITORING",
        use_container_width=True,
        disabled=st.session_state.running
    )

    stop_clicked = st.button(
        "■ STOP MONITORING",
        use_container_width=True,
        disabled=not st.session_state.running
    )

    st.divider()

    # ========================================================
    # DETECTION MODULES
    # ========================================================

    st.subheader("🧠 DETECTION MODULES")

    st.checkbox(
        "Eye closure detection",
        value=True,
        disabled=True
    )

    st.checkbox(
        "Yawning detection",
        value=True,
        disabled=True
    )

    st.checkbox(
        "Head pose detection",
        value=True,
        disabled=True
    )

    st.checkbox(
        "Mobile phone detection",
        value=True,
        disabled=True
    )

    st.checkbox(
        "Risk assessment",
        value=True,
        disabled=True
    )

    st.divider()

    # ========================================================
    # GPS / ROAD AWARENESS
    # ========================================================

    st.subheader("🗺️ ROAD AWARENESS")

    st.caption(
        "GPS prototype input"
    )

    latitude = st.number_input(
        "Latitude",
        value=float(
            st.session_state.latitude
        ),
        format="%.6f"
    )

    longitude = st.number_input(
        "Longitude",
        value=float(
            st.session_state.longitude
        ),
        format="%.6f"
    )

    st.session_state.latitude = latitude
    st.session_state.longitude = longitude

    if st.button(
        "🔍 CHECK ROAD HAZARDS",
        use_container_width=True
    ):

        try:

            geo_manager = GeoAlertManager()

            st.session_state.geo_data = (
                geo_manager.check_location(
                    latitude,
                    longitude
                )
            )

        except Exception as e:

            st.session_state.error_message = (
                f"GeoMap error: {e}"
            )

    st.divider()

    # ========================================================
    # EMERGENCY CONTACTS
    # ========================================================

    st.subheader("🆘 EMERGENCY CONTACTS")

    sos_manager = st.session_state.sos_manager

    st.write(
        f"Saved contacts: "
        f"**{len(sos_manager.contacts)}**"
    )

    if sos_manager.contacts:

        for contact in sos_manager.contacts:

            st.write(
                f"📞 {contact.get('name', 'Contact')}"
            )

    else:

        st.caption(
            "No emergency contacts configured."
        )

    st.divider()

    # ========================================================
    # SYSTEM STATUS
    # ========================================================

    st.subheader("⚙️ SYSTEM STATUS")

    if st.session_state.running:

        st.success("🟢 SYSTEM ACTIVE")

    else:

        st.info("⚪ SYSTEM READY")

    st.write("Camera")
    st.caption("Webcam / Camera 0")

    st.write("Processing")
    st.caption("Local Computer Vision")

    st.write("Road Awareness")
    st.caption("GPS + Safety Zones")

    st.write("Emergency")
    st.caption("SOS + Safe Stop Simulation")


# ============================================================
# START MONITORING
# ============================================================

if start_clicked:

    try:

        monitor = VigilDriveMonitor()

        phone_detector = PhoneDetector()

        camera = cv2.VideoCapture(0)

        if not camera.isOpened():

            camera.release()

            try:
                monitor.close()
            except Exception:
                pass

            st.session_state.error_message = (
                "Unable to access Camera 0. "
                "Check that your webcam is connected "
                "and not being used by another application."
            )

        else:

            camera.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                960
            )

            camera.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                540
            )

            st.session_state.camera = camera
            st.session_state.monitor = monitor

            st.session_state.phone_detector = (
                phone_detector
            )

            # Alert manager
            try:

                if st.session_state.alerts is not None:
                    st.session_state.alerts.shutdown()

            except Exception:
                pass

            st.session_state.alerts = AlertManager()

            # Response checker
            st.session_state.response_checker = (
                ResponseChecker(
                    timeout_seconds=5
                )
            )

            # Safe stop
            st.session_state.safe_stop = (
                SafeStopSimulation(
                    starting_speed=80
                )
            )

            # Reset response
            st.session_state.response_state = (
                "NOT_ACTIVE"
            )

            st.session_state.emergency_active = False

            st.session_state.safe_stop_speed = 80

            # Reset phone
            st.session_state.phone_frame_counter = 0

            st.session_state.phone_data = {
                "phone_detected": False,
                "phone_count": 0,
                "phone_confidence": 0.0,
                "boxes": []
            }

            # Reset SOS
            st.session_state.sos_manager = (
                SOSManager(
                    countdown_seconds=10
                )
            )

            st.session_state.sos_countdown_active = False
            st.session_state.sos_countdown = 0
            st.session_state.sos_triggered = False
            st.session_state.sos_message = ""
            st.session_state.sos_result = None

            # Reset data
            st.session_state.last_data = {
                "face_detected": False,
                "ear": 0.0,
                "mar": 0.0,
                "head_status": "NO FACE",
                "pitch": 0.0,
                "yaw": 0.0,
                "closed_duration": 0.0,
                "eyes_closed": False,
                "yawning": False,
                "risk_score": 0,
                "risk_level": "SAFE"
            }

            st.session_state.risk_history.clear()

            st.session_state.error_message = ""

            st.session_state.running = True

    except Exception as e:

        st.session_state.error_message = (
            f"Unable to start VigilDrive: {e}"
        )


# ============================================================
# STOP MONITORING
# ============================================================

if stop_clicked:

    st.session_state.running = False

    # Stop alarm
    try:

        if st.session_state.alerts is not None:
            st.session_state.alerts.shutdown()

    except Exception:
        pass

    # Cancel SOS
    try:

        if st.session_state.sos_manager is not None:
            st.session_state.sos_manager.cancel()

    except Exception:
        pass

    # Release camera
    try:

        if st.session_state.camera is not None:
            st.session_state.camera.release()

    except Exception:
        pass

    # Close monitor
    try:

        if st.session_state.monitor is not None:
            st.session_state.monitor.close()

    except Exception:
        pass

    st.session_state.camera = None
    st.session_state.monitor = None
    st.session_state.phone_detector = None
    st.session_state.response_checker = None
    st.session_state.safe_stop = None

    st.session_state.response_state = "NOT_ACTIVE"

    st.session_state.emergency_active = False

    st.session_state.safe_stop_speed = 80

    st.session_state.sos_countdown_active = False
    st.session_state.sos_countdown = 0
    st.session_state.sos_triggered = False
    st.session_state.sos_message = ""
    st.session_state.sos_result = None


# ============================================================
# ERROR DISPLAY
# ============================================================

if st.session_state.error_message:

    st.error(
        st.session_state.error_message
    )


# ============================================================
# HEADER
# ============================================================

header_col, status_col = st.columns(
    [4, 1]
)

with header_col:

    st.title(
        "🚗 VigilDrive"
    )

    st.caption(
        "Intelligent Driver Monitoring & Safety System"
    )

with status_col:

    if st.session_state.running:

        st.success(
            "● MONITORING"
        )

    else:

        st.info(
            "● READY"
        )


st.divider()


# ============================================================
# LIVE MONITORING
# ============================================================

if hasattr(st, "fragment"):

    fragment_decorator = st.fragment

else:

    fragment_decorator = st.experimental_fragment


@fragment_decorator(run_every=0.15)
def live_monitoring():

    # ========================================================
    # STANDBY
    # ========================================================

    if not st.session_state.running:

        st.info(
            "Camera is currently in standby. "
            "Click **START MONITORING** from the sidebar."
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:

            st.metric(
                "DRIVER RISK",
                "0 / 100",
                "SAFE"
            )

        with c2:

            st.metric(
                "EYE STATE",
                "OPEN"
            )

        with c3:

            st.metric(
                "HEAD POSITION",
                "NO FACE"
            )

        with c4:

            st.metric(
                "PHONE",
                "NOT DETECTED"
            )

        st.divider()

        left, right = st.columns(
            [2, 1]
        )

        with left:

            st.subheader(
                "📷 LIVE DRIVER CAMERA"
            )

            st.warning(
                "Camera Standby"
            )

        with right:

            st.subheader(
                "🛡️ SAFETY STATUS"
            )

            st.success(
                "SYSTEM READY"
            )

        return

    # ========================================================
    # OBJECTS
    # ========================================================

    camera = st.session_state.camera
    monitor = st.session_state.monitor

    if camera is None:

        st.error(
            "Camera object unavailable."
        )

        return

    if monitor is None:

        st.error(
            "Monitoring engine unavailable."
        )

        return

    # ========================================================
    # CAMERA FRAME
    # ========================================================

    success, frame = camera.read()

    if not success:

        st.error(
            "Unable to read webcam frame."
        )

        return

    # Mirror camera
    frame = cv2.flip(
        frame,
        1
    )

    # ========================================================
    # PHONE DETECTION
    # ========================================================

    phone_detector = (
        st.session_state.phone_detector
    )

    if phone_detector is not None:

        st.session_state.phone_frame_counter += 1

        if (
            st.session_state.phone_frame_counter
            % 5 == 0
        ):

            try:

                phone_data = (
                    phone_detector.detect(
                        frame
                    )
                )

                st.session_state.phone_data = (
                    phone_data
                )

            except Exception:

                pass

        phone_data = (
            st.session_state.phone_data
        )

        try:

            frame = (
                phone_detector.draw_detections(
                    frame,
                    phone_data
                )
            )

        except Exception:

            pass

    # ========================================================
    # DRIVER MONITORING
    # ========================================================

    try:

        processed_frame, data = (
            monitor.process_frame(
                frame
            )
        )

    except Exception as e:

        st.error(
            f"Driver monitoring error: {e}"
        )

        return

    st.session_state.last_data = data

    # ========================================================
    # DATA
    # ========================================================

    face_detected = bool(
        data.get(
            "face_detected",
            False
        )
    )

    ear = float(
        data.get(
            "ear",
            0.0
        )
    )

    mar = float(
        data.get(
            "mar",
            0.0
        )
    )

    head_status = str(
        data.get(
            "head_status",
            "NO FACE"
        )
    )

    pitch = float(
        data.get(
            "pitch",
            0.0
        )
    )

    yaw = float(
        data.get(
            "yaw",
            0.0
        )
    )

    closed_duration = float(
        data.get(
            "closed_duration",
            0.0
        )
    )

    eyes_closed = bool(
        data.get(
            "eyes_closed",
            False
        )
    )

    yawning = bool(
        data.get(
            "yawning",
            False
        )
    )

    # ========================================================
    # PHONE RISK
    # ========================================================

    phone_data = (
        st.session_state.phone_data
    )

    phone_detected = bool(
        phone_data.get(
            "phone_detected",
            False
        )
    )

    phone_confidence = float(
        phone_data.get(
            "phone_confidence",
            0.0
        )
    )

    risk_score = int(
        data.get(
            "risk_score",
            0
        )
    )

    # Add phone risk
    if phone_detected:

        risk_score = min(
            risk_score + 30,
            100
        )

    # ========================================================
    # RISK LEVEL
    # ========================================================

    try:

        risk_level = monitor.get_risk_level(
            risk_score
        )

    except Exception:

        risk_level = data.get(
            "risk_level",
            "SAFE"
        )

    # ========================================================
    # ALERT SYSTEM
    # ========================================================

    try:

        st.session_state.alerts.update(
            risk_level,
            eyes_closed,
            closed_duration
        )

    except Exception:

        pass

    # ========================================================
    # GEO / ROAD AWARENESS
    # ========================================================

    try:

        geo_manager = GeoAlertManager()

        geo_data = geo_manager.check_location(
            st.session_state.latitude,
            st.session_state.longitude
        )

        st.session_state.geo_data = geo_data

    except Exception:

        geo_data = (
            st.session_state.geo_data
        )

    # ========================================================
    # DRIVER RESPONSE CHECK
    # ========================================================

    response_checker = (
        st.session_state.response_checker
    )

    safe_stop = (
        st.session_state.safe_stop
    )

    # Start response checker after prolonged
    # eye closure
    if (
        eyes_closed
        and closed_duration > 3.0
        and not st.session_state.emergency_active
        and response_checker is not None
        and not response_checker.active
    ):

        response_checker.start()

        st.session_state.response_state = (
            "WAITING"
        )

    # Update response checker
    if (
        response_checker is not None
        and response_checker.active
        and not st.session_state.emergency_active
    ):

        response_state = (
            response_checker.update(
                driver_recovered=not eyes_closed
            )
        )

        st.session_state.response_state = (
            response_state
        )

        # Driver recovered
        if response_state == "RESPONDED":

            try:

                st.session_state.alerts.stop_alarm()

            except Exception:

                pass

            try:

                st.session_state.sos_manager.cancel()

            except Exception:

                pass

            st.session_state.sos_countdown_active = (
                False
            )

            st.session_state.sos_triggered = (
                False
            )

    # ========================================================
    # DRIVER UNRESPONSIVE
    # ========================================================

    if (
        st.session_state.response_state
        == "UNRESPONSIVE"
        and not st.session_state.sos_countdown_active
        and not st.session_state.sos_triggered
    ):

        # Emergency response becomes active
        st.session_state.emergency_active = True

        # Start SOS countdown
        try:

            sos_manager = (
                st.session_state.sos_manager
            )

            if not sos_manager.active:

                sos_manager.start_countdown()

                st.session_state.sos_countdown_active = (
                    True
                )

                st.session_state.sos_countdown = (
                    sos_manager.countdown_seconds
                )

        except Exception as e:

            st.warning(
                f"SOS countdown error: {e}"
            )

    # ========================================================
    # SOS COUNTDOWN
    # ========================================================

    sos_manager = (
        st.session_state.sos_manager
    )

    if sos_manager is not None:

        if sos_manager.active:

            st.session_state.sos_countdown_active = (
                True
            )

            st.session_state.sos_countdown = (
                sos_manager.remaining_seconds
            )

        elif sos_manager.triggered:

            st.session_state.sos_countdown_active = (
                False
            )

            st.session_state.sos_triggered = (
                True
            )

    # ========================================================
    # SOS TRIGGERED
    # ========================================================

    if (
        st.session_state.sos_triggered
        and st.session_state.sos_result is None
    ):

        latitude = (
            st.session_state.latitude
        )

        longitude = (
            st.session_state.longitude
        )

        # Find nearest services
        try:

            services = (
                st.session_state
                .emergency_services
                .locate_services(
                    latitude,
                    longitude
                )
            )

        except Exception:

            services = {
                "hospital": None,
                "police": None
            }

        # Road warning
        zone_message = ""

        if geo_data.get("warning"):

            zone_message = geo_data.get(
                "message",
                ""
            )

        # Build SOS message
        sos_message = (
            SOSManager.create_message(
                latitude,
                longitude,
                risk_level,
                zone_message
            )
        )

        st.session_state.sos_message = (
            sos_message
        )

        # Send SMS
        try:

            sms_result = (
                sos_manager.send_sms(
                    sos_message
                )
            )

        except Exception as e:

            sms_result = {
                "success": False,
                "demo_mode": True,
                "sent_to": [],
                "error": str(e)
            }

        st.session_state.sos_result = {

            "services": services,

            "sms": sms_result,

            "message": sos_message
        }

        # Start simulated safe stop
        if safe_stop is not None:

            safe_stop.start()

    # ========================================================
    # SAFE STOP
    # ========================================================

    if (
        st.session_state.emergency_active
        and st.session_state.sos_triggered
        and safe_stop is not None
    ):

        if safe_stop.active:

            st.session_state.safe_stop_speed = (
                safe_stop.update(
                    step=5
                )
            )

        else:

            st.session_state.safe_stop_speed = (
                safe_stop.speed
            )

    # ========================================================
    # RISK HISTORY
    # ========================================================

    st.session_state.risk_history.append(
        risk_score
    )

    # ========================================================
    # TOP METRICS
    # ========================================================

    st.subheader(
        "📊 REAL-TIME DRIVER STATUS"
    )

    m1, m2, m3, m4, m5 = st.columns(5)

    with m1:

        st.metric(
            "DRIVER RISK",
            f"{risk_score} / 100",
            risk_level
        )

    with m2:

        st.metric(
            "EYE STATE",
            "CLOSED" if eyes_closed else "OPEN",
            f"EAR {ear:.3f}"
        )

    with m3:

        st.metric(
            "HEAD POSITION",
            head_status.replace(
                "LOOKING ",
                ""
            ),
            f"P {pitch:.1f}° | Y {yaw:.1f}°"
        )

    with m4:

        st.metric(
            "YAWNING",
            "DETECTED" if yawning else "NORMAL",
            f"MAR {mar:.3f}"
        )

    with m5:

        st.metric(
            "📱 PHONE",
            "DETECTED"
            if phone_detected
            else "NOT DETECTED",
            f"{phone_confidence * 100:.0f}%"
        )

    st.divider()

    # ========================================================
    # CAMERA + SAFETY
    # ========================================================

    camera_col, safety_col = st.columns(
        [2, 1]
    )

    with camera_col:

        st.subheader(
            "📷 LIVE DRIVER CAMERA"
        )

        rgb_frame = cv2.cvtColor(
            processed_frame,
            cv2.COLOR_BGR2RGB
        )

        st.image(
            rgb_frame,
            channels="RGB",
            use_container_width=True
        )

    with safety_col:

        st.subheader(
            "🛡️ SAFETY STATUS"
        )

        if risk_level == "SAFE":

            st.success(
                "🟢 SAFE"
            )

        elif risk_level == "CAUTION":

            st.warning(
                "🟡 CAUTION"
            )

        elif risk_level == "WARNING":

            st.warning(
                "🟠 WARNING"
            )

        elif risk_level == "CRITICAL":

            st.error(
                "🔴 CRITICAL"
            )

        st.metric(
            "CURRENT RISK SCORE",
            f"{risk_score} / 100"
        )

        st.progress(
            max(
                0,
                min(
                    risk_score,
                    100
                )
            ) / 100
        )

        if eyes_closed:

            if closed_duration > 3:

                st.error(
                    "🚨 DRIVER ALERT — "
                    "STAY FOCUSED"
                )

                st.write(
                    f"Eyes closed for "
                    f"**{closed_duration:.1f} seconds**"
                )

            else:

                st.warning(
                    "⚠️ EYES CLOSED"
                )

        if phone_detected:

            st.error(
                "📱 MOBILE PHONE DETECTED"
            )

        if face_detected:

            st.success(
                "Face detected"
            )

        else:

            st.warning(
                "Face not detected"
            )

    st.divider()

    # ========================================================
    # ROAD AWARENESS
    # ========================================================

    st.subheader(
        "🗺️ ROAD AWARENESS"
    )

    geo_left, geo_right = st.columns(
        [2, 1]
    )

    with geo_left:

        if geo_data.get("warning"):

            zone_type = geo_data.get(
                "type",
                "HAZARD"
            )

            zone_name = geo_data.get(
                "name",
                "Safety Zone"
            )

            distance = geo_data.get(
                "distance_meters",
                0
            )

            st.error(
                f"⚠️ {zone_type} AHEAD"
            )

            st.markdown(
                f"### {zone_name}"
            )

            st.warning(
                geo_data.get(
                    "message",
                    "Safety hazard ahead."
                )
            )

            st.write(
                f"📏 Distance: "
                f"**{distance:.0f} meters**"
            )

            st.markdown(
                "### 🐢 PLEASE SLOW DOWN"
            )

        elif geo_data.get("zone_detected"):

            st.info(
                f"📍 Nearest zone: "
                f"{geo_data.get('name')}"
            )

            st.write(
                f"Distance: "
                f"**{geo_data.get('distance_meters', 0):.0f} meters**"
            )

            st.success(
                "No immediate warning."
            )

        else:

            st.success(
                "🟢 No configured road hazard nearby."
            )

    with geo_right:

        st.metric(
            "LATITUDE",
            f"{st.session_state.latitude:.6f}"
        )

        st.metric(
            "LONGITUDE",
            f"{st.session_state.longitude:.6f}"
        )

        if geo_data.get("warning"):

            st.error(
                "ROAD ALERT ACTIVE"
            )

        else:

            st.success(
                "ROAD STATUS NORMAL"
            )

    st.divider()

    # ========================================================
    # SOS
    # ========================================================

    st.subheader(
        "🆘 EMERGENCY SOS"
    )

    if st.session_state.sos_countdown_active:

        st.error(
            "🚨 DRIVER UNRESPONSIVE"
        )

        countdown = (
            st.session_state.sos_countdown
        )

        st.markdown(
            f"# 🚨 SOS IN {countdown} SECONDS"
        )

        st.warning(
            "Driver response detected? "
            "Cancel the emergency procedure."
        )

        if st.button(
            "🛑 CANCEL SOS",
            use_container_width=True
        ):

            try:

                st.session_state.sos_manager.cancel()

            except Exception:

                pass

            st.session_state.sos_countdown_active = (
                False
            )

            st.session_state.sos_triggered = (
                False
            )

            st.session_state.sos_result = None

            st.session_state.emergency_active = (
                False
            )

            st.session_state.response_state = (
                "RESPONDED"
            )

            if safe_stop is not None:

                safe_stop.reset()

            try:

                st.session_state.alerts.stop_alarm()

            except Exception:

                pass

            st.rerun()

    elif st.session_state.sos_triggered:

        st.error(
            "🆘 EMERGENCY SOS ACTIVATED"
        )

        st.write(
            "The driver did not respond to the "
            "VigilDrive emergency warning."
        )

        result = (
            st.session_state.sos_result
        )

        if result:

            sms_result = result.get(
                "sms",
                {}
            )

            if sms_result.get("success"):

                st.success(
                    "📱 SOS SMS SENT"
                )

            elif sms_result.get("demo_mode"):

                st.warning(
                    "📱 SOS DEMO MODE"
                )

                st.caption(
                    "Configure Twilio credentials "
                    "to enable real SMS."
                )

            # ------------------------------------------------
            # Hospital
            # ------------------------------------------------

            hospital = (
                result
                .get("services", {})
                .get("hospital")
            )

            if hospital:

                st.write(
                    "### 🏥 Nearest Hospital"
                )

                st.info(
                    f"**{hospital['name']}**  \n"
                    f"Distance: "
                    f"{hospital['distance_km']} km  \n"
                    f"Emergency: "
                    f"{hospital.get('phone', 'N/A')}"
                )

            # ------------------------------------------------
            # Police
            # ------------------------------------------------

            police = (
                result
                .get("services", {})
                .get("police")
            )

            if police:

                st.write(
                    "### 🚓 Nearest Police Station"
                )

                st.info(
                    f"**{police['name']}**  \n"
                    f"Distance: "
                    f"{police['distance_km']} km  \n"
                    f"Emergency: "
                    f"{police.get('phone', 'N/A')}"
                )

            # ------------------------------------------------
            # Contacts
            # ------------------------------------------------

            st.write(
                "### 📞 Emergency Contacts"
            )

            contacts = (
                st.session_state
                .sos_manager
                .contacts
            )

            if contacts:

                for contact in contacts:

                    st.write(
                        f"📞 {contact.get('name')} — "
                        f"{contact.get('phone')}"
                    )

            else:

                st.warning(
                    "No emergency contacts configured."
                )

            # ------------------------------------------------
            # Location
            # ------------------------------------------------

            st.write(
                f"📍 GPS Location: "
                f"**{st.session_state.latitude:.6f}, "
                f"{st.session_state.longitude:.6f}**"
            )

    elif st.session_state.emergency_active:

        st.warning(
            "⚠️ EMERGENCY RESPONSE ACTIVE"
        )

    else:

        st.success(
            "🟢 SOS SYSTEM READY"
        )

        st.caption(
            "SOS activates after the driver remains "
            "unresponsive during a critical event."
        )

    st.divider()

    # ========================================================
    # SAFE STOP
    # ========================================================

    st.subheader(
        "🚗 EMERGENCY VEHICLE RESPONSE"
    )

    if st.session_state.emergency_active:

        st.error(
            "🚨 EMERGENCY RESPONSE ACTIVE"
        )

        st.write(
            "Safe-stop simulation is running."
        )

        st.metric(
            "SIMULATED VEHICLE SPEED",
            f"{st.session_state.safe_stop_speed} km/h"
        )

        st.progress(
            max(
                0,
                min(
                    st.session_state.safe_stop_speed,
                    80
                )
            ) / 80
        )

        if (
            st.session_state.safe_stop_speed
            <= 0
        ):

            st.success(
                "🛑 SIMULATED VEHICLE STOPPED SAFELY"
            )

    elif (
        st.session_state.response_state
        == "WAITING"
    ):

        st.warning(
            "⚠️ DRIVER RESPONSE CHECK ACTIVE"
        )

        st.write(
            "Please respond / open your eyes."
        )

    elif (
        st.session_state.response_state
        == "RESPONDED"
    ):

        st.success(
            "✅ DRIVER RESPONDED"
        )

    else:

        st.info(
            "Driver response system ready."
        )

    st.divider()

    # ========================================================
    # DRIVER ANALYSIS
    # ========================================================

    st.subheader(
        "🔍 DRIVER ANALYSIS"
    )

    a1, a2, a3 = st.columns(3)

    with a1:

        with st.container(border=True):

            st.write(
                "### 👤 FACE"
            )

            if face_detected:

                st.success(
                    "DETECTED"
                )

            else:

                st.warning(
                    "NOT DETECTED"
                )

            st.write(
                f"EAR: **{ear:.3f}**"
            )

            st.write(
                f"MAR: **{mar:.3f}**"
            )

    with a2:

        with st.container(border=True):

            st.write(
                "### 👁️ EYES"
            )

            if eyes_closed:

                st.error(
                    "CLOSED"
                )

            else:

                st.success(
                    "OPEN"
                )

            st.write(
                f"Closure: "
                f"**{closed_duration:.1f} sec**"
            )

    with a3:

        with st.container(border=True):

            st.write(
                "### 🧭 HEAD POSE"
            )

            st.write(
                f"Status: **{head_status}**"
            )

            st.write(
                f"Pitch: **{pitch:.1f}°**"
            )

            st.write(
                f"Yaw: **{yaw:.1f}°**"
            )

    st.divider()

    # ========================================================
    # PHONE DETECTION
    # ========================================================

    st.subheader(
        "📱 MOBILE PHONE DETECTION"
    )

    p1, p2 = st.columns(2)

    with p1:

        if phone_detected:

            st.error(
                "📱 MOBILE PHONE DETECTED"
            )

            st.write(
                f"Confidence: "
                f"**{phone_confidence * 100:.1f}%**"
            )

            st.warning(
                "Please stop using your phone."
            )

        else:

            st.success(
                "✅ NO MOBILE PHONE DETECTED"
            )

    with p2:

        st.metric(
            "PHONE COUNT",
            phone_data.get(
                "phone_count",
                0
            )
        )

    st.divider()

    # ========================================================
    # YAWNING
    # ========================================================

    yawn_col, mode_col = st.columns(
        2
    )

    with yawn_col:

        st.subheader(
            "😮 YAWNING ANALYSIS"
        )

        with st.container(border=True):

            if yawning:

                st.error(
                    "YAWNING DETECTED"
                )

            else:

                st.success(
                    "NORMAL"
                )

            st.metric(
                "Mouth Aspect Ratio",
                f"{mar:.3f}"
            )

    with mode_col:

        st.subheader(
            "🎯 MONITORING MODE"
        )

        with st.container(border=True):

            st.success(
                "FIXED THRESHOLD MONITORING ACTIVE"
            )

            st.write(
                "✓ Eye closure detection"
            )

            st.write(
                "✓ Drowsiness detection"
            )

            st.write(
                "✓ Yawning detection"
            )

            st.write(
                "✓ Head pose detection"
            )

            st.write(
                "✓ Mobile phone detection"
            )

            st.write(
                "✓ Risk assessment"
            )

            st.write(
                "✓ Emergency response"
            )

    st.divider()

    # ========================================================
    # RISK TREND
    # ========================================================

    st.subheader(
        "📈 RISK TREND"
    )

    history = list(
        st.session_state.risk_history
    )

    if len(history) >= 2:

        st.line_chart(
            history,
            height=220
        )

    else:

        st.info(
            "Risk trend will appear while monitoring."
        )


# ============================================================
# RUN DASHBOARD
# ============================================================

live_monitoring()


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "VigilDrive • Intelligent Driver Monitoring System "
    "• Computer Vision • Road Awareness • Emergency SOS"
)