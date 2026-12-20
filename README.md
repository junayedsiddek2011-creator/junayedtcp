# JUNAYED TCP WEB

A Flask dashboard wrapper for the supplied TCP bot source.

## Run locally
1. Use Python 3.10 or 3.11.
2. Install dependencies: `pip install -r requirements.txt`
3. Set `WEB_PASSWORD` to a strong dashboard password.
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`

Default local dashboard password (change before use): `junayed123`.

## Deploy to Render
1. Upload the complete extracted project to a GitHub repository.
2. Create a Render Web Service from that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app --workers 1 --threads 8 --timeout 120`
5. Add environment variable `WEB_PASSWORD` with a strong dashboard password.
6. Add `SECRET_KEY` with a long random value.

The bot is launched as a child process from the dashboard. Keep one web instance/worker; this project is not configured for multi-instance bot process coordination. Some third-party game endpoints and the original bot source may change or stop working independently of the dashboard. Only use accounts you own or are authorized to use.
