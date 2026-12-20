# VigilDrive

**Intelligent driver-monitoring research prototype (Windows-oriented).** Uses computer vision and facial landmarks to estimate fatigue signals and demonstrate warning workflows. **Not a certified safety system.**

## Features

- Webcam-based facial landmark analysis: eye closure, yawning and head pose.
- Experimental risk scoring and warnings.
- Optional YOLO-based mobile phone detection.
- Streamlit dashboard, software-only safe-stop simulation and demonstration incident data.
- Optional Telegram notifications (require user configuration and network access).

## Requirements

- Windows with Python and a working webcam; some alerts rely on `winsound` and Windows PowerShell.
- Install compatible Python versions of MediaPipe, OpenCV and PyTorch/Ultralytics for your platform. Consider a fresh virtual environment.
- Model assets `assets/models/face_landmarker.task` and `yolo11n.pt` are bundled for reproducibility. Review the upstream model terms before redistribution or commercial use.

## Setup (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

For the dashboard run `streamlit run ui/dashboard.py` instead. To test phone detection, run `python test_phone_detection.py`. Stop a webcam window with `q` when supported.

## Optional local configuration

Copy `.env.example` to `.env` to configure Telegram, and `data/emergency_contacts.example.json` to `data/emergency_contacts.json` to configure local contacts. Do not commit tokens or personal contact details. The legacy `modules_sos_manager.py` uses Twilio; install `twilio` separately only if using that module.

## Validation status and limitations

All Python source files passed syntax compilation during review. Camera, model inference, emergency notifications and full UI operation **were not hardware-tested**. Emergency-service locations in the code are placeholders; never treat them as verified real-world services. The virtual safe-stop is purely simulated and cannot control a vehicle. Do not use VigilDrive to make safety-critical driving decisions or as a substitute for safe driving.

## License

No open-source license is granted by this repository unless a license file is added.
