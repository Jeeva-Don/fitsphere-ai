# FitSphere AI — Intelligent Fitness Coaching & Gym Management Platform

Full-stack fitness platform with AI workout/diet recommendations, ML weight
prediction, and a **live camera-based exercise rep counter** (push-ups,
squats, bicep curls, jumping jacks) that scores your form and generates a
session report — all running locally.

---

## 1. Requirements

- Python 3.10+
- MySQL Server 8.0+ (running locally)
- A webcam (for the camera workout tracker feature)
- A modern browser (Chrome/Edge recommended) — camera tracking uses MediaPipe via CDN, so you need internet access the first time it loads

---

## 2. Setup Steps

### Step 1 — Extract the project
Unzip `fitsphere-ai.zip` and open a terminal inside the `fitsphere-ai` folder.

### Step 2 — Create a virtual environment (recommended)
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Create the MySQL database
Open MySQL (via terminal, MySQL Workbench, or phpMyAdmin) and run:
```bash
mysql -u root -p < database/schema.sql
```
This creates the `fitsphere_ai` database and all required tables, plus sample trainers.

### Step 5 — Configure environment variables
Copy `.env.example` to `.env` and edit it with your MySQL credentials:
```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```
Open `.env` and set `DB_PASSWORD` (and `DB_USER`/`DB_HOST` if different from defaults).

### Step 6 — Seed the admin account
```bash
python seed_database.py
```
This prints your admin login credentials:
```
Username : admin
Password : Admin@123
```
**Change this password after your first admin login** (update directly in the `admin` table or extend the admin panel with a change-password form).

### Step 7 — (Optional) Retrain the ML weight-prediction model
The trained model files are already included in `ml_model/`. Only run this if you want to regenerate them:
```bash
python ml_model/train_model.py
```

---

## 3. Run the Project

```bash
python app.py
```

Then open your browser at:
```
http://127.0.0.1:5000
```

- **User signup/login:** `http://127.0.0.1:5000/register`
- **Admin panel:** `http://127.0.0.1:5000/admin/login`
- **Camera workout tracker:** `http://127.0.0.1:5000/workout-tracker` (after logging in)

> Your browser will ask for camera permission when you click "Turn On Camera" — allow it. All pose detection runs locally in your browser; no video is uploaded anywhere.

---

## 4. Using the Camera Workout Tracker

1. Log in and go to **AI Coach → Live Camera Tracker** (or the dashboard shortcut).
2. Pick an exercise: Push-Ups, Squats, Bicep Curls, or Jumping Jacks.
3. Click **Turn On Camera** and allow browser camera access.
4. Stand back so your full body (or upper body, for curls) is visible in frame.
5. Perform the exercise — reps are counted automatically as you move through the up/down motion, and a live tally appears on the right.
6. Click **End Session & Get Report** when done — you'll see a full report: total reps per exercise, good-form vs. needs-work reps, calories burned, average rep time, and an overall form score.
7. Past sessions are saved under **AI Coach → Session History**, and session trends appear on the **Analytics** page.

---

## 5. Project Structure

```
fitsphere-ai/
├── app.py                      # Main Flask application (all routes)
├── seed_database.py            # Creates/updates the admin login
├── requirements.txt
├── .env.example
├── database/
│   └── schema.sql              # Full MySQL schema + seed data
├── ml_model/
│   ├── train_model.py          # Trains the Linear Regression weight-prediction model
│   ├── recommendation_engine.py# BMI/calorie calculators + AI workout/diet recommender
│   ├── scaler.pkl               # Pre-trained (already generated)
│   ├── weight_model_30.pkl      # Pre-trained (already generated)
│   ├── weight_model_90.pkl      # Pre-trained (already generated)
│   └── weight_model_300.pkl     # Pre-trained (already generated)
├── static/
│   ├── css/style.css
│   └── js/
│       ├── main.js
│       └── workout_tracker.js   # Camera-based rep counting logic (MediaPipe Pose)
└── templates/
    ├── base.html, index.html, login.html, register.html, ...
    ├── workout_tracker.html     # Camera tracker page
    ├── workout_report.html      # Session report page
    ├── workout_history.html     # Past sessions list
    └── admin/                   # Admin panel templates
```

---

## 6. Troubleshooting

- **"Can't connect to MySQL server"** → confirm MySQL is running and `.env` credentials are correct.
- **Camera tracker shows a black box / no skeleton** → ensure you're in a well-lit room, full body in frame, and that your browser allowed camera access (check the address-bar camera icon).
- **Rep count not increasing** → move slower and through a fuller range of motion; the counter needs a clear "down" and "up" position to register one rep.
- **`ModuleNotFoundError`** → make sure your virtual environment is activated before `pip install -r requirements.txt`.
