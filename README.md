# Smart Study Tracker and Time-Blocking Planner (StudyTracker)

> A Gamified Full-Stack Academic Productivity & Analytics Web Application

**StudyTracker** is a full-stack, gamified study management and productivity web application built with **Python (Flask)** and **SQLite3**. It helps students plan daily time-boxed study blocks, manage academic tasks, execute distraction-free Pomodoro focus sessions, visualize Monday–Sunday study consistency, and stay motivated through XP, Scholar levels, daily streaks, and peer leaderboards.

---

## ✨ Key Features

- **Authentication & Custom Avatars (`/register`, `/login`, `/logout`, `/forgot_password`, `/profile`)**
  - Session-based authentication with Werkzeug password hashing and visibility toggles.
  - 6 selectable gradient avatars (`rocket`, `brain`, `code`, `fire`, `star`, `hat`) synced across the sidebar, dashboard, and leaderboard.
- **Unified Command Dashboard (`/dashboard`)**
  - Dynamic time-of-day live greeting, daily study streak counter with 7-day activity dots, and **Level / Scholar** XP progress bar (`xp_progress / 100 XP`).
  - 4-Card Stats Row (Total, Completed, Pending Tasks, and inline-editable **Weekly Goal** tracker).
  - **Weekly Study Analytics (Chart.js Bar Chart):** Displays Mon–Sun completed study minutes with active/missed day indicators.
  - **Top Scholars Widget:** Interactive peer ranking switcher (`By XP` vs. `By Tasks`).
  - **Today's Focus Widget:** Live view of today's scheduled study blocks with one-click completion (`+15 XP`) and timer launch buttons.
- **Smart Study Planner (`/planner`):** Date-wise weekly scheduler for creating and managing time-boxed study blocks by subject and duration.
- **Academic Task Manager (`/tasks`):** Full CRUD task manager synced directly with dashboard metrics and weekly goals.
- **Focus Timer (`/timer`):** Distraction-free circular countdown Pomodoro timer supporting Deep Focus, Short Break, Long Break, and custom durations.
- **Terminal-Style Study Logs (`/logs`):** Monospace (`JetBrains Mono`) logbook for recording timestamped session reflections with `.txt` export support.
- **Peer Leaderboard (`/leaderboard`):** Global ranking board sorted by accumulated XP and completed tasks.
- **Activity History (`/history`):** Searchable, filterable, date-grouped timeline of completed tasks and study blocks.

---

## 🛠️ Tech Stack

- **Backend:** Python 3, Flask, Jinja2, Werkzeug Security
- **Database:** SQLite3 (`users`, `tasks`, `study_plans`, `logs`)
- **Frontend:** HTML5, CSS3 (Dark Aurora Glassmorphism UI), Bootstrap 5.3.8, Vanilla JavaScript (ES6)
- **Libraries & Assets:** Chart.js, FontAwesome 6.4, Google Fonts (`Inter` & `JetBrains Mono`)

---

## 📸 Dashboard Preview

<img width="1358" height="768" alt="{4850A01F-C25B-4FED-8147-B77E39EB46CE}" src="https://github.com/user-attachments/assets/7da2dcc8-00de-4e4f-adb0-139c7d8e1f3e" />


## 📁 Project Structure

```text
StudyTracker/
├── static/
│   ├── images/
│   └── style.css          # Centralized Dark Aurora Glassmorphism stylesheet
├── templates/
│   ├── layout.html        # Base template with glassmorphic sidebar & navbar
│   ├── index.html         # Aurora SaaS landing page
│   ├── login.html         # Split-screen login page
│   ├── register.html      # Split-screen registration page
│   ├── forgot_password.html
│   ├── dashboard.html     # Gamified command center & analytics
│   ├── planner.html       # Date-wise study block scheduler
│   ├── tasks.html         # Academic task manager (CRUD)
│   ├── timer.html         # Circular Pomodoro focus timer
│   ├── logs.html          # Terminal-style study logbook
│   ├── leaderboard.html   # Peer ranking board
│   ├── history.html       # Searchable activity history timeline
│   └── profile.html       # Profile settings & avatar selector
├── app.py                 # Main Flask application & routes
├── database.db            # SQLite3 database (auto-initialized)
├── requirements.txt       # Python dependencies
└── README.md

---

## 🚀 Running Locally

1. **Clone the repository**
   ```bash
   git clone [https://github.com/firdous929/Smart-Study-Tracker.git](https://github.com/firdous929/Smart-Study-Tracker.git)
   cd Smart-Study-Tracker
