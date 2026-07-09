"""
FitSphere AI - Intelligent Fitness Coaching and Gym Management Platform
=========================================================================
Main Flask Application
"""

import os
import sys
from datetime import datetime, timedelta, date
from functools import wraps

import bcrypt
import pymysql
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify
)
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(__file__), "ml_model"))
from recommendation_engine import (
    calculate_bmi, bmi_category, calculate_calories,
    generate_workout_plan, generate_diet_plan, evaluate_badge
)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fitsphere-dev-secret-key-change-in-production")
app.config["SESSION_TYPE"] = "filesystem"

# ---------------------------------------------------------------------
# DATABASE CONNECTION
# ---------------------------------------------------------------------
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "fitsphere_ai"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}


def get_db():
    return pymysql.connect(**DB_CONFIG)


# ---------------------------------------------------------------------
# AUTH HELPERS
# ---------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "admin_id" not in session:
            flash("Admin login required.", "warning")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def check_password(password, hashed):
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))


# =======================================================================
# PUBLIC ROUTES
# =======================================================================
@app.route("/")
def index():
    return render_template("index.html")


# =======================================================================
# AUTHENTICATION MODULE
# =======================================================================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()

        if not full_name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM users WHERE email=%s", (email,))
                if cur.fetchone():
                    flash("Email already registered. Please log in.", "danger")
                    return redirect(url_for("login"))

                hashed = hash_password(password)
                cur.execute(
                    "INSERT INTO users (full_name, email, password_hash, phone) VALUES (%s,%s,%s,%s)",
                    (full_name, email, hashed, phone)
                )
                user_id = cur.lastrowid
                cur.execute("INSERT INTO profiles (user_id) VALUES (%s)", (user_id,))
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM users WHERE email=%s", (email,))
                user = cur.fetchone()

            if user and check_password(password, user["password_hash"]):
                session["user_id"] = user["id"]
                session["user_name"] = user["full_name"]
                flash(f"Welcome back, {user['full_name']}!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid email or password.", "danger")
        finally:
            conn.close()

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        flash("If an account with that email exists, password reset instructions have been sent.", "info")
        return redirect(url_for("login"))
    return render_template("forgot_password.html")


# =======================================================================
# DASHBOARD
# =======================================================================
@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile = cur.fetchone() or {}

            cur.execute(
                "SELECT * FROM weight_tracking WHERE user_id=%s ORDER BY log_date DESC LIMIT 1",
                (session["user_id"],)
            )
            latest_weight = cur.fetchone()

            cur.execute(
                "SELECT * FROM water_intake WHERE user_id=%s AND log_date=%s",
                (session["user_id"], date.today())
            )
            water = cur.fetchone()

            cur.execute(
                "SELECT * FROM memberships WHERE user_id=%s ORDER BY end_date DESC LIMIT 1",
                (session["user_id"],)
            )
            membership = cur.fetchone()

            cur.execute(
                "SELECT COUNT(*) as cnt FROM attendance WHERE user_id=%s AND status='Present' "
                "AND attendance_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)",
                (session["user_id"],)
            )
            attendance_count = cur.fetchone()["cnt"]

            cur.execute(
                "SELECT * FROM achievements WHERE user_id=%s ORDER BY earned_date DESC LIMIT 4",
                (session["user_id"],)
            )
            badges = cur.fetchall()

        current_weight = float(latest_weight["weight_kg"]) if latest_weight else float(profile.get("weight_kg") or 0)
        bmi = calculate_bmi(current_weight, float(profile.get("height_cm") or 170)) if current_weight else 0
        bmi_cat, bmi_tip = bmi_category(bmi) if bmi else ("N/A", "")

        calorie_data = {}
        if current_weight and profile.get("height_cm") and profile.get("age"):
            calorie_data = calculate_calories(
                current_weight, float(profile["height_cm"]), profile["age"],
                profile.get("gender", "Male"), profile.get("activity_level", "Moderate")
            )

        return render_template(
            "dashboard.html",
            profile=profile,
            current_weight=current_weight,
            bmi=bmi,
            bmi_cat=bmi_cat,
            bmi_tip=bmi_tip,
            calorie_data=calorie_data,
            water=water,
            membership=membership,
            attendance_count=attendance_count,
            badges=badges,
        )
    finally:
        conn.close()


# =======================================================================
# PROFILE MODULE
# =======================================================================
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    conn = get_db()
    try:
        if request.method == "POST":
            age = request.form.get("age")
            gender = request.form.get("gender")
            height_cm = request.form.get("height_cm")
            weight_kg = request.form.get("weight_kg")
            fitness_goal = request.form.get("fitness_goal")
            diet_preference = request.form.get("diet_preference")
            activity_level = request.form.get("activity_level")

            with conn.cursor() as cur:
                cur.execute(
                    """UPDATE profiles SET age=%s, gender=%s, height_cm=%s, weight_kg=%s,
                       fitness_goal=%s, diet_preference=%s, activity_level=%s WHERE user_id=%s""",
                    (age, gender, height_cm, weight_kg, fitness_goal,
                     diet_preference, activity_level, session["user_id"])
                )
                cur.execute(
                    "SELECT * FROM weight_tracking WHERE user_id=%s AND log_date=%s",
                    (session["user_id"], date.today())
                )
                if not cur.fetchone() and weight_kg:
                    cur.execute(
                        "INSERT INTO weight_tracking (user_id, weight_kg, log_date) VALUES (%s,%s,%s)",
                        (session["user_id"], weight_kg, date.today())
                    )
            flash("Profile updated successfully!", "success")
            return redirect(url_for("profile"))

        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE id=%s", (session["user_id"],))
            user = cur.fetchone()
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile_data = cur.fetchone()

        return render_template("profile.html", user=user, profile=profile_data)
    finally:
        conn.close()


# =======================================================================
# BMI CALCULATOR
# =======================================================================
@app.route("/bmi", methods=["GET", "POST"])
@login_required
def bmi_calculator():
    result = None
    if request.method == "POST":
        weight = float(request.form.get("weight"))
        height = float(request.form.get("height"))
        bmi = calculate_bmi(weight, height)
        category, tip = bmi_category(bmi)
        result = {"bmi": bmi, "category": category, "tip": tip}
    return render_template("bmi.html", result=result)


# =======================================================================
# CALORIE CALCULATOR
# =======================================================================
@app.route("/calories", methods=["GET", "POST"])
@login_required
def calories_calculator():
    result = None
    if request.method == "POST":
        weight = float(request.form.get("weight"))
        height = float(request.form.get("height"))
        age = int(request.form.get("age"))
        gender = request.form.get("gender")
        activity = request.form.get("activity_level", "Moderate")
        result = calculate_calories(weight, height, age, gender, activity)
    return render_template("calories.html", result=result)


# =======================================================================
# WATER INTAKE TRACKER
# =======================================================================
@app.route("/water", methods=["GET", "POST"])
@login_required
def water_tracker():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action")
                cur.execute(
                    "SELECT * FROM water_intake WHERE user_id=%s AND log_date=%s",
                    (session["user_id"], date.today())
                )
                record = cur.fetchone()
                if not record:
                    cur.execute(
                        "INSERT INTO water_intake (user_id, log_date, glasses_consumed) VALUES (%s,%s,%s)",
                        (session["user_id"], date.today(), 1 if action == "add" else 0)
                    )
                else:
                    new_count = record["glasses_consumed"] + (1 if action == "add" else -1)
                    new_count = max(0, new_count)
                    cur.execute(
                        "UPDATE water_intake SET glasses_consumed=%s WHERE id=%s",
                        (new_count, record["id"])
                    )
                return redirect(url_for("water_tracker"))

            cur.execute(
                "SELECT * FROM water_intake WHERE user_id=%s AND log_date=%s",
                (session["user_id"], date.today())
            )
            today_record = cur.fetchone()
            cur.execute(
                "SELECT * FROM water_intake WHERE user_id=%s ORDER BY log_date DESC LIMIT 7",
                (session["user_id"],)
            )
            history = cur.fetchall()

        return render_template("water.html", today=today_record, history=history)
    finally:
        conn.close()


# =======================================================================
# WEIGHT TRACKING MODULE
# =======================================================================
@app.route("/weight", methods=["GET", "POST"])
@login_required
def weight_tracking():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                weight = request.form.get("weight")
                log_date = request.form.get("log_date") or date.today().isoformat()
                cur.execute(
                    """INSERT INTO weight_tracking (user_id, weight_kg, log_date) VALUES (%s,%s,%s)
                       ON DUPLICATE KEY UPDATE weight_kg=%s""",
                    (session["user_id"], weight, log_date, weight)
                )
                flash("Weight logged successfully!", "success")
                return redirect(url_for("weight_tracking"))

            cur.execute(
                "SELECT * FROM weight_tracking WHERE user_id=%s ORDER BY log_date ASC",
                (session["user_id"],)
            )
            history = cur.fetchall()

        return render_template("weight.html", history=history, today_str=date.today().isoformat())
    finally:
        conn.close()


@app.route("/api/weight-predict", methods=["POST"])
@login_required
def weight_predict():
    """ML-based weight prediction endpoint."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile = cur.fetchone()

        if not profile or not profile.get("weight_kg"):
            return jsonify({"error": "Please complete your profile first."}), 400

        from recommendation_engine import generate_workout_plan  # noqa
        sys.path.append(os.path.join(os.path.dirname(__file__), "ml_model"))
        import train_model

        prediction = train_model.predict_weight(
            age=profile["age"] or 25,
            height_cm=float(profile["height_cm"] or 170),
            base_weight=float(profile["weight_kg"]),
            goal_label=profile["fitness_goal"] or "Maintenance",
            activity_label=profile["activity_level"] or "Moderate",
            base_dir=os.path.join(os.path.dirname(__file__), "ml_model"),
        )

        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO weight_predictions
                   (user_id, current_weight, predicted_30day, predicted_90day, predicted_300day, goal)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (session["user_id"], profile["weight_kg"], prediction["predicted_30day"],
                 prediction["predicted_90day"], prediction["predicted_300day"], profile["fitness_goal"])
            )

        return jsonify(prediction)
    finally:
        conn.close()


# =======================================================================
# WEIGHT LOSS / TRANSFORMATION PROGRAMS (30/90/300 day)
# =======================================================================
@app.route("/programs/<program_type>")
@login_required
def programs(program_type):
    valid = {"30-day": "30-Day", "90-day": "90-Day", "300-day": "300-Day"}
    if program_type not in valid:
        flash("Invalid program.", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile = cur.fetchone() or {}

        plan = generate_workout_plan(
            profile.get("age") or 25, float(profile.get("weight_kg") or 70),
            profile.get("fitness_goal") or "Maintenance"
        )
        return render_template("programs.html", program=valid[program_type], plan=plan)
    finally:
        conn.close()


# =======================================================================
# AI WORKOUT RECOMMENDATION
# =======================================================================
@app.route("/ai-workout")
@login_required
def ai_workout():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile = cur.fetchone() or {}

        if not profile.get("weight_kg"):
            flash("Please complete your profile to get AI recommendations.", "warning")
            return redirect(url_for("profile"))

        plan = generate_workout_plan(profile["age"] or 25, float(profile["weight_kg"]), profile["fitness_goal"] or "Maintenance")
        return render_template("ai_workout.html", plan=plan)
    finally:
        conn.close()


# =======================================================================
# DIET PLAN MODULE (incl. AI Diet Recommendation)
# =======================================================================
@app.route("/diet", methods=["GET", "POST"])
@login_required
def diet_plan():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM profiles WHERE user_id=%s", (session["user_id"],))
            profile = cur.fetchone() or {}

        plan = None
        if request.method == "POST" or profile.get("weight_kg"):
            goal = request.form.get("goal") or profile.get("fitness_goal") or "Weight Loss"
            diet_pref = request.form.get("diet_preference") or profile.get("diet_preference") or "Vegetarian"
            weight = float(request.form.get("weight") or profile.get("weight_kg") or 70)
            age = int(request.form.get("age") or profile.get("age") or 25)
            height = float(profile.get("height_cm") or 170)
            gender = profile.get("gender") or "Male"

            plan = generate_diet_plan(age, weight, goal, diet_pref, height, gender)

            if request.method == "POST":
                with conn.cursor() as cur:
                    cur.execute(
                        """INSERT INTO diet_plans (user_id, plan_category, diet_type, breakfast, lunch,
                           dinner, snacks, total_calories, protein_grams) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (session["user_id"], goal, diet_pref, plan["breakfast"], plan["lunch"],
                         plan["dinner"], plan["snacks"], plan["total_calories"], plan["protein_grams"])
                    )

        return render_template("diet.html", plan=plan, profile=profile)
    finally:
        conn.close()


# =======================================================================
# MEMBERSHIP MANAGEMENT
# =======================================================================
PLAN_PRICES = {"Monthly": 1500, "Quarterly": 4000, "Half-Yearly": 7500, "Yearly": 13000}
PLAN_DAYS = {"Monthly": 30, "Quarterly": 90, "Half-Yearly": 180, "Yearly": 365}


@app.route("/membership", methods=["GET", "POST"])
@login_required
def membership():
    conn = get_db()
    try:
        if request.method == "POST":
            plan_type = request.form.get("plan_type")
            price = PLAN_PRICES.get(plan_type, 1500)
            days = PLAN_DAYS.get(plan_type, 30)
            start = date.today()
            end = start + timedelta(days=days)

            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO memberships (user_id, plan_type, price, start_date, end_date, payment_status)
                       VALUES (%s,%s,%s,%s,%s,'Paid')""",
                    (session["user_id"], plan_type, price, start, end)
                )
            flash(f"{plan_type} membership activated successfully!", "success")
            return redirect(url_for("membership"))

        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM memberships WHERE user_id=%s ORDER BY created_at DESC",
                (session["user_id"],)
            )
            history = cur.fetchall()

        return render_template("membership.html", history=history, prices=PLAN_PRICES)
    finally:
        conn.close()


# =======================================================================
# TRAINER MANAGEMENT
# =======================================================================
@app.route("/trainers")
@login_required
def trainers():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM trainers ORDER BY rating DESC")
            all_trainers = cur.fetchall()
        return render_template("trainers.html", trainers=all_trainers)
    finally:
        conn.close()


# =======================================================================
# ATTENDANCE MODULE
# =======================================================================
@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            if request.method == "POST":
                cur.execute(
                    """INSERT INTO attendance (user_id, attendance_date, check_in_time, status)
                       VALUES (%s,%s,%s,'Present')
                       ON DUPLICATE KEY UPDATE check_in_time=%s""",
                    (session["user_id"], date.today(), datetime.now().time(), datetime.now().time())
                )
                flash("Attendance marked for today!", "success")
                return redirect(url_for("attendance"))

            cur.execute(
                "SELECT * FROM attendance WHERE user_id=%s ORDER BY attendance_date DESC LIMIT 30",
                (session["user_id"],)
            )
            history = cur.fetchall()

            cur.execute(
                "SELECT * FROM attendance WHERE user_id=%s AND attendance_date=%s",
                (session["user_id"], date.today())
            )
            today_marked = cur.fetchone()

            cur.execute(
                "SELECT COUNT(*) as cnt FROM attendance WHERE user_id=%s AND status='Present' "
                "AND attendance_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)",
                (session["user_id"],)
            )
            monthly_count = cur.fetchone()["cnt"]

        return render_template("attendance.html", history=history, today_marked=today_marked, monthly_count=monthly_count)
    finally:
        conn.close()


# =======================================================================
# PROGRESS ANALYTICS
# =======================================================================
@app.route("/analytics")
@login_required
def analytics():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT log_date, weight_kg FROM weight_tracking WHERE user_id=%s ORDER BY log_date ASC",
                (session["user_id"],)
            )
            weight_data = cur.fetchall()

            cur.execute(
                "SELECT log_date, glasses_consumed FROM water_intake WHERE user_id=%s ORDER BY log_date ASC LIMIT 30",
                (session["user_id"],)
            )
            water_data = cur.fetchall()

            cur.execute(
                "SELECT attendance_date, status FROM attendance WHERE user_id=%s ORDER BY attendance_date ASC LIMIT 30",
                (session["user_id"],)
            )
            attendance_data = cur.fetchall()

            cur.execute(
                "SELECT session_date, total_calories_burned, overall_form_score FROM workout_sessions "
                "WHERE user_id=%s ORDER BY session_date ASC LIMIT 30",
                (session["user_id"],)
            )
            session_data = cur.fetchall()

        def serialize(rows, date_key):
            return [{**r, date_key: r[date_key].isoformat() if hasattr(r[date_key], "isoformat") else r[date_key]} for r in rows]

        return render_template(
            "analytics.html",
            weight_data=serialize(weight_data, "log_date"),
            water_data=serialize(water_data, "log_date"),
            attendance_data=serialize(attendance_data, "attendance_date"),
            session_data=serialize(session_data, "session_date"),
        )
    finally:
        conn.close()


# =======================================================================
# ACHIEVEMENT SYSTEM
# =======================================================================
@app.route("/achievements")
@login_required
def achievements():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) as cnt FROM attendance WHERE user_id=%s AND status='Present' "
                "AND attendance_date >= DATE_SUB(CURDATE(), INTERVAL 90 DAY)",
                (session["user_id"],)
            )
            streak = cur.fetchone()["cnt"]

            badge_type, badge_name = evaluate_badge(streak)
            if badge_type:
                cur.execute(
                    "SELECT id FROM achievements WHERE user_id=%s AND badge_type=%s",
                    (session["user_id"], badge_type)
                )
                if not cur.fetchone():
                    cur.execute(
                        """INSERT INTO achievements (user_id, badge_type, badge_name, description, streak_count)
                           VALUES (%s,%s,%s,%s,%s)""",
                        (session["user_id"], badge_type, badge_name,
                         f"Earned for {streak} days of consistent attendance", streak)
                    )

            cur.execute(
                "SELECT * FROM achievements WHERE user_id=%s ORDER BY earned_date DESC",
                (session["user_id"],)
            )
            all_badges = cur.fetchall()

        return render_template("achievements.html", badges=all_badges, streak=streak)
    finally:
        conn.close()


# =======================================================================
# AI CAMERA WORKOUT TRACKER (NEW FEATURE)
# Real-time exercise rep counting via webcam using client-side pose
# estimation (MediaPipe), with session results saved server-side and a
# full report generated for the user.
# =======================================================================
@app.route("/workout-tracker")
@login_required
def workout_tracker():
    """Camera-based AI exercise tracker page (push-ups, squats, etc.)"""
    return render_template("workout_tracker.html")


@app.route("/api/workout-session/save", methods=["POST"])
@login_required
def save_workout_session():
    """
    Saves a completed camera-tracked workout session.
    Expected JSON body:
    {
        "duration_seconds": 320,
        "exercises": [
            {"name": "Push-Up", "reps": 18, "good_form": 15, "bad_form": 3, "avg_duration": 2.1, "calories": 21.6},
            {"name": "Squat", "reps": 25, "good_form": 22, "bad_form": 3, "avg_duration": 1.8, "calories": 30.0}
        ]
    }
    """
    data = request.get_json(force=True)
    exercises = data.get("exercises", [])
    duration = int(data.get("duration_seconds", 0))
    total_calories = sum(float(e.get("calories", 0)) for e in exercises)

    total_reps = sum(int(e.get("reps", 0)) for e in exercises)
    total_good = sum(int(e.get("good_form", 0)) for e in exercises)
    form_score = round((total_good / total_reps) * 100) if total_reps else 0

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO workout_sessions
                   (user_id, duration_seconds, total_calories_burned, overall_form_score)
                   VALUES (%s,%s,%s,%s)""",
                (session["user_id"], duration, total_calories, form_score)
            )
            session_id = cur.lastrowid

            for ex in exercises:
                cur.execute(
                    """INSERT INTO workout_session_exercises
                       (session_id, exercise_name, rep_count, good_form_reps, bad_form_reps,
                        avg_rep_duration_seconds, calories_burned)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (session_id, ex.get("name"), ex.get("reps", 0), ex.get("good_form", 0),
                     ex.get("bad_form", 0), ex.get("avg_duration", 0), ex.get("calories", 0))
                )

        return jsonify({"success": True, "session_id": session_id, "form_score": form_score, "total_calories": round(total_calories, 1)})
    finally:
        conn.close()


@app.route("/workout-tracker/report/<int:session_id>")
@login_required
def workout_session_report(session_id):
    """Full report page for a completed camera-tracked workout session."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM workout_sessions WHERE id=%s AND user_id=%s",
                (session_id, session["user_id"])
            )
            workout_session = cur.fetchone()
            if not workout_session:
                flash("Session not found.", "danger")
                return redirect(url_for("workout_tracker"))

            cur.execute(
                "SELECT * FROM workout_session_exercises WHERE session_id=%s",
                (session_id,)
            )
            exercises = cur.fetchall()

        return render_template("workout_report.html", workout_session=workout_session, exercises=exercises)
    finally:
        conn.close()


@app.route("/workout-tracker/history")
@login_required
def workout_session_history():
    """List of all past camera-tracked sessions for the user."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM workout_sessions WHERE user_id=%s ORDER BY session_date DESC",
                (session["user_id"],)
            )
            sessions = cur.fetchall()
        return render_template("workout_history.html", sessions=sessions)
    finally:
        conn.close()


# =======================================================================
# ADMIN PANEL
# =======================================================================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM admin WHERE username=%s", (username,))
                admin = cur.fetchone()

            if admin and check_password(password, admin["password_hash"]):
                session["admin_id"] = admin["id"]
                session["admin_name"] = admin["full_name"]
                return redirect(url_for("admin_dashboard"))
            else:
                flash("Invalid admin credentials.", "danger")
        finally:
            conn.close()

    return render_template("admin/login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) as cnt FROM users")
            total_users = cur.fetchone()["cnt"]

            cur.execute(
                "SELECT COUNT(*) as cnt FROM memberships WHERE end_date >= CURDATE() AND payment_status='Paid'"
            )
            active_members = cur.fetchone()["cnt"]

            cur.execute("SELECT SUM(price) as total FROM memberships WHERE payment_status='Paid'")
            revenue = cur.fetchone()["total"] or 0

            cur.execute(
                "SELECT COUNT(*) as cnt FROM attendance WHERE attendance_date=CURDATE() AND status='Present'"
            )
            today_attendance = cur.fetchone()["cnt"]

        return render_template(
            "admin/dashboard.html",
            total_users=total_users,
            active_members=active_members,
            revenue=revenue,
            today_attendance=today_attendance,
        )
    finally:
        conn.close()


@app.route("/admin/users")
@admin_required
def admin_users():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT u.*, p.age, p.gender, p.weight_kg, p.fitness_goal
                   FROM users u LEFT JOIN profiles p ON u.id = p.user_id ORDER BY u.created_at DESC"""
            )
            users = cur.fetchall()
        return render_template("admin/users.html", users=users)
    finally:
        conn.close()


@app.route("/admin/trainers", methods=["GET", "POST"])
@admin_required
def admin_trainers():
    conn = get_db()
    try:
        if request.method == "POST":
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO trainers (full_name, specialization, experience_years, available_timings, phone, email, bio)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (request.form.get("full_name"), request.form.get("specialization"),
                     request.form.get("experience_years"), request.form.get("available_timings"),
                     request.form.get("phone"), request.form.get("email"), request.form.get("bio"))
                )
            flash("Trainer added successfully.", "success")
            return redirect(url_for("admin_trainers"))

        with conn.cursor() as cur:
            cur.execute("SELECT * FROM trainers ORDER BY created_at DESC")
            trainers_list = cur.fetchall()
        return render_template("admin/trainers.html", trainers=trainers_list)
    finally:
        conn.close()


@app.route("/admin/memberships")
@admin_required
def admin_memberships():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT m.*, u.full_name, u.email FROM memberships m
                   JOIN users u ON m.user_id = u.id ORDER BY m.created_at DESC"""
            )
            memberships_list = cur.fetchall()
        return render_template("admin/memberships.html", memberships=memberships_list)
    finally:
        conn.close()


@app.route("/admin/attendance")
@admin_required
def admin_attendance():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT a.*, u.full_name FROM attendance a
                   JOIN users u ON a.user_id = u.id ORDER BY a.attendance_date DESC LIMIT 100"""
            )
            attendance_list = cur.fetchall()
        return render_template("admin/attendance.html", attendance=attendance_list)
    finally:
        conn.close()


@app.route("/admin/diet-plans")
@admin_required
def admin_diet_plans():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT d.*, u.full_name FROM diet_plans d
                   JOIN users u ON d.user_id = u.id ORDER BY d.generated_at DESC LIMIT 100"""
            )
            diet_list = cur.fetchall()
        return render_template("admin/diet_plans.html", diet_plans=diet_list)
    finally:
        conn.close()


@app.route("/admin/workout-plans")
@admin_required
def admin_workout_plans():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """SELECT ws.*, u.full_name FROM workout_sessions ws
                   JOIN users u ON ws.user_id = u.id ORDER BY ws.session_date DESC LIMIT 100"""
            )
            sessions_list = cur.fetchall()
        return render_template("admin/workout_plans.html", sessions=sessions_list)
    finally:
        conn.close()


# =======================================================================
# ERROR HANDLERS
# =======================================================================
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "True") == "True"
    app.run(host="0.0.0.0", port=port, debug=debug)
