import os
import json
import time
import threading
from pathlib import Path

from dotenv import load_dotenv
from twilio.rest import Client


class SOSManager:
    """
    VigilDrive Emergency SOS Manager

    Features:
    - Emergency contact storage
    - SOS countdown
    - Emergency message generation
    - Twilio SMS integration
    - Demo mode when Twilio is not configured
    """

    def __init__(self, contacts_file=None, countdown_seconds=10):

        # Project root
        self.project_root = Path(__file__).resolve().parents[1]

        # Load .env from project root
        load_dotenv(self.project_root / ".env")

        # Contacts file
        if contacts_file is None:
            contacts_file = (
                self.project_root
                / "data"
                / "emergency_contacts.json"
            )

        self.contacts_file = Path(contacts_file)

        self.countdown_seconds = countdown_seconds

        self.contacts = []

        self.active = False
        self.cancelled = False
        self.triggered = False

        self.remaining_seconds = countdown_seconds

        self.thread = None

        self.load_contacts()

    # ==========================================================
    # LOAD CONTACTS
    # ==========================================================

    def load_contacts(self):

        try:

            if not self.contacts_file.exists():
                self.contacts = []
                return

            with open(
                self.contacts_file,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            # Support both:
            # [ {...}, {...} ]
            #
            # and:
            # {"contacts": [ {...}, {...} ]}

            if isinstance(data, list):

                self.contacts = data

            elif isinstance(data, dict):

                self.contacts = data.get(
                    "contacts",
                    []
                )

            else:

                self.contacts = []

        except Exception as e:

            print(
                f"SOS contact loading error: {e}"
            )

            self.contacts = []

    # ==========================================================
    # SAVE CONTACTS
    # ==========================================================

    def save_contacts(self):

        try:

            self.contacts_file.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            # Save in the same format expected by the project
            data = {
                "contacts": self.contacts
            }

            with open(
                self.contacts_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    data,
                    file,
                    indent=4
                )

            return True

        except Exception as e:

            print(
                f"Unable to save contacts: {e}"
            )

            return False

    # ==========================================================
    # ADD CONTACT
    # ==========================================================

    def add_contact(self, name, phone, primary=False):

        contact = {
            "name": name,
            "phone": phone,
            "primary": primary
        }

        self.contacts.append(contact)

        return self.save_contacts()

    # ==========================================================
    # GET PRIMARY CONTACT
    # ==========================================================

    def get_primary_contact(self):

        for contact in self.contacts:

            if contact.get("primary") is True:
                return contact

        if self.contacts:
            return self.contacts[0]

        return None

    # ==========================================================
    # EMERGENCY MESSAGE
    # ==========================================================

    @staticmethod
    def create_message(
        latitude,
        longitude,
        risk_level="CRITICAL",
        zone_message=""
    ):

        message = (
            "VIGILDRIVE EMERGENCY SOS\n\n"
            "A critical driver-safety event "
            "has been detected.\n\n"
            f"Risk Level: {risk_level}\n"
            f"Location: {latitude:.6f}, "
            f"{longitude:.6f}\n"
        )

        if zone_message:

            message += (
                f"\nRoad Alert: "
                f"{zone_message}\n"
            )

        message += (
            "\nPlease contact the driver "
            "and emergency services immediately."
        )

        return message

    # ==========================================================
    # START COUNTDOWN
    # ==========================================================

    def start_countdown(
        self,
        on_tick=None,
        on_trigger=None
    ):

        if self.active:
            return False

        self.active = True
        self.cancelled = False
        self.triggered = False

        self.remaining_seconds = (
            self.countdown_seconds
        )

        self.thread = threading.Thread(
            target=self._countdown_worker,
            args=(on_tick, on_trigger),
            daemon=True
        )

        self.thread.start()

        return True

    # ==========================================================
    # COUNTDOWN WORKER
    # ==========================================================

    def _countdown_worker(
        self,
        on_tick,
        on_trigger
    ):

        while (
            self.remaining_seconds > 0
            and self.active
            and not self.cancelled
        ):

            if on_tick is not None:

                try:
                    on_tick(
                        self.remaining_seconds
                    )

                except Exception:
                    pass

            time.sleep(1)

            self.remaining_seconds -= 1

        if (
            self.active
            and not self.cancelled
            and self.remaining_seconds <= 0
        ):

            self.triggered = True

            if on_trigger is not None:

                try:
                    on_trigger()

                except Exception:
                    pass

        self.active = False

    # ==========================================================
    # CANCEL SOS
    # ==========================================================

    def cancel(self):

        self.cancelled = True
        self.active = False
        self.triggered = False

        self.remaining_seconds = (
            self.countdown_seconds
        )

    # ==========================================================
    # SEND SMS
    # ==========================================================

    def send_sms(self, message):

        """
        Send SOS SMS using Twilio.

        Required .env variables:

        TWILIO_ACCOUNT_SID
        TWILIO_AUTH_TOKEN
        TWILIO_PHONE_NUMBER
        """

        account_sid = os.getenv(
            "TWILIO_ACCOUNT_SID"
        )

        auth_token = os.getenv(
            "TWILIO_AUTH_TOKEN"
        )

        twilio_number = os.getenv(
            "TWILIO_PHONE_NUMBER"
        )

        # ------------------------------------------------------
        # DEMO MODE
        # ------------------------------------------------------

        if not (
            account_sid
            and auth_token
            and twilio_number
        ):

            print(
                "\nSOS DEMO MODE"
            )

            print(
                "Twilio credentials are not configured."
            )

            return {
                "success": False,
                "demo_mode": True,
                "sent_to": []
            }

        # ------------------------------------------------------
        # TWILIO
        # ------------------------------------------------------

        try:

            client = Client(
                account_sid,
                auth_token
            )

            sent_to = []
            failed = []

            for contact in self.contacts:

                phone = contact.get("phone")

                if not phone:
                    continue

                try:

                    result = client.messages.create(
                        body=message,
                        from_=twilio_number,
                        to=phone
                    )

                    sent_to.append({
                        "name": contact.get(
                            "name",
                            "Emergency Contact"
                        ),
                        "phone": phone,
                        "sid": result.sid
                    })

                    print(
                        f"SMS sent successfully to "
                        f"{contact.get('name', 'Contact')}"
                    )

                except Exception as e:

                    failed.append({
                        "phone": phone,
                        "error": str(e)
                    })

                    print(
                        f"SMS failed for "
                        f"{phone}: {e}"
                    )

            return {
                "success": len(sent_to) > 0,
                "demo_mode": False,
                "sent_to": sent_to,
                "failed": failed
            }

        except Exception as e:

            print(
                f"Twilio connection error: {e}"
            )

            return {
                "success": False,
                "demo_mode": False,
                "sent_to": [],
                "error": str(e)
            }

    # ==========================================================
    # SEND SOS
    # ==========================================================

    def send_sos(
        self,
        latitude,
        longitude,
        risk_level="CRITICAL",
        zone_message=""
    ):

        message = self.create_message(
            latitude=latitude,
            longitude=longitude,
            risk_level=risk_level,
            zone_message=zone_message
        )

        print("\n" + "=" * 60)
        print("VIGILDRIVE EMERGENCY SOS")
        print("=" * 60)
        print(message)
        print("=" * 60)

        return self.send_sms(message)

    # ==========================================================
    # TEST SOS
    # ==========================================================

    def test_sos(self):

        print("\n")
        print("=" * 60)
        print("VIGILDRIVE SOS TEST")
        print("=" * 60)

        if not self.contacts:

            print(
                "ERROR: No emergency contacts found."
            )

            print(
                f"Check this file:\n"
                f"{self.contacts_file}"
            )

            return

        print("\nEmergency contacts:")

        for contact in self.contacts:

            print(
                f"  - {contact.get('name', 'Unknown')}: "
                f"{contact.get('phone', 'No number')}"
            )

        print("\nSending TEST SOS...")

        message = (
            "VIGILDRIVE TEST SOS\n\n"
            "This is a test message from "
            "the VigilDrive emergency system.\n\n"
            "No emergency has occurred.\n"
            "Testing SOS communication only."
        )

        result = self.send_sms(message)

        print("\nResult:")
        print(result)

        return result


# ==============================================================
# STANDALONE TEST
# ==============================================================

if __name__ == "__main__":

    print()
    print("=" * 60)
    print("VIGILDRIVE SOS MANAGER TEST")
    print("=" * 60)

    try:

        sos = SOSManager()

        print(
            f"\nContacts file:"
            f"\n{sos.contacts_file}"
        )

        print(
            f"\nContacts loaded: "
            f"{len(sos.contacts)}"
        )

        if sos.contacts:

            for contact in sos.contacts:

                print(
                    f"  {contact.get('name', 'Unknown')}"
                    f" -> "
                    f"{contact.get('phone', 'No number')}"
                )

        else:

            print(
                "\nWARNING: No emergency contacts "
                "are configured."
            )

        # Check Twilio configuration
        print("\nTwilio configuration:")

        print(
            "  Account SID:",
            "Configured"
            if os.getenv("TWILIO_ACCOUNT_SID")
            else "Missing"
        )

        print(
            "  Auth Token:",
            "Configured"
            if os.getenv("TWILIO_AUTH_TOKEN")
            else "Missing"
        )

        print(
            "  Phone Number:",
            "Configured"
            if os.getenv("TWILIO_PHONE_NUMBER")
            else "Missing"
        )

        print("\n" + "-" * 60)

        choice = input(
            "\nSend a TEST SOS SMS now? (yes/no): "
        ).strip().lower()

        if choice in ("yes", "y"):

            sos.test_sos()

        else:

            print(
                "\nTest SMS cancelled."
            )

    except Exception as e:

        print("\nERROR:")
        print(e)

    print("\nTest finished.")