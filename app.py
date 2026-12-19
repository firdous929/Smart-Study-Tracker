# Modules
from cs50 import SQL
from datetime import datetime, timedelta
from flask import Flask, send_file, redirect, request, render_template, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import io
import time
from datetime import date

# Application
app = Flask(__name__)
app.secret_key = "mca_professional_project_secret" # Session manage karne ke liye zaroori hai

# Database
db = SQL("sqlite:///database.db")

# --- DATABASE SETUP (Auto Create Tables) ---
db.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        hash TEXT NOT NULL
    )
""")

# NAYA CODE: Purani table me 'xp' aur 'weekly_goal' column automatically add karne ke liye
try:
    db.execute("ALTER TABLE users ADD COLUMN xp INTEGER DEFAULT 0")
except:
    pass
try:
    db.execute("ALTER TABLE users ADD COLUMN weekly_goal INTEGER DEFAULT 10")
except:
    pass

try:
    db.execute("ALTER TABLE users ADD COLUMN avatar TEXT DEFAULT 'rocket'")
except:
    pass
try:
    db.execute("ALTER TABLE users ADD COLUMN bio TEXT DEFAULT 'Focused & consistent.'")
except:
    pass

db.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task TEXT NOT NULL,
        status TEXT DEFAULT 'uncomplete',
        timestamp TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
""")

try:
    db.execute("""
        CREATE TABLE IF NOT EXISTS study_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan_text TEXT NOT NULL,
            duration INTEGER DEFAULT 0,
            plan_date DATE NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
except:
    pass

# --- LOGIN REQUIRED DECORATOR ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)
    return decorated_function

# --- AUTHENTICATION ROUTES ---

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")

        if not username or not password or not confirmation:
            return render_template("apology.html", message="All fields are required")
        if password != confirmation:
            return render_template("apology.html", message="Passwords do not match")

        # Check if username already exists
        existing_user = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(existing_user) > 0:
            return render_template("apology.html", message="Username already taken")

        # Hash password and insert user
        hash_pass = generate_password_hash(password)
        db.execute("INSERT INTO users (username, hash) VALUES (?, ?)", username, hash_pass)
        
        return redirect("/login")
    else:
        return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    # Clear any user_id
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username or not password:
            return render_template("apology.html", message="Must provide username and password")

        # Query database for username
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)

        # Ensure username exists and password is correct
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return render_template("apology.html", message="Invalid username and/or password")

        # Remember which user has logged in
        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]

        return redirect("/dashboard")
    else:
        return render_template("login.html")

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    # Agar user pehle se login hai, to log out karein
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        new_password = request.form.get("new_password")
        confirmation = request.form.get("confirmation")

        if not username or not new_password or not confirmation:
            return render_template("apology.html", message="All fields are required")
        
        if new_password != confirmation:
            return render_template("apology.html", message="Passwords do not match")

        # Database me check karein
        rows = db.execute("SELECT * FROM users WHERE username = ?", username)
        if len(rows) != 1:
            return render_template("apology.html", message="Username not found")

        # Naya password hash karein aur update karein
        try:
            hash_pass = generate_password_hash(new_password)
            db.execute("UPDATE users SET hash = ? WHERE username = ?", hash_pass, username)
        except Exception as e:
            # Agar DB update me koi issue ho
            print(f"Error updating password: {e}")
            return render_template("apology.html", message="Internal Database Error")
            
        return redirect("/login")
    else:
        return render_template("forgot_password.html")
    
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# --- EXISTING ROUTES (Protected with @login_required) ---

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    
    # User ka XP, Level aur Weekly Goal nikalna
    user_data = db.execute("SELECT xp, weekly_goal FROM users WHERE id = ?", user_id)
    xp = user_data[0]["xp"] if user_data else 0
    weekly_goal = user_data[0]["weekly_goal"] if user_data else 10
    level = (xp // 100) + 1
    xp_progress = xp % 100
    
    # 1. Total Pending aur Completed Tasks nikalna
    pending_tasks_query = db.execute("SELECT COUNT(*) as count FROM tasks WHERE status = 'uncomplete' AND user_id = ?", user_id)
    completed_tasks_query = db.execute("SELECT COUNT(*) as count FROM tasks WHERE status = 'completed' AND user_id = ?", user_id)
    pending_tasks = pending_tasks_query[0]['count'] if pending_tasks_query else 0
    completed_tasks = completed_tasks_query[0]['count'] if completed_tasks_query else 0
    total_tasks = pending_tasks + completed_tasks
    
    # 2. WEEKLY GOAL CALCULATION (Is hafte kitne tasks huye)
    today = datetime.now()
    start_of_week = today - timedelta(days=today.weekday()) # Current week ka Monday
    start_of_week_str = start_of_week.strftime("%Y-%m-%d 00:00:00")
    
    weekly_completed_query = db.execute("SELECT COUNT(*) as count FROM tasks WHERE status = 'completed' AND user_id = ? AND timestamp >= ?", user_id, start_of_week_str)
    weekly_completed = weekly_completed_query[0]['count'] if weekly_completed_query else 0
    
    # Weekly progress percentage (Max 100% tak)
    weekly_progress = int((weekly_completed / weekly_goal) * 100) if weekly_goal > 0 else 0
    if weekly_progress > 100:
        weekly_progress = 100
# 3. MINI LEADERBOARD DATA FOR DASHBOARD
    all_users = db.execute("""
        SELECT u.id, u.username,
               COALESCE(u.xp, 0) AS xp,
               COALESCE(u.avatar, 'rocket') AS avatar,
               (SELECT COUNT(*) FROM tasks t WHERE t.user_id = u.id AND t.status = 'completed') AS completed_tasks
        FROM users u
        ORDER BY xp DESC, completed_tasks DESC, u.username ASC
    """)

    user_rank = 1
    xp_to_next_rank = 0
    for idx, u in enumerate(all_users, start=1):
        if u["id"] == user_id:
            user_rank = idx
            if idx > 1:
                xp_to_next_rank = max(0, (all_users[idx - 2]["xp"] or 0) - (u["xp"] or 0))
            break

    max_xp = max((u["xp"] or 0 for u in all_users), default=1) or 1
    top_by_xp = []
    for idx, u in enumerate(all_users[:4], start=1):
        u_xp = u["xp"] or 0
        top_by_xp.append({
            "rank": idx,
            "username": u["username"],
            "xp": u_xp,
            "level": (u_xp // 100) + 1,
            "avatar": u["avatar"] or "rocket",
            "bar_pct": int((u_xp / max_xp) * 100),
            "is_you": (u["id"] == user_id)
        })

    users_by_tasks = sorted(all_users, key=lambda x: (x["completed_tasks"], x["xp"]), reverse=True)
    max_tasks = max((u["completed_tasks"] or 0 for u in users_by_tasks), default=1) or 1
    top_by_tasks = []
    for idx, u in enumerate(users_by_tasks[:4], start=1):
        u_tasks = u["completed_tasks"] or 0
        top_by_tasks.append({
            "rank": idx,
            "username": u["username"],
            "completed_tasks": u_tasks,
            "level": ((u["xp"] or 0) // 100) + 1,
            "avatar": u["avatar"] or "rocket",
            "bar_pct": int((u_tasks / max_tasks) * 100),
            "is_you": (u["id"] == user_id)
        })
        # 4. TODAY'S FOCUS (LIVE PLANNER WIDGET)
    today_str = date.today().isoformat()  # YYYY-MM-DD
    today_display = date.today().strftime("%a, %b %d")

    todays_plans = db.execute("""
        SELECT * FROM study_plans
        WHERE user_id = ? AND plan_date = ?
        ORDER BY CASE WHEN status = 'completed' THEN 1 ELSE 0 END, id ASC
    """, user_id, today_str)

    today_total = len(todays_plans)
    today_completed = sum(1 for p in todays_plans if p.get("status") == "completed")
    today_minutes = sum(int(p.get("duration") or 0) for p in todays_plans)
    today_progress = int((today_completed / today_total) * 100) if today_total > 0 else 0

    # 5. DAILY STREAK & 7-DAY ACTIVITY STRIP
    completed_dates_rows = db.execute("""
        SELECT DISTINCT plan_date FROM study_plans
        WHERE user_id = ? AND status = 'completed' AND plan_date IS NOT NULL
    """, user_id)
    active_dates = {row["plan_date"] for row in completed_dates_rows}

    today_dt = date.today()

    # 6. WEEKLY STUDY ACTIVITY (MON TO SUN BAR CHART)
    monday_dt = today_dt - timedelta(days=today_dt.weekday())
    sunday_dt = monday_dt + timedelta(days=6)

    weekly_plans_rows = db.execute("""
        SELECT plan_date, COALESCE(SUM(duration), 0) AS total_mins
        FROM study_plans
        WHERE user_id = ? AND status = 'completed' AND plan_date >= ? AND plan_date <= ?
        GROUP BY plan_date
    """, user_id, monday_dt.isoformat(), sunday_dt.isoformat())

    mins_by_date = {row["plan_date"]: int(row["total_mins"] or 0) for row in weekly_plans_rows}

    weekly_study_days = []
    for i in range(7):
        d = monday_dt + timedelta(days=i)
        d_iso = d.isoformat()
        mins = mins_by_date.get(d_iso, 0)
        weekly_study_days.append({
            "day": d.strftime("%a"),
            "date_label": d.strftime("%d %b"),
            "mins": mins,
            "is_today": (d == today_dt),
            "is_missed": (d < today_dt and mins == 0),
            "is_future": (d > today_dt)
        })

    weekly_study_total_mins = sum(item["mins"] for item in weekly_study_days)
    weekly_studied_days_count = sum(1 for item in weekly_study_days if item["mins"] > 0)

    if weekly_study_total_mins >= 60:
        hrs = weekly_study_total_mins // 60
        rem = weekly_study_total_mins % 60
        weekly_study_formatted = f"{hrs}h {rem}m" if rem > 0 else f"{hrs}h"
    else:
        weekly_study_formatted = f"{weekly_study_total_mins}m"

    # Streak calculate karna (aaj active ho, ya kal active tha toh streak zinda rahega)
    streak = 0
    check_day = today_dt if today_dt.isoformat() in active_dates else (today_dt - timedelta(days=1))
    while check_day.isoformat() in active_dates:
        streak += 1
        check_day -= timedelta(days=1)

    # Pichle 7 din ki activity list banana
    week_activity = []
    for i in range(6, -1, -1):
        d = today_dt - timedelta(days=i)
        d_str = d.isoformat()
        week_activity.append({
            "day": d.strftime("%a"),      # e.g. Mon, Tue
            "date_num": d.strftime("%d"), # e.g. 26
            "active": d_str in active_dates,
            "is_today": (i == 0)
        })

    return render_template("dashboard.html",
                           user=session.get("username"),
                           total_tasks=total_tasks,
                           pending_tasks=pending_tasks,
                           completed_tasks=completed_tasks,
                           xp=xp, level=level, xp_progress=xp_progress,
                           weekly_goal=weekly_goal, weekly_completed=weekly_completed, weekly_progress=weekly_progress,
                           top_by_xp=top_by_xp,
                           top_by_tasks=top_by_tasks,
                           user_rank=user_rank,
                           total_users=len(all_users),
                           xp_to_next_rank=xp_to_next_rank,
                           todays_plans=todays_plans,
                           today_display=today_display,
                           today_total=today_total,
                           today_completed=today_completed,
                           today_minutes=today_minutes,
                           today_progress=today_progress,
                           streak=streak,
                           week_activity=week_activity,
                           weekly_study_days=weekly_study_days,
                           weekly_study_formatted=weekly_study_formatted,
                           weekly_studied_days_count=weekly_studied_days_count)
                            

logText = []
logText.append(f"{datetime.now().replace(microsecond=0)}: log initiated")
@app.route("/logs", methods=["GET", "POST"])
@login_required
def logs():
    if request.method == "POST":
        if request.form.get("submit"):
            logValue = request.form.get("log")
            logText.append(f"{datetime.now().replace(microsecond=0)}: {logValue}")

        elif request.form.get("clear"):
            logText.clear()
            logText.append(f"{datetime.now().replace(microsecond=0)}: log initiated")

        elif request.form.get("export"):
            time_str = datetime.now().replace(microsecond=0).strftime("%Y-%m-%d_%H-%M-%S")
            filename = f"{time_str}-log-export.txt"

            data = io.BytesIO()
            content = "\n".join(logText)
            data.write(content.encode("utf-8"))
            data.seek(0)

            return send_file(data, mimetype='text/plain', as_attachment=True, download_name=filename)

        return render_template("logs.html", logText=logText)
    else:
        return render_template("logs.html", logText=logText)


@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    user_id = session["user_id"]  # Sirf logged-in user ki ID
    
    if request.method == "POST":
        task = request.form.get("task")
        if not task:
            return render_template("apology.html", message="Insert the task")

        # user_id ke sath naya task database me save karna
        db.execute("INSERT INTO tasks (user_id, task, status, timestamp) VALUES (?, ?, ?, ?)",
                    user_id, task, "uncomplete", datetime.now().replace(microsecond=0))

        return redirect("/tasks")
    else:
        # Sirf is specific user ke tasks database se nikalna
        tasks = db.execute("SELECT * FROM tasks WHERE status = ? AND user_id = ?", "uncomplete", user_id)
        completed = db.execute("SELECT * FROM tasks WHERE status = ? AND user_id = ?", "completed", user_id)
        return render_template("tasks.html", tableData=tasks, tableCompleted=completed)

@app.route("/tasks/check", methods=["POST"])
@login_required
def tasks_check():
    id = request.form.get("id")
    if not id or not id.isnumeric():
        return render_template("apology.html", message="Unable to Complete")

    # Check karna ki task pehle se completed toh nahi hai (taaki log baar-baar XP hack na karein)
    task_status = db.execute("SELECT status FROM tasks WHERE id = ?", id)
    if task_status and task_status[0]["status"] != "completed":
        
        # 1. Task ko completed mark karna
        db.execute("UPDATE tasks SET status = ? WHERE id = ?", "completed", id)
        
        # 2. GAMIFICATION: User ko +10 XP dena
        db.execute("UPDATE users SET xp = xp + 10 WHERE id = ?", session["user_id"])
        
    return redirect("/tasks")


@app.route("/tasks/delete", methods=["POST"])
@login_required
def tasks_delete():
    id = request.form.get("id")
    if not id or not id.isnumeric():
        return render_template("apology.html", message="Unable to delete")

    db.execute("DELETE FROM tasks WHERE id = ?", id)
    return redirect("/tasks")


@app.route("/timer", methods=["POST", "GET"])
@login_required
def timer():
    if request.method == "POST":
        hour = request.form.get("hour")
        minute = request.form.get("minute")
        second = request.form.get("second")

        if not hour or not minute or not second:
            return render_template("apology.html", message="Input valid time")

        try:
            hour, minute, second = int(hour), int(minute), int(second)
        except ValueError:
            return render_template("apology.html", message="Invalid time format")

        if hour < 0 or not (0 <= minute <= 59) or not (0 <= second <= 59):
            return render_template("apology.html", message="Input valid time range")

        hour = f"{hour:02d}"
        minute = f"{minute:02d}"
        second = f"{second:02d}"

        return render_template("timer.html", hour=hour, minute=minute, second=second)
    else:
        return render_template("timer.html", hour="00", minute="00", second="00")
    
    
@app.route("/planner", methods=["GET", "POST"])
@login_required
def planner():
    user_id = session["user_id"]

    # --- Week Navigation Logic ---
    offset_str = request.args.get("offset", "0")
    try:
        week_offset = int(offset_str)
    except:
        week_offset = 0

    if request.method == "POST":
        action = request.form.get("action")
        
        # 1. Naya Plan Add Karna
        if action == "add":
            plan_text = request.form.get("plan_text")
            duration = request.form.get("duration")
            plan_date = request.form.get("plan_date") # Format: YYYY-MM-DD
            
            if plan_text and duration and plan_date:
                db.execute("INSERT INTO study_plans (user_id, plan_text, duration, plan_date) VALUES (?, ?, ?, ?)",
                           user_id, plan_text, int(duration), plan_date)
                           
        # 2. Plan ko Delete Karna
        elif action == "delete":
            plan_id = request.form.get("plan_id")
            if plan_id:
                db.execute("DELETE FROM study_plans WHERE id = ? AND user_id = ?", plan_id, user_id)
                
        # 3. Plan ko Complete (Tick) Karna
        elif action == "complete":
            plan_id = request.form.get("plan_id")
            if plan_id:
                # Check status
                plan_data = db.execute("SELECT status FROM study_plans WHERE id = ?", plan_id)
                if plan_data and plan_data[0].get("status", "pending") != "completed":
                    try:
                        # Pehle check karo ki status column hai ya nahi
                        db.execute("ALTER TABLE study_plans ADD COLUMN status TEXT DEFAULT 'pending'")
                    except:
                        pass
                    
                    db.execute("UPDATE study_plans SET status = 'completed' WHERE id = ?", plan_id)
                    # Complete karne par +10 XP bhi dedo
                    db.execute("UPDATE users SET xp = xp + 10 WHERE id = ?", user_id)

        return redirect(f"/planner?offset={week_offset}")

    # --- Current / Offset Week Calculation (Monday to Sunday) ---
    today = datetime.now()
    # Find current Monday, then add offset (offset * 7 days)
    monday = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
    
    week_days = []
    total_planned_mins = 0
    
    # Try adding status column just in case it's the first time loading
    try:
        db.execute("ALTER TABLE study_plans ADD COLUMN status TEXT DEFAULT 'pending'")
    except:
        pass
    
    for i in range(7):
        current_date = monday + timedelta(days=i)
        date_str_db = current_date.strftime("%Y-%m-%d")
        
        # Is din ke plans nikalna
        plans = db.execute("SELECT * FROM study_plans WHERE user_id = ? AND plan_date = ?", user_id, date_str_db)
        
        day_mins = sum(p['duration'] for p in plans) if plans else 0
        total_planned_mins += day_mins
        
        week_days.append({
            "day_name": current_date.strftime("%a"),
            "date_display": current_date.strftime("%b %d"),
            "date_db": date_str_db,
            "plans": plans
        })
        
    week_range = f"{monday.strftime('%b %d')} - {(monday + timedelta(days=6)).strftime('%b %d, %Y')}"
    
    return render_template("planner.html", 
                           week_days=week_days, 
                           week_range=week_range, 
                           total_planned_mins=total_planned_mins,
                           week_offset=week_offset)

@app.route("/update_goal", methods=["POST"])
@login_required
def update_goal():
    new_goal = request.form.get("new_goal")
    if new_goal and new_goal.isnumeric() and int(new_goal) > 0:
        db.execute("UPDATE users SET weekly_goal = ? WHERE id = ?", int(new_goal), session["user_id"])
    return redirect("/dashboard")

@app.context_processor
def inject_user_avatar():
    avatar_icons = {
        "rocket": "fa-rocket",
        "brain":  "fa-brain",
        "code":   "fa-code",
        "fire":   "fa-fire",
        "star":   "fa-star",
        "hat":    "fa-graduation-cap"
    }
    avatar_key = "rocket"
    if session.get("user_id"):
        row = db.execute("SELECT avatar FROM users WHERE id = ?", session["user_id"])
        if row and row[0].get("avatar") in avatar_icons:
            avatar_key = row[0]["avatar"]

    return {
        "sidebar_avatar_key": avatar_key,
        "sidebar_avatar_icon": avatar_icons[avatar_key]
    }


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]
    success_msg = None
    error_msg = None

    if request.method == "POST":
        form_type = request.form.get("form_type")

        # 1. Profile Info & Avatar Update
        if form_type == "update_profile":
            new_username = request.form.get("username", "").strip()
            new_bio = request.form.get("bio", "").strip()
            new_avatar = request.form.get("avatar", "rocket")
            new_goal = request.form.get("weekly_goal", "10")

            if not new_username:
                error_msg = "Username cannot be empty."
            else:
                # Check if username is taken by someone else
                existing = db.execute("SELECT id FROM users WHERE username = ? AND id != ?", new_username, user_id)
                if existing:
                    error_msg = "That username is already taken."
                else:
                    goal_val = int(new_goal) if new_goal.isnumeric() and int(new_goal) > 0 else 10
                    db.execute(
                        "UPDATE users SET username = ?, bio = ?, avatar = ?, weekly_goal = ? WHERE id = ?",
                        new_username, new_bio, new_avatar, goal_val, user_id
                    )
                    session["username"] = new_username
                    success_msg = "Profile updated successfully!"

        # 2. Password Update
        elif form_type == "change_password":
            current_pw = request.form.get("current_password")
            new_pw = request.form.get("new_password")
            confirm_pw = request.form.get("confirm_password")

            user_row = db.execute("SELECT hash FROM users WHERE id = ?", user_id)
            if not current_pw or not new_pw or not confirm_pw:
                error_msg = "All password fields are required."
            elif not check_password_hash(user_row[0]["hash"], current_pw):
                error_msg = "Current password is incorrect."
            elif new_pw != confirm_pw:
                error_msg = "New passwords do not match."
            else:
                db.execute("UPDATE users SET hash = ? WHERE id = ?", generate_password_hash(new_pw), user_id)
                success_msg = "Password changed successfully!"

    # User ka latest data aur stats fetch karna
    user_data = db.execute("SELECT username, xp, weekly_goal, avatar, bio FROM users WHERE id = ?", user_id)[0]
    xp = user_data.get("xp") or 0
    level = (xp // 100) + 1
    xp_progress = xp % 100

    completed_tasks = db.execute("SELECT COUNT(*) as count FROM tasks WHERE status = 'completed' AND user_id = ?", user_id)[0]["count"]
    total_plans = db.execute("SELECT COUNT(*) as count FROM study_plans WHERE user_id = ?", user_id)[0]["count"]

    return render_template(
        "profile.html",
        user_data=user_data,
        xp=xp,
        level=level,
        xp_progress=xp_progress,
        completed_tasks=completed_tasks,
        total_plans=total_plans,
        success_msg=success_msg,
        error_msg=error_msg
    )

@app.route("/leaderboard")
@login_required
def leaderboard():
    user_id = session["user_id"]

    # Saare users ko XP aur completed tasks ke hisab se sort karna
    users_list = db.execute("""
        SELECT u.id, u.username,
               COALESCE(u.xp, 0) AS xp,
               COALESCE(u.avatar, 'rocket') AS avatar,
               COALESCE(u.bio, 'Focused & consistent.') AS bio,
               (SELECT COUNT(*) FROM tasks t WHERE t.user_id = u.id AND t.status = 'completed') AS completed_tasks
        FROM users u
        ORDER BY xp DESC, completed_tasks DESC, u.username ASC
    """)

    leaders = []
    current_user_rank = None
    current_user_xp = 0

    for idx, u in enumerate(users_list, start=1):
        xp = u["xp"] or 0
        level = (xp // 100) + 1
        entry = {
            "rank": idx,
            "id": u["id"],
            "username": u["username"],
            "xp": xp,
            "level": level,
            "avatar": u["avatar"] or "rocket",
            "bio": u["bio"] or "Focused & consistent.",
            "completed_tasks": u["completed_tasks"] or 0,
            "is_current_user": (u["id"] == user_id)
        }
        leaders.append(entry)

        if u["id"] == user_id:
            current_user_rank = idx
            current_user_xp = xp

    top_three = leaders[:3]

    return render_template(
        "leaderboard.html",
        leaders=leaders,
        top_three=top_three,
        current_user_rank=current_user_rank,
        current_user_xp=current_user_xp,
        total_users=len(leaders)
    )

@app.route("/dashboard/complete_plan/<int:plan_id>", methods=["POST"])
@login_required
def dashboard_complete_plan(plan_id):
    user_id = session["user_id"]
    plan = db.execute("SELECT status FROM study_plans WHERE id = ? AND user_id = ?", plan_id, user_id)
    if plan and plan[0].get("status") != "completed":
        db.execute("UPDATE study_plans SET status = 'completed' WHERE id = ? AND user_id = ?", plan_id, user_id)
        db.execute("UPDATE users SET xp = COALESCE(xp, 0) + 15 WHERE id = ?", user_id)
    return redirect("/dashboard")

@app.route("/history")
@login_required
def history():
    user_id = session["user_id"]

    # 1. Completed Tasks fetch karna
    completed_tasks = db.execute("""
        SELECT id, task, timestamp
        FROM tasks
        WHERE user_id = ? AND status = 'completed'
        ORDER BY timestamp DESC, id DESC
    """, user_id)

    # 2. Completed Study Plans fetch karna
    completed_plans = db.execute("""
        SELECT id, plan_text, duration, plan_date
        FROM study_plans
        WHERE user_id = ? AND status = 'completed'
        ORDER BY plan_date DESC, id DESC
    """, user_id)

    activities = []

    for t in completed_tasks:
        raw_ts = str(t["timestamp"] or "")
        date_part = raw_ts[:10] if len(raw_ts) >= 10 else date.today().isoformat()
        time_part = raw_ts[11:16] if len(raw_ts) >= 16 else ""
        activities.append({
            "id": t["id"],
            "type": "task",
            "title": t["task"],
            "date_iso": date_part,
            "meta": f"Task • {time_part}" if time_part else "Completed Task",
            "xp": 10,
            "sort_key": raw_ts if raw_ts else f"{date_part} 00:00:00"
        })

    for p in completed_plans:
        p_date = str(p["plan_date"] or date.today().isoformat())
        mins = int(p["duration"] or 0)
        activities.append({
            "id": p["id"],
            "type": "plan",
            "title": p["plan_text"],
            "date_iso": p_date,
            "meta": f"Study Block • {mins} min",
            "xp": 15,
            "sort_key": f"{p_date} 23:59:59"
        })

    # Sabko newest first sort karna
    activities.sort(key=lambda x: x["sort_key"], reverse=True)

    # Date-wise group banana (Today / Yesterday / Formatted Date)
    today_iso = date.today().isoformat()
    yesterday_iso = (date.today() - timedelta(days=1)).isoformat()

    grouped = {}
    for item in activities:
        d_iso = item["date_iso"]
        if d_iso == today_iso:
            label = "Today"
        elif d_iso == yesterday_iso:
            label = "Yesterday"
        else:
            try:
                label = datetime.strptime(d_iso, "%Y-%m-%d").strftime("%b %d, %Y")
            except ValueError:
                label = d_iso

        if d_iso not in grouped:
            grouped[d_iso] = {"label": label, "items": []}
        grouped[d_iso]["items"].append(item)

    timeline_groups = [grouped[k] for k in sorted(grouped.keys(), reverse=True)]
    total_study_mins = sum(int(p["duration"] or 0) for p in completed_plans)

    return render_template(
        "history.html",
        timeline_groups=timeline_groups,
        total_items=len(activities),
        tasks_count=len(completed_tasks),
        plans_count=len(completed_plans),
        total_study_mins=total_study_mins
    )

@app.route("/history/delete", methods=["POST"])
@login_required
def history_delete():
    user_id = session["user_id"]
    item_type = request.form.get("item_type")
    item_id = request.form.get("item_id")

    if item_id and item_id.isnumeric():
        if item_type == "task":
            db.execute("DELETE FROM tasks WHERE id = ? AND user_id = ? AND status = 'completed'", int(item_id), user_id)
        elif item_type == "plan":
            db.execute("DELETE FROM study_plans WHERE id = ? AND user_id = ? AND status = 'completed'", int(item_id), user_id)

    return redirect("/history")


@app.route("/history/clear", methods=["POST"])
@login_required
def history_clear():
    user_id = session["user_id"]
    db.execute("DELETE FROM tasks WHERE user_id = ? AND status = 'completed'", user_id)
    db.execute("DELETE FROM study_plans WHERE user_id = ? AND status = 'completed'", user_id)
    return redirect("/history")