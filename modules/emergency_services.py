import math


class EmergencyServices:
    """
    VigilDrive emergency service locator.

    Prototype implementation:
    Uses a configurable local database of hospitals
    and police stations.

    For production deployment this should be connected
    to a verified maps/emergency-services API.
    """

    def __init__(self):

        self.services = [

            {
                "name": "Demo Emergency Hospital",
                "type": "HOSPITAL",
                "latitude": 17.3850,
                "longitude": 78.4867,
                "phone": "108"
            },

            {
                "name": "Demo Police Station",
                "type": "POLICE",
                "latitude": 17.3900,
                "longitude": 78.4800,
                "phone": "112"
            },

            {
                "name": "Demo Medical Center",
                "type": "HOSPITAL",
                "latitude": 17.4000,
                "longitude": 78.4900,
                "phone": "108"
            },

            {
                "name": "Demo Police Station 2",
                "type": "POLICE",
                "latitude": 17.3750,
                "longitude": 78.4700,
                "phone": "112"
            }

        ]

    # ==========================================================
    # DISTANCE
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

        d_lat = math.radians(
            latitude2 - latitude1
        )

        d_lon = math.radians(
            longitude2 - longitude1
        )

        a = (
            math.sin(d_lat / 2) ** 2
            +
            math.cos(lat1)
            * math.cos(lat2)
            * math.sin(d_lon / 2) ** 2
        )

        c = 2 * math.atan2(
            math.sqrt(a),
            math.sqrt(1 - a)
        )

        return earth_radius * c

    # ==========================================================
    # FIND NEAREST SERVICE
    # ==========================================================

    def find_nearest(
        self,
        latitude,
        longitude,
        service_type
    ):

        service_type = service_type.upper()

        nearest = None
        nearest_distance = float("inf")

        for service in self.services:

            if service["type"] != service_type:
                continue

            try:

                distance = self.distance_km(
                    latitude,
                    longitude,
                    float(service["latitude"]),
                    float(service["longitude"])
                )

                if distance < nearest_distance:

                    nearest_distance = distance
                    nearest = dict(service)

            except Exception:
                continue

        if nearest is None:
            return None

        nearest["distance_km"] = round(
            nearest_distance,
            2
        )

        return nearest

    # ==========================================================
    # NEAREST HOSPITAL
    # ==========================================================

    def nearest_hospital(
        self,
        latitude,
        longitude
    ):

        return self.find_nearest(
            latitude,
            longitude,
            "HOSPITAL"
        )

    # ==========================================================
    # NEAREST POLICE
    # ==========================================================

    def nearest_police(
        self,
        latitude,
        longitude
    ):

        return self.find_nearest(
            latitude,
            longitude,
            "POLICE"
        )

    # ==========================================================
    # GET ALL EMERGENCY SERVICES
    # ==========================================================

    def locate_services(
        self,
        latitude,
        longitude
    ):

        return {
            "hospital": self.nearest_hospital(
                latitude,
                longitude
            ),
            "police": self.nearest_police(
                latitude,
                longitude
            )
        }