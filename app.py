from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
import random

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = Path(__file__).with_name("exampilot.db")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS exams(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL, exam_date TEXT NOT NULL, exam_time TEXT NOT NULL,
            room TEXT DEFAULT '', difficulty INTEGER DEFAULT 3,
            topics TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER, subject TEXT NOT NULL, topic TEXT NOT NULL,
            task_date TEXT NOT NULL, start_time TEXT NOT NULL, duration INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(exam_id) REFERENCES exams(id) ON DELETE SET NULL)""")

def all_exams():
    with db() as con:
        return con.execute("SELECT * FROM exams ORDER BY exam_date, exam_time").fetchall()

def all_tasks():
    with db() as con:
        return con.execute("""SELECT tasks.*, exams.exam_date FROM tasks
            LEFT JOIN exams ON exams.id=tasks.exam_id
            ORDER BY task_date, start_time""").fetchall()

def conflict_list(exams):
    conflicts = []
    for i, a in enumerate(exams):
        for b in exams[i+1:]:
            if a["exam_date"] == b["exam_date"]:
                conflicts.append(f'{a["subject"]} and {b["subject"]} are scheduled on {a["exam_date"]}. Check whether their times overlap.')
    return conflicts

def generate_plan(hours_per_day=3):
    """A small local planning agent: observe exams -> prioritize -> schedule -> save actions."""
    exams = all_exams()
    if not exams:
        return {"message": "Add at least one exam before generating a study plan.", "created": 0}
    today = date.today()
    slots = ["09:00", "11:00", "14:00", "16:00", "18:00", "20:00"]
    # Clear only pending generated tasks, preserving completed work.
    with db() as con:
        con.execute("DELETE FROM tasks WHERE status='Pending'")
        created = 0
        for exam in exams:
            exam_day = date.fromisoformat(exam["exam_date"])
            days_left = (exam_day - today).days
            if days_left <= 0:
                continue
            topics = [x.strip() for x in exam["topics"].split(",") if x.strip()]
            if not topics:
                topics = ["Revise important concepts", "Solve practice questions", "Quick revision"]
            # Harder and nearer exams receive more frequent preparation sessions.
            urgency = max(1, 8 - min(days_left, 7))
            sessions = min(max(1, urgency + exam["difficulty"] - 2), len(topics) * 2)
            selected = []
            for n in range(sessions):
                selected.append(topics[n % len(topics)])
            for n, topic in enumerate(selected):
                offset = max(0, days_left - 1 - (n % min(days_left, 4)))
                study_day = today + timedelta(days=offset)
                if study_day >= exam_day:
                    study_day = exam_day - timedelta(days=1)
                slot = slots[(created + n) % min(len(slots), max(1, hours_per_day * 2))]
                con.execute("""INSERT INTO tasks(exam_id,subject,topic,task_date,start_time,duration,status)
                    VALUES(?,?,?,?,?,?, 'Pending')""",
                    (exam["id"], exam["subject"], topic, study_day.isoformat(), slot, 60))
                created += 1
    return {"message": f"Your study plan is ready. The planning agent created {created} study sessions.", "created": created}

@app.route("/")
def index():
    exams = all_exams()
    tasks = all_tasks()
    today = date.today()
    upcoming = [e for e in exams if date.fromisoformat(e["exam_date"]) >= today]
    completed = sum(1 for t in tasks if t["status"] == "Completed")
    pending = sum(1 for t in tasks if t["status"] == "Pending")
    progress = round(completed / max(1, len(tasks)) * 100)
    urgent = sum(1 for e in upcoming if 0 <= (date.fromisoformat(e["exam_date"]) - today).days <= 3)
    return render_template("index.html", exams=exams, tasks=tasks, upcoming=upcoming,
        conflicts=conflict_list(exams), completed=completed, pending=pending,
        progress=progress, urgent=urgent, today=today.isoformat())

@app.post("/add_exam")
def add_exam():
    subject = request.form.get("subject", "").strip()
    exam_date = request.form.get("exam_date", "")
    exam_time = request.form.get("exam_time", "09:00")
    room = request.form.get("room", "").strip()
    difficulty = int(request.form.get("difficulty", 3))
    topics = request.form.get("topics", "").strip()
    if not subject or not exam_date:
        flash("Please enter a subject and exam date.", "error")
    else:
        with db() as con:
            con.execute("INSERT INTO exams(subject,exam_date,exam_time,room,difficulty,topics) VALUES(?,?,?,?,?,?)",
                (subject, exam_date, exam_time, room, difficulty, topics))
        flash(f"{subject} exam added.", "success")
    return redirect(url_for("index"))

@app.post("/delete_exam/<int:exam_id>")
def delete_exam(exam_id):
    with db() as con:
        con.execute("DELETE FROM exams WHERE id=?", (exam_id,))
        con.execute("DELETE FROM tasks WHERE exam_id=?", (exam_id,))
    flash("Exam and its pending study sessions were deleted.", "success")
    return redirect(url_for("index"))

@app.post("/generate_plan")
def plan():
    hours = max(1, min(8, int(request.form.get("hours", 3))))
    result = generate_plan(hours)
    flash(result["message"], "success" if result["created"] else "error")
    return redirect(url_for("index"))

@app.post("/task/<int:task_id>/complete")
def complete_task(task_id):
    with db() as con:
        con.execute("UPDATE tasks SET status='Completed' WHERE id=?", (task_id,))
    return redirect(url_for("index"))

@app.post("/task/<int:task_id>/missed")
def missed_task(task_id):
    with db() as con:
        task = con.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if task:
            # Move missed session to tomorrow; keep completed tasks untouched.
            new_day = (date.today() + timedelta(days=1)).isoformat()
            con.execute("UPDATE tasks SET task_date=?, status='Pending' WHERE id=?", (new_day, task_id))
    flash("The missed session has been moved to tomorrow.", "success")
    return redirect(url_for("index"))

@app.post("/assistant")
def assistant():
    question = request.form.get("question", "").strip().lower()
    exams = all_exams()
    tasks = all_tasks()
    today = date.today()
    upcoming = sorted([e for e in exams if date.fromisoformat(e["exam_date"]) >= today],
                      key=lambda e: e["exam_date"])
    if not exams:
        answer = "I am your local study-planning agent. Add your exams first, then I can prioritize subjects and build a study plan."
    elif any(k in question for k in ["today", "study", "priority", "which subject"]):
        if upcoming:
            e = upcoming[0]
            days = (date.fromisoformat(e["exam_date"]) - today).days
            answer = f"Priority suggestion: focus on {e['subject']}. Its exam is in {days} day(s). Start with one difficult topic, then solve practice questions. Your difficulty rating for this subject is {e['difficulty']}/5."
        else:
            answer = "There are no upcoming exams in your saved timetable. You can use today for revision or add your next exam."
    elif any(k in question for k in ["progress", "completed", "pending"]):
        done = sum(1 for t in tasks if t["status"] == "Completed")
        answer = f"You have completed {done} study session(s), with {sum(1 for t in tasks if t['status']=='Pending')} still pending. Mark sessions complete as you finish them so the dashboard stays accurate."
    elif any(k in question for k in ["conflict", "clash", "same day"]):
        issues = conflict_list(exams)
        answer = "I found these same-day exam warnings: " + " ".join(issues) if issues else "I did not find exams on the same date. Still check the exam times and room details."
    elif any(k in question for k in ["miss", "late", "reschedule"]):
        answer = "Open your Study Plan and press 'Move to tomorrow' beside a missed session. I will keep it pending and update its date."
    else:
        answer = "I can help with priorities, today's study recommendation, progress, exam clashes and missed study sessions. Try asking: 'Which subject should I study today?'"
    return jsonify({"answer": answer})

@app.route("/health")
def health():
    return {"status": "ok", "app": "ExamPilot"}

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
