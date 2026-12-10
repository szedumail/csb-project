# NoteSite – Cyber Security Base 2026, Part VII project

NoteSite is a small Django web application for private notes. Users can register, log in, write and save notes, open their notes and search them by title. An admin account can see a security event log. The data is stored in SQLite.

**The application contains security flaws on purpose.** It was built as the course project for the University of Helsinki *Cyber Security Base* MOOC. Do not deploy it.

## The five flaws (OWASP Top 10, 2021)

| # | OWASP 2021 category | Where | Short description |
|---|---|---|---|
| 1 | A01 Broken Access Control | `notes/views.py` `note_detail` | IDOR: `/note/<id>/` shows any user's note |
| 2 | A02 Cryptographic Failures | `notes/views.py` `create_account` / `check_account_password` | Passwords stored and compared as plaintext |
| 3 | A03 Injection | `notes/views.py` `search` | Raw SQL built by string concatenation, which allows SQL injection |
| 4 | A07 Identification and Authentication Failures | `notes/views.py` `register_view` / `login_view` | Weak passwords accepted, unlimited login attempts |
| 5 | A09 Security Logging and Monitoring Failures | `notesite/settings.py`, `notes/views.py` | No logging of failed logins or other security events |

Every fix sits **in the same file, right next to the vulnerable code**, inside a block marked `# --- FIX n (uncomment) ---`. The vulnerable code is inside a block marked `# --- FLAW n (vulnerable) ---`. To apply a fix, comment out the FLAW block and uncomment the FIX block. Some FIX 5 logging lines are nested inside FIX 1 and FIX 4 blocks. No git branches are used.

`REPORT.md` describes each flaw in detail. `screenshots/` holds before and after screenshots for each flaw.

## Install and run

You need Python 3.10 or newer.

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

**Windows (PowerShell)**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000/. The `seed` command creates these demo accounts:

- `alice` / `alice-pass-2026`
- `bob` / `bob-pass-2026`
- `admin` / `admin-pass-2026` (can open `/security-log/`)

## Quick demo of the flaws

1. Log in as bob and open http://127.0.0.1:8000/note/2/. You can read Alice's private note (flaw 1).
2. As bob, search for `' OR '1'='1' --`. All users' notes are listed (flaw 3).
3. Search for `' UNION SELECT id, username, password FROM notes_account --`. The plaintext passwords are listed (flaws 2 and 3).
4. Register with the password `1`, or try wrong passwords for alice as often as you like (flaw 4).
5. Log in as admin and open `/security-log/`. Nothing has been recorded (flaw 5).

If you change the password storage (fix 2), delete `db.sqlite3` and run `migrate` and `seed` again so the stored passwords match the new format.
