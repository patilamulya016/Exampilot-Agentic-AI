
# Exampilot-Agentic-AI
An Agentic AI Exam TimeTable and study Planner Assistant
# ExamPilot — Agentic AI Exam Timetable Assistant

A Flask + SQLite student exam planner prototype with a local decision-making study agent.

## Features
- Add and delete exams with date, time, room, difficulty and topics.
- Dashboard with upcoming/urgent exams and study completion.
- Generate a study plan using exam urgency, difficulty and topic list.
- Mark study sessions complete.
- Move a missed study session to tomorrow.
- Detect exams scheduled on the same date.
- Ask the local assistant about priorities, progress, clashes and rescheduling.
- Responsive purple-and-white dashboard UI.

## Requirements
- Python 3.9+
- Flask

## Run on Windows
1. Extract this ZIP.
2. Open the extracted `exampilot_agentic_ai` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create and activate a virtual environment (optional but recommended):

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the website:

   ```bash
   python app.py
   ```

7. Open this address in Chrome:

   http://127.0.0.1:5000

The SQLite database `exampilot.db` is created automatically the first time the app starts.

## How to demonstrate the agent
1. Add 3–4 exams with different dates and difficulty levels.
2. Enter comma-separated topics for each exam.
3. Click **Generate with AI agent**.
4. Explain the agent workflow: observe exam data → prioritise urgent/difficult subjects → generate sessions → adapt after missed sessions.
5. Mark one session complete and move another to tomorrow.
6. Ask the assistant: "Which subject should I study today?" or "Do I have any exam conflicts?"

## Important project note
This version is a working local prototype with rule-based agentic decision-making. It does not call Gemini/OpenAI or another external LLM. Do not claim that it uses a trained AI model. A later version can connect an LLM API for natural-language reasoning, while keeping timetable generation and database actions controlled by the application. d497e22 (add ExamPilot Agentic AI Project)
