import time
import threading
import winsound


class AlertManager:

    def __init__(self):

        self.current_level = "SAFE"

        # Normal risk alert
        self.last_beep_time = 0
        self.beep_cooldown = 2.0

        # Drowsiness alarm
        self.alarm_active = False
        self.alarm_thread = None
        self.stop_alarm_flag = False

        # Mobile phone alert
        self.last_phone_alert_time = 0
        self.phone_alert_cooldown = 4.0

    # =========================================================
    # NORMAL BEEP
    # =========================================================

    def beep(self):

        current_time = time.time()

        if (
            current_time - self.last_beep_time
            < self.beep_cooldown
        ):
            return

        self.last_beep_time = current_time

        try:
            winsound.Beep(
                1500,
                300
            )
        except Exception:
            pass

    # =========================================================
    # VOICE ALERT
    # =========================================================

    def speak(self, message):

        def worker():

            try:

                # Escape apostrophes for PowerShell
                safe_message = message.replace(
                    "'",
                    "''"
                )

                command = (
                    "Add-Type -AssemblyName System.Speech; "
                    "$speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    f"$speak.Speak('{safe_message}')"
                )

                import subprocess

                subprocess.Popen(
                    [
                        "powershell",
                        "-Command",
                        command
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

            except Exception:
                pass

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    # =========================================================
    # MOBILE PHONE ALERT
    # =========================================================

    def phone_alert(self):

        current_time = time.time()

        # Prevent repeated alerts every frame
        if (
            current_time - self.last_phone_alert_time
            < self.phone_alert_cooldown
        ):
            return

        self.last_phone_alert_time = current_time

        print(
            "📱 MOBILE PHONE DETECTED - DRIVER ALERT"
        )

        # Beep
        try:

            winsound.Beep(
                2200,
                500
            )

        except Exception:
            pass

        # Voice
        self.speak(
            "Please don't use your mobile phone while driving."
        )

    # =========================================================
    # CONTINUOUS DROWSINESS ALARM
    # =========================================================

    def start_alarm(self):

        if self.alarm_active:
            return

        self.alarm_active = True
        self.stop_alarm_flag = False

        self.alarm_thread = threading.Thread(
            target=self._alarm_worker,
            daemon=True
        )

        self.alarm_thread.start()

    def _alarm_worker(self):

        while (
            self.alarm_active
            and not self.stop_alarm_flag
        ):

            try:

                winsound.Beep(
                    2000,
                    500
                )

            except Exception:
                pass

            time.sleep(0.2)

    # =========================================================
    # STOP ALARM
    # =========================================================

    def stop_alarm(self):

        self.alarm_active = False
        self.stop_alarm_flag = True

    # =========================================================
    # UPDATE
    # =========================================================

    def update(
        self,
        risk_level,
        eyes_closed=False,
        closed_duration=0.0
    ):

        self.current_level = risk_level

        # ---------------------------------------------
        # Critical drowsiness
        # ---------------------------------------------

        if (
            eyes_closed
            and closed_duration >= 3.0
        ):

            self.start_alarm()

            self.speak(
                "Driver alert, stay focused."
            )

            return

        # ---------------------------------------------
        # Warning / caution
        # ---------------------------------------------

        if risk_level in (
            "WARNING",
            "CRITICAL"
        ):

            self.beep()

        # ---------------------------------------------
        # Eyes opened again
        # ---------------------------------------------

        if not eyes_closed:

            self.stop_alarm()

    # =========================================================
    # SHUTDOWN
    # =========================================================

    def shutdown(self):

        self.stop_alarm()