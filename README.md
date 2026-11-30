# Offline Study Assistant & Exam Planner (Upgraded CLI Edition)

**Course:** Computational Thinking and Programming (2026CSAE100) — Bennett University  
**Academic Year:** 2026–27

## Folder Structure
```text
study_chatbot_v2/
├── main.py                      # Upgraded Unicode Box-UI & ANSI Color CLI application
├── README.md                    # Setup guide and features
├── Python_Project_Report.docx   # Formatted Bennett University project report
└── data/
    ├── knowledge_base.json      # 3 subjects, 24 topics, 120 quiz questions
    ├── chat_history.csv         # Auto-logged doubt history
    └── quiz_scores.csv          # Auto-logged quiz scores and percentages
```

## How to Run
1. Ensure **Python 3.10+** is installed (`python --version`).
2. Open a terminal inside `study_chatbot_v2/` and run:
   ```bash
   python main.py
   ```
   *(Pure Python Standard Library — zero `pip install` or internet required.)*

## What's New in This CLI
- **Live Dashboard Status Bar:** Displays loaded syllabus stats, quizzes completed, average accuracy, and total doubts asked right in the header.
- **Unicode Cards & Color Feedback:** Clean box borders, color-coded Correct/Incorrect quiz feedback, and ASCII mastery progress bars (`[████████████░░░░░░░░] 60.0%`).
- **One-Click Topic Quiz After Doubt Lookup:** Immediately launch a 5-question quiz on the topic you just asked about.
- **Built-In Topic Browser:** Type `topics` inside Ask a Doubt to view all 24 syllabus topics at a glance.
