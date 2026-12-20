import cv2
from ultralytics import YOLO

class PhoneDetector:
    """
    VigilDrive mobile phone detector.

    Uses a YOLO object-detection model to detect
    mobile phones in the camera frame.
    """

    def __init__(
        self,
        model_name="yolo11n.pt",
        confidence=0.40
    ):
        self.confidence = confidence

        # Load YOLO model
        self.model = YOLO(model_name)

        # COCO class ID for cell phone
        self.PHONE_CLASS_ID = 67

    def detect(self, frame):
        """
        Detect mobile phones in a single OpenCV frame.

        Returns:
            {
                "phone_detected": bool,
                "phone_count": int,
                "phone_confidence": float,
                "boxes": list
            }
        """

        phone_detected = False
        phone_count = 0
        highest_confidence = 0.0
        boxes = []

        try:
            results = self.model.predict(
                source=frame,
                conf=self.confidence,
                verbose=False
            )

            if not results:
                return {
                    "phone_detected": False,
                    "phone_count": 0,
                    "phone_confidence": 0.0,
                    "boxes": []
                }

            result = results[0]

            if result.boxes is None:
                return {
                    "phone_detected": False,
                    "phone_count": 0,
                    "phone_confidence": 0.0,
                    "boxes": []
                }

            for box in result.boxes:

                class_id = int(
                    box.cls[0].item()
                )

                confidence = float(
                    box.conf[0].item()
                )

                # Only process cell-phone detections
                if class_id != self.PHONE_CLASS_ID:
                    continue

                coordinates = box.xyxy[0].tolist()

                x1, y1, x2, y2 = [
                    int(value)
                    for value in coordinates
                ]

                phone_detected = True
                phone_count += 1

                highest_confidence = max(
                    highest_confidence,
                    confidence
                )

                boxes.append(
                    {
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2,
                        "confidence": confidence
                    }
                )

        except Exception as e:
            print(
                f"Phone detection error: {e}"
            )

        return {
            "phone_detected": phone_detected,
            "phone_count": phone_count,
            "phone_confidence": highest_confidence,
            "boxes": boxes
        }

    def draw_detections(
        self,
        frame,
        detection_data
    ):
        """
        Draw phone detection boxes on an OpenCV frame.
        """

        if not detection_data:
            return frame

        boxes = detection_data.get(
            "boxes",
            []
        )

        for box in boxes:

            x1 = box["x1"]
            y1 = box["y1"]
            x2 = box["x2"]
            y2 = box["y2"]

            confidence = box["confidence"]

            # Draw bounding box
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 165, 255),
                2
            )

            label = (
                f"PHONE "
                f"{confidence * 100:.0f}%"
            )

            cv2.putText(
                frame,
                label,
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 165, 255),
                2
            )

        return frame