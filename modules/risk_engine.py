class RiskEngine:
    """
    VigilDrive Risk Engine

    Prototype risk scoring system for driver monitoring.
    This is not safety-certified and must not control a real vehicle.
    """

    def calculate(
        self,
        ear,
        mar,
        head_status,
        closed_duration,
        phone=False,
        yawning=False
    ):
        score = 0

        # ---------------------------------------------------------
        # 1. EYE CLOSURE / DROWSINESS
        # ---------------------------------------------------------
        if closed_duration >= 3.0:
            # Long eye closure = serious drowsiness
            score += 60

        elif closed_duration >= 2.0:
            # Sustained eye closure
            score += 40

        elif closed_duration >= 1.0:
            # Moderate eye closure
            score += 25

        elif ear < 0.20:
            # Short / partial eye closure
            score += 10

        # ---------------------------------------------------------
        # 2. YAWNING
        # ---------------------------------------------------------
        if yawning:
            score += 15

        elif mar > 0.45:
            # Fallback mouth-opening detection
            score += 15

        # ---------------------------------------------------------
        # 3. HEAD POSE / DISTRACTION
        # ---------------------------------------------------------
        if head_status == "LOOKING_AWAY":
            score += 20

        elif head_status == "LOOKING_DOWN":
            score += 20

        elif head_status == "LOOKING_UP":
            score += 15

        # IMPORTANT:
        # LOOKING_FORWARD adds ZERO risk.
        # Normal driving should therefore remain SAFE.
        
        # ---------------------------------------------------------
        # 4. PHONE DISTRACTION
        # ---------------------------------------------------------
        if phone:
            score += 30

        # ---------------------------------------------------------
        # FINAL SCORE
        # ---------------------------------------------------------
        return min(score, 100)

    def level(self, score):
        """
        Convert numerical risk score into a risk level.
        """

        if score < 25:
            return "SAFE"

        elif score < 50:
            return "CAUTION"

        elif score < 75:
            return "WARNING"

        else:
            return "CRITICAL"