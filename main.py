"""
Offline Study Assistant & Exam Planner — Upgraded Box-UI CLI Edition
Course: Computational Thinking and Programming (2026CSAE100) - Bennett University
Uses Python 3.10+ Standard Library ONLY (json, csv, datetime, random, os, string, textwrap).
"""

import csv
import datetime
import json
import os
import random
import string
import textwrap

# ---------------------------------------------------------------------------
# CONFIGURATION & CONSTANTS
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
KB_FILE = os.path.join(DATA_DIR, "knowledge_base.json")
CHAT_HISTORY_FILE = os.path.join(DATA_DIR, "chat_history.csv")
QUIZ_SCORES_FILE = os.path.join(DATA_DIR, "quiz_scores.csv")
# ANSI escape codes for clean terminal colors (auto-disabled if unsupported)
USE_COLOR = os.getenv("NO_COLOR") is None
if os.name == "nt":
    os.system("")  # Enable ANSI colors on Windows 10/11 terminals

C_RESET = "\033[0m" if USE_COLOR else ""
C_BOLD = "\033[1m" if USE_COLOR else ""
C_DIM = "\033[2m" if USE_COLOR else ""
C_CYAN = "\033[96m" if USE_COLOR else ""
C_GREEN = "\033[92m" if USE_COLOR else ""
C_YELLOW = "\033[93m" if USE_COLOR else ""
C_RED = "\033[91m" if USE_COLOR else ""
C_BLUE = "\033[94m" if USE_COLOR else ""

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been",
    "what", "which", "who", "whom", "whose", "where", "when", "why", "how",
    "in", "on", "at", "to", "for", "of", "with", "by", "about", "into",
    "and", "or", "but", "not", "if", "then", "so", "do", "does", "did",
    "can", "could", "should", "would", "will", "shall", "may", "might",
    "i", "me", "my", "you", "your", "we", "our", "it", "its", "this", "that",
    "explain", "define", "tell", "give", "example", "difference", "between"
}


# ---------------------------------------------------------------------------
# TERMINAL UI HELPERS (Unicode Box Drawing, Progress Bars & Safe Inputs)
# ---------------------------------------------------------------------------

def clear_screen():
    """Clear terminal viewport cleanly between screens for a dashboard feel."""
    os.system("cls" if os.name == "nt" else "clear")


def print_header(title, subtitle=""):
    """Draw a crisp Unicode double-line banner box for each module."""
    width = 68
    print(f"\n{C_CYAN}╔{'═' * width}╗{C_RESET}")
    print(f"{C_CYAN}║{C_BOLD}{title.center(width)}{C_RESET}{C_CYAN}║{C_RESET}")
    if subtitle:
        print(f"{C_CYAN}║{C_DIM}{subtitle.center(width)}{C_RESET}{C_CYAN}║{C_RESET}")
    print(f"{C_CYAN}╚{'═' * width}╝{C_RESET}")


def print_box(title, body_lines, border_color=C_BLUE):
    """Render wrapped content inside a clean single-line Unicode card."""
    width = 68
    print(f"{border_color}┌─ {C_BOLD}{title}{C_RESET}{border_color} {'─' * max(1, width - len(title) - 3)}┐{C_RESET}")
    for line in body_lines:
        if line == "---":
            print(f"{border_color}├{'─' * width}┤{C_RESET}")
            continue
        wrapped = textwrap.wrap(line, width=width - 4) or [""]
        for w_line in wrapped:
            padding = " " * (width - 3 - len(w_line))
            print(f"{border_color}│{C_RESET}  {w_line}{padding}{border_color}│{C_RESET}")
    print(f"{border_color}└{'─' * width}┘{C_RESET}")


def render_bar(percentage, width=20):
    """Build an ASCII progress bar like [████████████░░░░░░░░] 60.0%."""
    filled = int(round((percentage / 100.0) * width))
    filled = max(0, min(width, filled))
    bar = "█" * filled + "░" * (width - filled)
    color = C_GREEN if percentage >= 75 else (C_YELLOW if percentage >= 50 else C_RED)
    return f"{color}[{bar}] {percentage:5.1f}%{C_RESET}"


def pause(msg="Press Enter to continue..."):
    """Pause screen so the user can read output before returning to menu."""
    input(f"\n{C_DIM}{msg}{C_RESET}")


def get_int_input(prompt, min_val=None, max_val=None):
    """
    Safely read an integer within [min_val, max_val].
    Loops until valid input is entered so letters or out-of-range numbers never crash.
    """
    while True:
        raw = input(f"{C_BOLD}{prompt}{C_RESET}").strip()
        try:
            value = int(raw)
            if min_val is not None and value < min_val:
                print(f"  {C_RED}[!] Please enter a number >= {min_val}.{C_RESET}")
                continue
            if max_val is not None and value > max_val:
                print(f"  {C_RED}[!] Please enter a number <= {max_val}.{C_RESET}")
                continue
            return value
        except ValueError:
            print(f"  {C_RED}[!] Invalid input. Please enter a whole number.{C_RESET}")


def get_date_input(prompt):
    """
    Validate and parse a date in DD-MM-YYYY format using datetime.
    Rejects invalid calendar dates (e.g., 31-02-2026) and past dates.
    """
    today = datetime.date.today()
    while True:
        raw = input(f"{C_BOLD}{prompt}{C_RESET}").strip()
        try:
            parsed_date = datetime.datetime.strptime(raw, "%d-%m-%Y").date()
            if parsed_date < today:
                print(f"  {C_RED}[!] Date ({raw}) is in the past. Enter today or a future date.{C_RESET}")
                continue
            return parsed_date
        except ValueError:
            print(f"  {C_RED}[!] Invalid date. Use DD-MM-YYYY format (e.g., 15-12-2026).{C_RESET}")


# ---------------------------------------------------------------------------
# DATA PERSISTENCE FUNCTIONS (load_data & save_history)
# ---------------------------------------------------------------------------

def load_data():
    """
    Auto-create /data folder and CSV headers if missing, then load knowledge_base.json.
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(CHAT_HISTORY_FILE):
        with open(CHAT_HISTORY_FILE, mode="w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["timestamp", "user_question", "matched_topic"])

    if not os.path.exists(QUIZ_SCORES_FILE):
        with open(QUIZ_SCORES_FILE, mode="w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["timestamp", "subject", "topic", "score", "total"])

    try:
        with open(KB_FILE, mode="r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        print(f"  {C_RED}[!] Missing '{KB_FILE}'. Ensure knowledge_base.json is inside '{DATA_DIR}/'.{C_RESET}")
        return {}
    except json.JSONDecodeError as err:
        print(f"  {C_RED}[!] Corrupt JSON in '{KB_FILE}': {err}{C_RESET}")
        return {}


def save_history(record_type="chat", **kwargs):
    """Append a single chat log or quiz result row to its respective CSV file."""
    os.makedirs(DATA_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        if record_type == "chat":
            with open(CHAT_HISTORY_FILE, mode="a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([
                    timestamp,
                    kwargs.get("user_question", ""),
                    kwargs.get("matched_topic", "Unmatched")
                ])
        elif record_type == "quiz":
            with open(QUIZ_SCORES_FILE, mode="a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([
                    timestamp,
                    kwargs.get("subject", ""),
                    kwargs.get("topic", ""),
                    kwargs.get("score", 0),
                    kwargs.get("total", 0)
                ])
    except OSError as err:
        print(f"  {C_RED}[!] Could not save history: {err}{C_RESET}")


def get_quick_stats():
    """Return (total_quizzes, avg_pct, total_doubts) for the live top status bar."""
    quiz_pcts = []
    if os.path.exists(QUIZ_SCORES_FILE):
        try:
            with open(QUIZ_SCORES_FILE, mode="r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        s, t = int(row["score"]), int(row["total"])
                        if t > 0:
                            quiz_pcts.append((s / t) * 100)
                    except (ValueError, KeyError):
                        continue
        except OSError:
            pass

    doubt_count = 0
    if os.path.exists(CHAT_HISTORY_FILE):
        try:
            with open(CHAT_HISTORY_FILE, mode="r", encoding="utf-8") as f:
                doubt_count = sum(1 for _ in csv.DictReader(f))
        except OSError:
            pass

    avg = (sum(quiz_pcts) / len(quiz_pcts)) if quiz_pcts else 0.0
    return len(quiz_pcts), avg, doubt_count


# ---------------------------------------------------------------------------
# FEATURE 1: DOUBT SOLVER (clean_text & find_answer)
# ---------------------------------------------------------------------------

def clean_text(text):
    """Lowercase text, strip ASCII punctuation, and filter out stopwords."""
    if not text:
        return []
    lowered = text.lower()
    no_punct = lowered.translate(str.maketrans("", "", string.punctuation))
    return [w for w in no_punct.split() if w not in STOPWORDS and len(w) > 1]


def find_answer(keywords, knowledge_base=None):
    """
    Score every syllabus topic against extracted keywords:
    +1 per keyword hit, +2 bonus if keyword appears in the topic name.
    Returns (matched_topic_name, subject_name, score, explanation_or_fallback, is_found).
    """
    if knowledge_base is None:
        knowledge_base = load_data()

    if not knowledge_base:
        return "None", "", 0, "Knowledge base is empty. Check data/knowledge_base.json.", False

    all_topics = [
        f"{subj} -> {top['name']}"
        for subj, tops in knowledge_base.items()
        for top in tops
    ]

    if not keywords:
        return "Unmatched", "", 0, "I couldn't find that, try rephrasing.", False

    best_score = 0
    best_subject = ""
    best_topic = None

    for subject, topics in knowledge_base.items():
        for topic in topics:
            score = 0
            topic_keywords = {k.lower() for k in topic.get("keywords", [])}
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

    if best_topic and best_score >= 1:
        return best_topic["name"], best_subject, best_score, best_topic["explanation"], True

    return "Unmatched", "", 0, "I couldn't find that, try rephrasing.", False


def ask_doubt_flow(knowledge_base):
    """Interactive Doubt Solver loop with instant topic quiz shortcut."""
    while True:
        clear_screen()
        print_header("MODULE 1 :: ASK A DOUBT", "Type any concept question or 'topics' to browse syllabus")
        print(f"  {C_DIM}Commands: [topics] List all 24 topics  |  [back] Main Menu{C_RESET}\n")

        question = input(f"{C_BOLD}Your Question > {C_RESET}").strip()

        if not question:
            print(f"  {C_YELLOW}[!] Please type a question (e.g., 'how do binary complements work?').{C_RESET}")
            pause()
            continue
        if question.lower() == "back":
            return
        if question.lower() == "topics":
            lines = []
            for subj, tops in knowledge_base.items():
                lines.append(f"{subj}: " + ", ".join(t["name"] for t in tops))
                lines.append("---")
            print()
            print_box("AVAILABLE SYLLABUS TOPICS (24)", lines[:-1], C_CYAN)
            pause()
            continue

        keywords = clean_text(question)
        print(f"\n{C_DIM}Extracted Keywords: {keywords if keywords else 'None'}{C_RESET}\n")

        matched_topic, subject, score, result_text, found = find_answer(keywords, knowledge_base)
        save_history(record_type="chat", user_question=question, matched_topic=matched_topic)

        if found:
            print_box(
                f"{subject}  |  {matched_topic}  (Relevance Score: {score})",
                [result_text],
                border_color=C_GREEN
            )
            follow = input(f"\n{C_CYAN}Want to take a 5-question quiz on '{matched_topic}' right now? (y/n): {C_RESET}").strip().lower()
            if follow == "y":
                for top in knowledge_base[subject]:
                    if top["name"] == matched_topic:
                        run_quiz(top, subject_name=subject)
                        return
        else:
            lines = [result_text, "---", "Try keywords from these subjects:"]
            for subj, tops in knowledge_base.items():
                lines.append(f"• {subj}: " + ", ".join(t["name"] for t in tops[:4]) + "...")
            print_box("NO EXACT MATCH FOUND", lines, border_color=C_YELLOW)

        again = input(f"\n{C_BOLD}Ask another doubt? (y/n): {C_RESET}").strip().lower()
        if again != "y":
            return


# ---------------------------------------------------------------------------
# FEATURE 2: INTERACTIVE QUIZ ENGINE (run_quiz)
# ---------------------------------------------------------------------------

def run_quiz(topic, subject_name="General"):
    """
    Ask 5 randomly sampled questions from the selected topic.
    Shows live question counter, instant feedback, ASCII score bar, and saves to CSV.
    """
    questions = topic.get("questions", [])
    if not questions:
        print(f"  {C_RED}[!] No questions available for this topic.{C_RESET}")
        pause()
        return

    num_questions = min(5, len(questions))
    selected = random.sample(questions, num_questions)
    score = 0

    clear_screen()
    print_header(f"QUIZ ARENA :: {topic['name'].upper()}", f"Subject: {subject_name}  |  {num_questions} Short-Answer Questions")

    for idx, item in enumerate(selected, start=1):
        print(f"\n{C_CYAN}[Question {idx} of {num_questions}]{C_RESET}  {C_BOLD}{item['q']}{C_RESET}")
        user_ans = input(f"  {C_YELLOW}Answer > {C_RESET}").strip().lower()
        correct_ans = str(item["a"]).strip().lower()

        if user_ans == correct_ans:
            score += 1
            print(f"  {C_GREEN}✔ Correct!{C_RESET}  (Current Score: {score}/{idx})")
        else:
            print(f"  {C_RED}✘ Incorrect.{C_RESET} Correct answer: {C_BOLD}{item['a']}{C_RESET}  (Current Score: {score}/{idx})")

    percentage = (score / num_questions) * 100
    if percentage >= 80:
        verdict = "Excellent mastery! Ready for exams."
    elif percentage >= 50:
        verdict = "Solid effort! Review the missed concepts."
    else:
        verdict = "Needs revision. Use 'Ask a Doubt' to review this topic."

    print()
    print_box(
        "QUIZ SUMMARY REPORT",
        [
            f"Topic      : {topic['name']} ({subject_name})",
            f"Final Score: {score} / {num_questions}",
            f"Verdict    : {verdict}"
        ],
        border_color=C_GREEN if percentage >= 60 else C_YELLOW
    )
    print(f"  Accuracy Bar: {render_bar(percentage, width=28)}")

    save_history(
        record_type="quiz",
        subject=subject_name,
        topic=topic["name"],
        score=score,
        total=num_questions
    )
    pause()


def quiz_menu_flow(knowledge_base):
    """Subject and topic selector for Quiz mode."""
    if not knowledge_base:
        print(f"  {C_RED}[!] No subjects found in knowledge_base.json.{C_RESET}")
        pause()
        return

    clear_screen()
    print_header("MODULE 2 :: TAKE A QUIZ", "Choose a subject and topic to test your knowledge")

    subjects = list(knowledge_base.keys())
    for idx, subj in enumerate(subjects, start=1):
        print(f"  {C_CYAN}[{idx}]{C_RESET} {subj} ({len(knowledge_base[subj])} topics)")
    print(f"  {C_DIM}[{len(subjects) + 1}] Back to Main Menu{C_RESET}")

    s_choice = get_int_input("\nSelect Subject > ", 1, len(subjects) + 1)
    if s_choice == len(subjects) + 1:
        return

    chosen_subject = subjects[s_choice - 1]
    topics = knowledge_base[chosen_subject]

    print(f"\n{C_BOLD}Topics in {chosen_subject}:{C_RESET}")
    for idx, top in enumerate(topics, start=1):
        print(f"  {C_CYAN}[{idx}]{C_RESET} {top['name']}")
    print(f"  {C_DIM}[{len(topics) + 1}] Back to Main Menu{C_RESET}")

    t_choice = get_int_input("\nSelect Topic > ", 1, len(topics) + 1)
    if t_choice == len(topics) + 1:
        return

    run_quiz(topics[t_choice - 1], subject_name=chosen_subject)


# ---------------------------------------------------------------------------
# FEATURE 3: PRIORITIZED STUDY PLANNER (make_plan)
# ---------------------------------------------------------------------------

def make_plan(subjects, dates):
    """
    Build and display a prioritized exam revision table sorted by
    nearest exam date first, then highest difficulty (5 -> 1) on ties.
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
            urgency = "TODAY!"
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

    print_header("PERSONALIZED EXAM STUDY PLAN", f"Generated on {today.strftime('%d-%m-%Y')}  |  Sorted by Urgency & Difficulty")
    print(f"{C_BOLD}{'Rank':<6} │ {'Subject':<22} │ {'Exam Date':<12} │ {'Time Left':<10} │ {'Diff':<7} │ {'Target'}{C_RESET}")
    print("───────┼────────────────────────┼──────────────┼────────────┼─────────┼─────────────")

    total_daily = 0.0
    for rank, item in enumerate(plan_items, start=1):
        total_daily += item["daily_hours"]
        date_str = item["exam_date"].strftime("%d-%m-%Y")
        stars = "★" * item["difficulty"] + "☆" * (5 - item["difficulty"])
        u_color = C_RED if item["days_left"] <= 3 else (C_YELLOW if item["days_left"] <= 7 else C_GREEN)
        print(
            f"#{rank:<5} │ {item['name'][:22]:<22} │ {date_str:<12} │ "
            f"{u_color}{item['urgency']:<10}{C_RESET} │ {stars:<7} │ {C_BOLD}{item['daily_hours']} hrs/day{C_RESET}"
        )

    print("───────┴────────────────────────┴──────────────┴────────────┴─────────┴─────────────")
    print(f"  Total Recommended Daily Revision Load: {C_CYAN}{C_BOLD}{total_daily:.1f} hrs/day{C_RESET}")
    return plan_items


def study_plan_flow():
    """Collect subject names, exam dates, and difficulty levels from user."""
    clear_screen()
    print_header("MODULE 3 :: MAKE A STUDY PLAN", "Enter upcoming exams to generate a priority timetable")
    count = get_int_input("How many subjects do you want to schedule? (1-10) > ", 1, 10)

    subjects = []
    dates = []

    for i in range(1, count + 1):
        print(f"\n{C_CYAN}--- Subject {i} of {count} ---{C_RESET}")
        while True:
            name = input(f"  {C_BOLD}Subject Name > {C_RESET}").strip()
            if name:
                break
            print(f"  {C_RED}[!] Subject name cannot be empty.{C_RESET}")

        exam_date = get_date_input("  Exam Date (DD-MM-YYYY) > ")
        difficulty = get_int_input("  Difficulty (1 = Easy, 5 = Hard) > ", 1, 5)

        subjects.append({"name": name, "difficulty": difficulty})
        dates.append(exam_date)

    clear_screen()
    make_plan(subjects, dates)
    pause()


# ---------------------------------------------------------------------------
# FEATURE 4: PROGRESS ANALYTICS DASHBOARD
# ---------------------------------------------------------------------------

def view_progress():
    """Read CSV logs and display quiz stats, visual accuracy bars, and last 5 doubts."""
    clear_screen()
    print_header("MODULE 4 :: STUDY PROGRESS & ANALYTICS", "Live metrics loaded from /data/quiz_scores.csv & chat_history.csv")

    quiz_rows = []
    if os.path.exists(QUIZ_SCORES_FILE):
        try:
            with open(QUIZ_SCORES_FILE, mode="r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    try:
                        score, total = int(row["score"]), int(row["total"])
                        if total > 0:
                            quiz_rows.append({
                                "topic": row["topic"],
                                "subject": row["subject"],
                                "pct": (score / total) * 100
                            })
                    except (ValueError, KeyError):
                        continue
        except OSError as err:
            print(f"  {C_RED}[!] Error reading quiz scores: {err}{C_RESET}")

    if not quiz_rows:
        print_box("QUIZ PERFORMANCE", ["No quizzes taken yet. Select Option 2 from the main menu to start!"], C_YELLOW)
    else:
        total_quizzes = len(quiz_rows)
        avg_pct = sum(r["pct"] for r in quiz_rows) / total_quizzes

        topic_totals = {}
        for r in quiz_rows:
            topic_totals.setdefault(r["topic"], []).append(r["pct"])

        topic_avgs = {t: sum(s) / len(s) for t, s in topic_totals.items()}
        best_topic = max(topic_avgs, key=topic_avgs.get)
        weakest_topic = min(topic_avgs, key=topic_avgs.get)

        print_box(
            "OVERALL QUIZ METRICS",
            [
                f"Total Quizzes Completed : {total_quizzes}",
                f"Overall Average Score   : {avg_pct:.1f}%",
                f"Strongest Topic         : {best_topic} ({topic_avgs[best_topic]:.1f}%)",
                f"Needs Focus (Weakest)   : {weakest_topic} ({topic_avgs[weakest_topic]:.1f}%)"
            ],
            border_color=C_GREEN
        )

        print(f"\n{C_BOLD}Topic-Wise Mastery Breakdown:{C_RESET}")
        for topic_name, avg_score in sorted(topic_avgs.items(), key=lambda x: -x[1]):
            print(f"  {topic_name[:28]:<28} {render_bar(avg_score, width=20)}")

    print(f"\n{C_BOLD}Recent Doubt Queries (Last 5):{C_RESET}")
    chat_rows = []
    if os.path.exists(CHAT_HISTORY_FILE):
        try:
            with open(CHAT_HISTORY_FILE, mode="r", encoding="utf-8") as f:
                chat_rows = list(csv.DictReader(f))
        except OSError:
            pass

    if not chat_rows:
        print(f"  {C_DIM}No questions asked yet.{C_RESET}")
    else:
        for idx, row in enumerate(reversed(chat_rows[-5:]), start=1):
            q_text = row.get("user_question", "")
            matched = row.get("matched_topic", "Unmatched")
            ts = row.get("timestamp", "")
            tag_color = C_GREEN if matched != "Unmatched" else C_YELLOW
            print(f"  {idx}. {C_DIM}[{ts}]{C_RESET} \"{q_text}\" -> {tag_color}{matched}{C_RESET}")

    pause()


# ---------------------------------------------------------------------------
# MAIN MENU LOOP
# ---------------------------------------------------------------------------

def main_menu():
    """Run the primary interactive CLI dashboard until the user exits."""
    knowledge_base = load_data()
    total_topics = sum(len(v) for v in knowledge_base.values())

    while True:
        clear_screen()
        q_count, q_avg, d_count = get_quick_stats()
        status_line = f"Syllabus: {len(knowledge_base)} Subjects / {total_topics} Topics  |  Quizzes: {q_count} ({q_avg:.0f}% avg)  |  Doubts: {d_count}"

        print_header("BENNETT UNIVERSITY :: OFFLINE STUDY ASSISTANT", status_line)
        print(f"""
  {C_CYAN}[1]{C_RESET} {C_BOLD}Ask a Doubt{C_RESET}         {C_DIM}— Instant keyword lookup across 24 CSE topics{C_RESET}
  {C_CYAN}[2]{C_RESET} {C_BOLD}Take a Quiz{C_RESET}         {C_DIM}— 5 randomized questions with live score tracking{C_RESET}
  {C_CYAN}[3]{C_RESET} {C_BOLD}Make a Study Plan{C_RESET}   {C_DIM}— Priority exam timetable sorted by date & difficulty{C_RESET}
  {C_CYAN}[4]{C_RESET} {C_BOLD}View Progress{C_RESET}       {C_DIM}— Visual mastery bars, weak topics & chat history{C_RESET}
  {C_RED}[5]{C_RESET} {C_BOLD}Exit{C_RESET}                {C_DIM}— Save all logs in /data and close program{C_RESET}
""")

        choice = input(f"{C_BOLD}Select an option (1-5) > {C_RESET}").strip().lower()

        if choice in ("5", "exit", "quit"):
            print(f"\n{C_GREEN}✔ All progress is saved in /{DATA_DIR}. Good luck with your exams!{C_RESET}\n")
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
            print(f"  {C_RED}[!] Invalid option '{choice}'. Please enter 1, 2, 3, 4, or 5.{C_RESET}")
            pause()


if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n\n{C_YELLOW}Session interrupted. All saved progress in /{DATA_DIR} is safe. Goodbye!{C_RESET}\n")
