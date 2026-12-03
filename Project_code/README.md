# AdaptiveLearn (MySQL edition)

This version uses **MySQL** instead of SQLite for users, course enrollments, quiz attempts, and mistakes. The existing HTML/CSS header, separate Student and Faculty dashboards, course lessons, and quiz workflow are retained.

## 1. Create the database

Start MySQL Server (for example, through MySQL Workbench or the Windows Services panel), then run this SQL in MySQL Workbench:

```sql
CREATE DATABASE adaptivelearn
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

The app creates its tables automatically on startup. See `schema.sql` for the equivalent table definitions.

## 2. Set your MySQL credentials in PowerShell

Open PowerShell in the `AdaptiveLearn_New` project folder. Set the password for your local MySQL `root` account (replace `YOUR_MYSQL_PASSWORD`):

```powershell
$env:DB_HOST = "127.0.0.1"
$env:DB_PORT = "3306"
$env:DB_USER = "root"
$env:DB_PASSWORD = "YOUR_MYSQL_PASSWORD"
$env:DB_NAME = "adaptivelearn"
```

If your MySQL root account has no password, use `$env:DB_PASSWORD = ""`.

## 3. Install dependencies and start

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

Then open http://127.0.0.1:5000.

## Notes

- Keep the PowerShell window open while using the site; the environment variables apply to that window.
- The database name must exist before starting the app. If MySQL is not running or the password is incorrect, startup will show a connection error.
- Existing SQLite records are **not automatically copied** into MySQL. Keep your old `adaptivelearn.db` backup until you decide whether you need a data migration.
- Change `ADAPTIVELEARN_SECRET` to a private random value before deploying outside your local machine.
