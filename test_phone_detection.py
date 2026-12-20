import cv2
from modules.phone_detection import PhoneDetector


print("Loading phone detection model...")

detector = PhoneDetector()

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("ERROR: Could not open Camera 0.")
    raise SystemExit


print("Phone detection started.")
print("Hold a mobile phone in front of the camera.")
print("Press Q to quit.")


while True:

    success, frame = camera.read()

    if not success:
        print("ERROR: Could not read camera frame.")
        break

    # Mirror webcam
    frame = cv2.flip(frame, 1)

    # Detect phone
    detection = detector.detect(frame)

    # Draw detections
    frame = detector.draw_detections(
        frame,
        detection
    )

    # Display status
    if detection["phone_detected"]:

        text = (
            f"PHONE DETECTED | "
            f"Confidence: "
            f"{detection['phone_confidence'] * 100:.0f}%"
        )

        cv2.putText(
            frame,
            text,
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 165, 255),
            2
        )

        print(
            f"Phone detected: "
            f"{detection['phone_confidence'] * 100:.1f}%"
        )

    else:

        cv2.putText(
            frame,
            "NO PHONE DETECTED",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

    cv2.imshow(
        "VigilDrive - Phone Detection Test",
        frame
    )

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break


camera.release()
cv2.destroyAllWindows()

print("Phone detection test stopped.")