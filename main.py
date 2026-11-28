"""
Offline Menu-Driven Study Assistant & Exam Planner
Course: Computational Thinking and Programming (2026CSAE100) - Bennett University
Uses Python 3.10+ Standard Library ONLY.
"""

import csv
import datetime
import json
import os
import random
import string

DATA_DIR = "data"
KB_FILE = os.path.join(DATA_DIR, "knowledge_base.json")
CHAT_HISTORY_FILE = os.path.join(DATA_DIR, "chat_history.csv")
QUIZ_SCORES_FILE = os.path.join(DATA_DIR, "quiz_scores.csv")

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been",
    "what", "which", "who", "whom", "whose", "where", "when", "why", "how",
    "in", "on", "at", "to", "for", "of", "with", "by", "about", "into",
    "and", "or", "but", "not", "if", "then", "so", "do", "does", "did",
    "can", "could", "should", "would", "will", "shall", "may", "might",
    "i", "me", "my", "you", "your", "we", "our", "it", "its", "this", "that",
    "explain", "define", "tell", "give", "example", "difference", "between"
}


def print_header(title):
    """Print a clean, consistent banner for each menu section."""
    width = 60
    print("\n" + "=" * width)
    print(title.center(width))
    print("=" * width)


def get_int_input(prompt, min_val=None, max_val=None):
    """
    Safely read an integer within an optional [min_val, max_val] range.
    Loops until valid input is entered so non-numeric text never crashes the app.
    """
    while True:
        raw = input(prompt).strip()
        try:
            value = int(raw)
            if min_val is not None and value < min_val:
                print(f"  [!] Please enter a number >= {min_val}.")
                continue
            if max_val is not None and value > max_val:
                print(f"  [!] Please enter a number <= {max_val}.")
                continue
            return value
        except ValueError:
            print("  [!] Invalid input. Please enter a valid whole number.")


def get_date_input(prompt):
    """
    Validate and parse a date in DD-MM-YYYY format using datetime.
    Rejects invalid calendar dates (like 31-02-2026) and past dates.
    """
    today = datetime.date.today()
    while True:
        raw = input(prompt).strip()
        try:
            parsed_date = datetime.datetime.strptime(raw, "%d-%m-%Y").date()
            if parsed_date < today:
                print(f"  [!] That date ({raw}) has already passed. Enter today or a future date.")
                continue
            return parsed_date
        except ValueError:
            print("  [!] Invalid date format. Please use DD-MM-YYYY (e.g., 15-12-2026).")


def load_data():
    """
    Ensure the /data directory and CSV log headers exist, then load knowledge_base.json.
    Returns the loaded knowledge base dictionary (or empty dict if missing/corrupt).
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(CHAT_HISTORY_FILE):
        with open(CHAT_HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "user_question", "matched_topic"])

    if not os.path.exists(QUIZ_SCORES_FILE):
        with open(QUIZ_SCORES_FILE, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "subject", "topic", "score", "total"])

    try:
        with open(KB_FILE, mode="r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                print("  [!] Warning: knowledge_base.json format is invalid.")
                return {}
            return data
    except FileNotFoundError:
        print(f"  [!] Missing '{KB_FILE}'. Please place knowledge_base.json inside '{DATA_DIR}/'.")
        return {}
    except json.JSONDecodeError as err:
        print(f"  [!] Error reading JSON in '{KB_FILE}': {err}")
        return {}


def save_history(record_type="chat", **kwargs):
    """
    Append a single chat log or quiz score row to its respective CSV file.
    Using append mode ('a') guarantees past records are never overwritten.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        if record_type == "chat":
            with open(CHAT_HISTORY_FILE, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    timestamp,
                    kwargs.get("user_question", ""),
                    kwargs.get("matched_topic", "Unmatched")
                ])
        elif record_type == "quiz":
            with open(QUIZ_SCORES_FILE, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    timestamp,
                    kwargs.get("subject", ""),
                    kwargs.get("topic", ""),
                    kwargs.get("score", 0),
                    kwargs.get("total", 0)
                ])
    except OSError as err:
        print(f"  [!] Could not save history to disk: {err}")


def clean_text(text):
    """
    Normalize raw user input into meaningful lowercase keywords:
    1. Convert to lowercase so matching is case-insensitive.
    2. Strip punctuation so 'loops?' matches 'loops'.
    3. Split on whitespace and drop common stopwords.
    """
    if not text:
        return []

    lowered = text.lower()
    translator = str.maketrans("", "", string.punctuation)
    no_punct = lowered.translate(translator)

    words = no_punct.split()
    keywords = [w for w in words if w not in STOPWORDS and len(w) > 1]
    return keywords


def find_answer(keywords, knowledge_base=None):
    """
    Score every topic in knowledge_base against extracted user keywords.
    - +1 point for each keyword matching the topic's 'keywords' list.
    - +2 bonus points if a user keyword appears directly in the topic's 'name'.
    Returns (matched_topic_name, formatted_response).
    """
    if knowledge_base is None:
        knowledge_base = load_data()

    if not knowledge_base:
        return "None", "Knowledge base is empty. Check data/knowledge_base.json."

    all_topics = []
    for subject, topics in knowledge_base.items():
        for topic in topics:
            all_topics.append(f"{subject} -> {topic['name']}")

    if not keywords:
        fallback = "I couldn't find that, try rephrasing.\n\nAvailable topics:\n  - " + "\n  - ".join(all_topics)
        return "Unmatched", fallback

    best_score = 0
    best_subject = ""
    best_topic = None
    min_threshold = 1

    for subject, topics in knowledge_base.items():
        for topic in topics:
            score = 0
            topic_keywords = set(k.lower() for k in topic.get("keywords", []))
            topic_name_words = set(clean_text(topic.get("name", "")))

            for kw in keywords:
                if kw in topic_keywords:
                    score += 1
                if kw in topic_name_words:
                    score += 2

            if score > best_score:
                best_score = score
                best_subject = subject
                best_topic = topic

    if best_topic and best_score >= min_threshold:
        response = (
            f"\n[{best_subject} | {best_topic['name']}] (Match Score: {best_score})\n"
            f"{'-' * 60}\n"
            f"{best_topic['explanation']}"
        )
        return best_topic["name"], response

    fallback = (
        "I couldn't find that, try rephrasing.\n\n"
        "Available topics:\n  - " + "\n  - ".join(all_topics)
    )
    return "Unmatched", fallback


def ask_doubt_flow(knowledge_base):
    """Interactive prompt wrapper for Feature 1."""
    print_header("ASK A DOUBT")
    print("Type your question below (or type 'back' to return to menu).")
    question = input("\nYour Question: ").strip()

    if not question:
        print("  [!] You entered an empty question. Try typing a concept like 'binary complements'.")
        return
    if question.lower() == "back":
        return

    keywords = clean_text(question)
    matched_topic, answer_text = find_answer(keywords, knowledge_base)
    print(answer_text)
    save_history(record_type="chat", user_question=question, matched_topic=matched_topic)


def run_quiz(topic, subject_name="General"):
    """
    Ask up to 5 randomly sampled questions from the chosen topic dictionary.
    Grades answers case-insensitively, prints instant feedback, and saves score.
    """
    questions = topic.get("questions", [])
    if not questions:
        print("  [!] No questions available for this topic yet.")
        return

    num_questions = min(5, len(questions))
    selected = random.sample(questions, num_questions)

    print_header(f"QUIZ: {topic['name'].upper()}")
    print(f"Answer all {num_questions} questions (short word/number answers).\n")

    score = 0
    for idx, item in enumerate(selected, start=1):
        print(f"Q{idx}. {item['q']}")
        user_ans = input("   Your Answer: ").strip().lower()
        correct_ans = str(item["a"]).strip().lower()

        if user_ans == correct_ans:
            print("   -> Correct!\n")
            score += 1
        else:
            print(f"   -> Incorrect. Correct answer: {item['a']}\n")

    percentage = (score / num_questions) * 100
    print("-" * 60)
    print(f"Final Score: {score}/{num_questions} ({percentage:.1f}%)")
    if percentage >= 80:
        print("Feedback: Excellent command of this topic!")
    elif percentage >= 50:
        print("Feedback: Good effort! Review the missed questions.")
    else:
        print("Feedback: Needs revision. Try 'Ask a Doubt' on this topic first.")
    print("-" * 60)

    save_history(
        record_type="quiz",
        subject=subject_name,
        topic=topic["name"],
        score=score,
        total=num_questions
    )


def quiz_menu_flow(knowledge_base):
    """Let the user choose a subject and topic, then launch run_quiz()."""
    if not knowledge_base:
        print("  [!] No subjects loaded. Check data/knowledge_base.json.")
        return

    print_header("TAKE A QUIZ")
    subjects = list(knowledge_base.keys())
    for idx, subj in enumerate(subjects, start=1):
        print(f"  {idx}. {subj}")
    print(f"  {len(subjects) + 1}. Back to Main Menu")

    s_choice = get_int_input("\nSelect Subject number: ", 1, len(subjects) + 1)
    if s_choice == len(subjects) + 1:
        return

    chosen_subject = subjects[s_choice - 1]
    topics = knowledge_base[chosen_subject]

    print(f"\nTopics in {chosen_subject}:")
    for idx, top in enumerate(topics, start=1):
        print(f"  {idx}. {top['name']}")
    print(f"  {len(topics) + 1}. Back to Main Menu")

    t_choice = get_int_input("\nSelect Topic number: ", 1, len(topics) + 1)
    if t_choice == len(topics) + 1:
        return

    chosen_topic = topics[t_choice - 1]
    run_quiz(chosen_topic, subject_name=chosen_subject)


def make_plan(subjects, dates):
    """
    Build and display a prioritized exam revision schedule.
    Sorts by nearest exam date first, then highest difficulty (5 -> 1) on ties.
    """
    today = datetime.date.today()
    plan_items = []

    for subj_info, exam_date in zip(subjects, dates):
        if isinstance(subj_info, dict):
            name = subj_info.get("name", "Unnamed Subject")
            difficulty = subj_info.get("difficulty", 3)
        else:
            name = str(subj_info)
            difficulty = 3

        days_left = (exam_date - today).days

        if days_left == 0:
            daily_hours = 4.0 + (difficulty * 0.5)
            urgency = "EXAM TODAY"
        elif days_left <= 3:
            daily_hours = 3.0 + (difficulty * 0.4)
            urgency = f"{days_left} day(s)"
        elif days_left <= 7:
            daily_hours = 2.0 + (difficulty * 0.3)
            urgency = f"{days_left} days"
        else:
            daily_hours = 1.0 + (difficulty * 0.25)
            urgency = f"{days_left} days"

        plan_items.append({
            "name": name,
            "exam_date": exam_date,
            "days_left": days_left,
            "urgency": urgency,
            "difficulty": difficulty,
            "daily_hours": round(daily_hours, 1)
        })

    plan_items.sort(key=lambda x: (x["days_left"], -x["difficulty"]))

    print_header("PERSONALIZED STUDY PLAN")
    header_fmt = f"{'Priority':<9} | {'Subject':<22} | {'Exam Date':<12} | {'Time Left':<11} | {'Diff':<5} | {'Daily Target'}"
    print(header_fmt)
    print("-" * len(header_fmt))

    for rank, item in enumerate(plan_items, start=1):
        date_str = item["exam_date"].strftime("%d-%m-%Y")
        diff_str = f"{item['difficulty']}/5"
        hours_str = f"{item['daily_hours']} hrs/day"
        print(f"#{rank:<8} | {item['name'][:22]:<22} | {date_str:<12} | {item['urgency']:<11} | {diff_str:<5} | {hours_str}")

    print("-" * len(header_fmt))
    return plan_items


def study_plan_flow():
    """Collect subject names, exam dates, and difficulty levels from user."""
    print_header("MAKE A STUDY PLAN")
    count = get_int_input("How many subjects do you want to plan for? (1-10): ", 1, 10)

    subjects = []
    dates = []

    for i in range(1, count + 1):
        print(f"\n--- Subject {i} of {count} ---")
        while True:
            name = input("  Subject Name: ").strip()
            if name:
                break
            print("  [!] Subject name cannot be empty.")

        exam_date = get_date_input("  Exam Date (DD-MM-YYYY): ")
        difficulty = get_int_input("  Difficulty Level (1 = Easy, 5 = Hard): ", 1, 5)

        subjects.append({"name": name, "difficulty": difficulty})
        dates.append(exam_date)

    make_plan(subjects, dates)


def view_progress():
    """
    Read quiz_scores.csv and chat_history.csv to display performance metrics
    and the 5 most recent doubt queries.
    """
    print_header("YOUR STUDY PROGRESS")

    quiz_rows = []
    if os.path.exists(QUIZ_SCORES_FILE):
        try:
            with open(QUIZ_SCORES_FILE, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        score = int(row["score"])
                        total = int(row["total"])
                        if total > 0:
                            quiz_rows.append({
                                "topic": row["topic"],
                                "subject": row["subject"],
                                "pct": (score / total) * 100
                            })
                    except (ValueError, KeyError):
                        continue
        except OSError as err:
            print(f"  [!] Could not read quiz scores: {err}")

    if not quiz_rows:
        print("Quizzes Taken : 0 (Take a quiz from Option 2 to see stats!)")
    else:
        total_quizzes = len(quiz_rows)
        avg_pct = sum(r["pct"] for r in quiz_rows) / total_quizzes

        topic_totals = {}
        for r in quiz_rows:
            topic_totals.setdefault(r["topic"], []).append(r["pct"])

        topic_avgs = {t: sum(scores) / len(scores) for t, scores in topic_totals.items()}
        best_topic = max(topic_avgs, key=topic_avgs.get)
        weakest_topic = min(topic_avgs, key=topic_avgs.get)

        print(f"Quizzes Taken : {total_quizzes}")
        print(f"Average Score : {avg_pct:.1f}%")
        print(f"Best Topic    : {best_topic} ({topic_avgs[best_topic]:.1f}%)")
        print(f"Weakest Topic : {weakest_topic} ({topic_avgs[weakest_topic]:.1f}%)")

    print("\n--- Last 5 Doubt Questions ---")
    chat_rows = []
    if os.path.exists(CHAT_HISTORY_FILE):
        try:
            with open(CHAT_HISTORY_FILE, mode="r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                chat_rows = list(reader)
        except OSError as err:
            print(f"  [!] Could not read chat history: {err}")

    if not chat_rows:
        print("No questions asked yet.")
    else:
        recent = chat_rows[-5:]
        for idx, row in enumerate(reversed(recent), start=1):
            q_text = row.get("user_question", "")
            matched = row.get("matched_topic", "Unmatched")
            ts = row.get("timestamp", "")
            print(f"  {idx}. [{ts}] \"{q_text}\" -> Matched: {matched}")


def main_menu():
    """Run the primary interactive CLI loop until the user chooses Exit."""
    knowledge_base = load_data()

    while True:
        print_header("BENNETT UNIVERSITY STUDY ASSISTANT")
        print("  1. Ask a Doubt")
        print("  2. Take a Quiz")
        print("  3. Make a Study Plan")
        print("  4. View Progress")
        print("  5. Exit (or type 'exit')")

        choice = input("\nEnter your choice (1-5): ").strip().lower()

        if choice in ("5", "exit", "quit"):
            print("\nAll progress is saved in /data. Good luck with your exams! Goodbye.")
            break
        elif choice == "1":
            ask_doubt_flow(knowledge_base)
        elif choice == "2":
            quiz_menu_flow(knowledge_base)
        elif choice == "3":
            study_plan_flow()
        elif choice == "4":
            view_progress()
        else:
            print("  [!] Invalid option. Please enter a number from 1 to 5 (or 'exit').")


if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\nProgram interrupted. All saved progress is safe. Goodbye!")
