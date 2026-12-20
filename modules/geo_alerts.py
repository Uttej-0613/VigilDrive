import json
import math
from pathlib import Path


class GeoAlertManager:
    """
    VigilDrive Geographic Road Awareness System.

    Prototype feature:
    - Checks driver's current coordinates
    - Finds configured safety zones ahead/nearby
    - Calculates distance
    - Generates driver warnings

    This is a prototype and does not provide
    safety-certified navigation.
    """

    def __init__(self, zones_file=None):

        project_root = Path(__file__).resolve().parents[1]

        if zones_file is None:
            zones_file = project_root / "data" / "zones.json"

        self.zones_file = Path(zones_file)

        self.zones = []

        self.load_zones()

    # ==========================================================
    # LOAD ZONES
    # ==========================================================

    def load_zones(self):

        try:

            if not self.zones_file.exists():

                print(
                    f"Geo zone file not found: "
                    f"{self.zones_file}"
                )

                self.zones = []

                return

            with open(
                self.zones_file,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, list):
                self.zones = data
            else:
                self.zones = []

        except Exception as e:

            print(
                f"Error loading geo zones: {e}"
            )

            self.zones = []

    # ==========================================================
    # HAVERSINE DISTANCE
    # ==========================================================

    @staticmethod
    def distance_km(
        latitude1,
        longitude1,
        latitude2,
        longitude2
    ):

        earth_radius = 6371.0

        lat1 = math.radians(latitude1)
        lat2 = math.radians(latitude2)

        delta_lat = math.radians(
            latitude2 - latitude1
        )

        delta_lon = math.radians(
            longitude2 - longitude1
        )

        a = (
            math.sin(delta_lat / 2) ** 2
            +
            math.cos(lat1)
            * math.cos(lat2)
            * math.sin(delta_lon / 2) ** 2
        )

        c = 2 * math.atan2(
            math.sqrt(a),
            math.sqrt(1 - a)
        )

        return earth_radius * c

    # ==========================================================
    # DISTANCE IN METERS
    # ==========================================================

    @classmethod
    def distance_meters(
        cls,
        latitude1,
        longitude1,
        latitude2,
        longitude2
    ):

        return cls.distance_km(
            latitude1,
            longitude1,
            latitude2,
            longitude2
        ) * 1000

    # ==========================================================
    # GET ZONE MESSAGE
    # ==========================================================

    @staticmethod
    def create_message(zone, distance):

        zone_type = str(
            zone.get("type", "HAZARD")
        ).upper()

        name = zone.get(
            "name",
            "Safety Zone"
        )

        if zone_type == "SCHOOL":

            return (
                f"🏫 SCHOOL ZONE AHEAD: {name}. "
                f"Please slow down and watch for pedestrians."
            )

        if zone_type == "ACCIDENT":

            return (
                f"🚧 ACCIDENT-PRONE AREA AHEAD: {name}. "
                f"Reduce speed and stay alert."
            )

        if zone_type == "HOSPITAL":

            return (
                f"🏥 HOSPITAL ZONE AHEAD: {name}. "
                f"Drive carefully and slow down."
            )

        if zone_type == "CONSTRUCTION":

            return (
                f"🚧 ROAD CONSTRUCTION AHEAD: {name}. "
                f"Reduce speed and proceed carefully."
            )

        if zone_type == "CROSSING":

            return (
                f"🚸 PEDESTRIAN CROSSING AHEAD: {name}. "
                f"Slow down and watch the road."
            )

        return (
            f"⚠️ SAFETY HAZARD AHEAD: {name}. "
            f"Please slow down and stay alert."
        )

    # ==========================================================
    # FIND NEAREST ZONE
    # ==========================================================

    def get_nearest_zone(
        self,
        latitude,
        longitude
    ):

        nearest_zone = None
        nearest_distance = float("inf")

        for zone in self.zones:

            try:

                zone_lat = float(
                    zone["latitude"]
                )

                zone_lon = float(
                    zone["longitude"]
                )

                distance = self.distance_meters(
                    latitude,
                    longitude,
                    zone_lat,
                    zone_lon
                )

                if distance < nearest_distance:

                    nearest_distance = distance
                    nearest_zone = zone

            except Exception:
                continue

        if nearest_zone is None:
            return None

        warning_distance = float(
            nearest_zone.get(
                "warning_distance",
                500
            )
        )

        return {
            "name": nearest_zone.get(
                "name",
                "Safety Zone"
            ),
            "type": nearest_zone.get(
                "type",
                "HAZARD"
            ),
            "latitude": float(
                nearest_zone["latitude"]
            ),
            "longitude": float(
                nearest_zone["longitude"]
            ),
            "distance_meters": round(
                nearest_distance,
                1
            ),
            "warning_distance": warning_distance,
            "message": self.create_message(
                nearest_zone,
                nearest_distance
            ),
            "warning": (
                nearest_distance <= warning_distance
            )
        }

    # ==========================================================
    # CHECK DRIVER LOCATION
    # ==========================================================

    def check_location(
        self,
        latitude,
        longitude
    ):

        result = self.get_nearest_zone(
            latitude,
            longitude
        )

        if result is None:

            return {
                "zone_detected": False,
                "warning": False,
                "name": "No configured zone",
                "type": "NONE",
                "distance_meters": None,
                "distance_km": None,
                "message": "No safety zone detected."
            }

        result["zone_detected"] = True

        result["distance_km"] = round(
            result["distance_meters"] / 1000,
            2
        )

        return result

    # ==========================================================
    # ALL NEARBY ZONES
    # ==========================================================

    def get_nearby_zones(
        self,
        latitude,
        longitude,
        radius_km=5
    ):

        nearby = []

        for zone in self.zones:

            try:

                distance = self.distance_km(
                    latitude,
                    longitude,
                    float(zone["latitude"]),
                    float(zone["longitude"])
                )

                if distance <= radius_km:

                    item = dict(zone)

                    item["distance_km"] = round(
                        distance,
                        2
                    )

                    nearby.append(item)

            except Exception:
                continue

        nearby.sort(
            key=lambda x: x["distance_km"]
        )

        return nearby