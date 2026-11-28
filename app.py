import datetime
import csv
import os
import random
from flask import Flask, jsonify, render_template, request

import main as core

app = Flask(__name__)


def read_quiz_rows():
    rows = []
    if os.path.exists(core.QUIZ_SCORES_FILE):
        with open(core.QUIZ_SCORES_FILE, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    score, total = int(row["score"]), int(row["total"])
                    if total:
                        rows.append({**row, "score": score, "total": total, "pct": round(score / total * 100, 1)})
                except (ValueError, KeyError):
                    pass
    return rows


def read_chat_rows():
    if not os.path.exists(core.CHAT_HISTORY_FILE):
        return []
    with open(core.CHAT_HISTORY_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_stats():
    quiz_rows = read_quiz_rows()
    chat_rows = read_chat_rows()
    by_topic = {}
    for row in quiz_rows:
        by_topic.setdefault(row["topic"], []).append(row["pct"])
    topic_avgs = {topic: round(sum(scores) / len(scores), 1) for topic, scores in by_topic.items()}
    best = max(topic_avgs, key=topic_avgs.get) if topic_avgs else "No attempts yet"
    weakest = min(topic_avgs, key=topic_avgs.get) if topic_avgs else "No attempts yet"
    return {
        "quizzes": len(quiz_rows),
        "average": round(sum(row["pct"] for row in quiz_rows) / len(quiz_rows), 1) if quiz_rows else 0,
        "best": best,
        "best_score": topic_avgs.get(best, 0),
        "weakest": weakest,
        "weakest_score": topic_avgs.get(weakest, 0),
        "topics": [{"name": k, "score": v} for k, v in sorted(topic_avgs.items(), key=lambda x: -x[1])],
        "recent_questions": list(reversed(chat_rows[-5:])),
    }


@app.get("/")
def index():
    kb = core.load_data()
    subjects = [{"name": subject, "topics": [topic["name"] for topic in topics], "count": len(topics)} for subject, topics in kb.items()]
    return render_template("index.html", subjects=subjects, stats=build_stats(), today=datetime.date.today().strftime("%d-%m-%Y"))


@app.post("/api/ask")
def ask():
    payload = request.get_json(silent=True) or {}
    question = str(payload.get("question", "")).strip()
    if not question:
        return jsonify({"error": "Ask a question first."}), 400
    kb = core.load_data()
    topic, answer = core.find_answer(core.clean_text(question), kb)
    core.save_history(record_type="chat", user_question=question, matched_topic=topic)
    clean_answer = answer.replace(f"[{next((s for s, ts in kb.items() for t in ts if t['name'] == topic), 'Study Assistant')} | {topic}] (Match Score: ", "") if False else answer
    return jsonify({"topic": topic, "answer": clean_answer, "stats": build_stats()})


@app.get("/api/quiz/topics")
def quiz_topics():
    kb = core.load_data()
    return jsonify({subject: [{"name": t["name"], "count": len(t.get("questions", []))} for t in topics] for subject, topics in kb.items()})


@app.post("/api/quiz/start")
def quiz_start():
    payload = request.get_json(silent=True) or {}
    subject, topic_name = payload.get("subject"), payload.get("topic")
    kb = core.load_data()
    topic = next((t for t in kb.get(subject, []) if t["name"] == topic_name), None)
    if not topic:
        return jsonify({"error": "Topic not found."}), 404
    selected = random.sample(topic.get("questions", []), min(5, len(topic.get("questions", []))))
    return jsonify({"subject": subject, "topic": topic_name, "questions": [{"q": q["q"], "a": q["a"]} for q in selected]})


@app.post("/api/quiz/submit")
def quiz_submit():
    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers", [])
    questions = payload.get("questions", [])
    score = sum(str(answer).strip().lower() == str(q.get("a", "")).strip().lower() for answer, q in zip(answers, questions))
    total = len(questions)
    core.save_history(record_type="quiz", subject=payload.get("subject", "General"), topic=payload.get("topic", ""), score=score, total=total)
    pct = round(score / total * 100, 1) if total else 0
    feedback = "Excellent command of this topic." if pct >= 80 else "Good effort — review the missed questions." if pct >= 50 else "Time for a focused revision sprint."
    return jsonify({"score": score, "total": total, "percentage": pct, "feedback": feedback, "stats": build_stats()})


@app.post("/api/plan")
def plan():
    payload = request.get_json(silent=True) or {}
    items = payload.get("items", [])
    subjects, dates = [], []
    try:
        for item in items:
            date = datetime.datetime.strptime(item["date"], "%Y-%m-%d").date()
            if date < datetime.date.today():
                return jsonify({"error": "Exam dates must be today or in the future."}), 400
            subjects.append({"name": item["name"], "difficulty": int(item["difficulty"])})
            dates.append(date)
        result = core.make_plan(subjects, dates)
        return jsonify({"items": [{**x, "exam_date": x["exam_date"].strftime("%d %b %Y")} for x in result]})
    except (KeyError, ValueError):
        return jsonify({"error": "Complete every subject, date, and difficulty field."}), 400


@app.get("/api/progress")
def progress():
    return jsonify(build_stats())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
