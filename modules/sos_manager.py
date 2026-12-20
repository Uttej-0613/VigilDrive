import os
import json
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()


class SOSManager:

    def __init__(
        self,
        countdown_seconds=10
    ):

        self.countdown_seconds = (
            countdown_seconds
        )

        self.active = False
        self.triggered = False

        self.start_time = None

        # Telegram configuration
        self.bot_token = os.getenv(
            "TELEGRAM_BOT_TOKEN"
        )

        self.chat_id = os.getenv(
            "TELEGRAM_CHAT_ID"
        )

        # Emergency contacts
        self.contacts = (
            self._load_contacts()
        )

    # =========================================================
    # LOAD CONTACTS
    # =========================================================

    def _load_contacts(self):

        contacts_file = (
            Path(__file__).resolve()
            .parents[1]
            / "data"
            / "emergency_contacts.json"
        )

        try:

            if contacts_file.exists():

                with open(
                    contacts_file,
                    "r",
                    encoding="utf-8"
                ) as f:

                    data = json.load(f)

                if isinstance(
                    data,
                    list
                ):
                    return data

                if isinstance(
                    data,
                    dict
                ):
                    return data.get(
                        "contacts",
                        []
                    )

        except Exception as e:

            print(
                "Warning: unable to load "
                f"emergency contacts: {e}"
            )

        return []

    # =========================================================
    # COUNTDOWN
    # =========================================================

    @property
    def remaining_seconds(self):

        if (
            not self.active
            or self.start_time is None
        ):

            return 0

        elapsed = (
            time.time()
            - self.start_time
        )

        remaining = max(
            0,
            self.countdown_seconds
            - int(elapsed)
        )

        if remaining <= 0:

            self.active = False
            self.triggered = True

            return 0

        return remaining

    # =========================================================
    # START COUNTDOWN
    # =========================================================

    def start_countdown(self):

        self.start_time = time.time()

        self.active = True
        self.triggered = False

    # =========================================================
    # CANCEL
    # =========================================================

    def cancel(self):

        self.active = False
        self.triggered = False
        self.start_time = None

    # =========================================================
    # TELEGRAM MESSAGE
    # =========================================================

    def send_telegram_message(
        self,
        message
    ):

        if not self.bot_token:

            return {
                "success": False,
                "demo_mode": False,
                "sent_to": [],
                "error":
                    "TELEGRAM_BOT_TOKEN is missing"
            }

        if not self.chat_id:

            return {
                "success": False,
                "demo_mode": False,
                "sent_to": [],
                "error":
                    "TELEGRAM_CHAT_ID is missing"
            }

        url = (
            "https://api.telegram.org/bot"
            f"{self.bot_token}"
            "/sendMessage"
        )

        try:

            response = requests.post(
                url,
                json={
                    "chat_id": self.chat_id,
                    "text": message
                },
                timeout=10
            )

            result = response.json()

            if result.get("ok"):

                print(
                    "Telegram SOS sent successfully!"
                )

                return {
                    "success": True,
                    "demo_mode": False,
                    "sent_to": [
                        self.chat_id
                    ],
                    "error": None
                }

            return {
                "success": False,
                "demo_mode": False,
                "sent_to": [],
                "error":
                    result.get(
                        "description",
                        "Telegram API error"
                    )
            }

        except Exception as e:

            return {
                "success": False,
                "demo_mode": False,
                "sent_to": [],
                "error": str(e)
            }

    # =========================================================
    # COMPATIBILITY METHOD
    # Dashboard calls send_sms(), but it sends through Telegram
    # =========================================================

    def send_sms(
        self,
        message
    ):

        result = (
            self.send_telegram_message(
                message
            )
        )

        result["channel"] = "Telegram"

        return result

    # =========================================================
    # CREATE SOS MESSAGE
    # =========================================================

    @staticmethod
    def create_message(
        latitude,
        longitude,
        risk_level,
        zone_message=""
    ):

        zone_text = (
            zone_message
            if zone_message
            else
            "No additional road hazard information."
        )

        return (
            "🚨 VIGILDRIVE EMERGENCY ALERT 🚨\n\n"

            "Driver safety system detected "
            "a critical condition.\n\n"

            f"Risk Level: {risk_level}\n"

            "Reason: Driver unresponsive\n\n"

            f"📍 Location: "
            f"{latitude:.6f}, "
            f"{longitude:.6f}\n"

            f"🗺️ Road Status: "
            f"{zone_text}\n\n"

            "Please check the driver immediately."
        )

    # =========================================================
    # DIRECT SOS TEST
    # =========================================================

    def send_sos(self):

        message = self.create_message(
            17.385000,
            78.486700,
            "CRITICAL",
            "VigilDrive Demo"
        )

        return (
            self.send_telegram_message(
                message
            )
        )