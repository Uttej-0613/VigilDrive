# VigilDrive

Windows-oriented driver-monitoring research prototype using facial landmarks, experimental risk scoring, YOLO phone detection and a Streamlit dashboard.

**Not a certified vehicle safety product. Do not rely on it for emergency decisions or vehicle control.** Its safe-stop behavior is a software simulation, and emergency service data are placeholders.

## Local setup (once source files are imported)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

For the optional dashboard: `streamlit run ui/dashboard.py`.

The project uses a webcam and Windows-specific alert features. MediaPipe and Ultralytics model assets are included in the reviewed source archive. Emergency contacts and notification tokens must stay out of Git.

## Publication status

**Repository source import is incomplete.** The reviewed source package was prepared separately, but the full application files and model weights are not yet present in this GitHub repository. Python syntax validation passed; camera, inference, notifications and end-to-end operation remain unverified.

No open-source license is granted unless a license is added.
