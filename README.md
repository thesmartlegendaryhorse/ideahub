# IdeaHub

IdeaHub is a Flask, Jinja, and SQLite community platform for proposing ideas, reviewing them, voting, and discussing approved projects.

## Quickstart
### 1. Python and virtual environment
Use Python 3. TODO: ask the author for the minimum supported Python version.

**Linux/macOS**
```bash
python3 -m venv venv
source venv/bin/activate
```
**Windows**
```powershell
py -m venv venv
venv\Scripts\activate
```

### 2. Install dependencies
```bash
python -m pip install -r requirements.txt
```

### 3. Run the app
```bash
python app.py
```
Open **http://127.0.0.1:5000** in a browser.

## Seeded accounts
| Username | Email | Password |
|---|---|---|
| ahmed | ahmed@example.com | password |
| sara | sara@example.com | password |
| admin | admin@example.com | password |

## Optional Google sign-in
Google sign-in is optional. The app works without it.

```bash
export GOOGLE_CLIENT_ID="your-google-oauth-client-id"
export GOOGLE_CLIENT_SECRET="your-google-oauth-client-secret"
export IDEAHUB_SECRET_KEY="replace-with-a-long-random-secret"
```
On Windows PowerShell, use `setx` or set these as environment variables in the current PowerShell session. Add this exact redirect URI in Google Cloud Console:

```text
http://127.0.0.1:5000/login/google/callback
```
For implementation details and database decisions, see [PROJECT_REPORT.md](PROJECT_REPORT.md).  
For a chronological record of project and UI decisions, see [DECISIONS.md](DECISIONS.md).
