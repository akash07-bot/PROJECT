# Orbit Study Assistant

A polished browser-based study workspace for Bennett University's Computational Thinking and Programming course (2026CSAE100). The original offline CLI engine is still included in `main.py`; the new Flask interface in `app.py` uses the same local JSON knowledge base and CSV progress logs.

## Run the web interface

From this folder:

```bash
python3 app.py
```

Then open `http://localhost:5000` in a browser.

## What’s included

- Overview dashboard with syllabus pulse, recent questions, and quick actions
- Chat-style doubt solver backed by `data/knowledge_base.json`
- Guided five-question quizzes with instant feedback and saved scores
- Deadline-aware study planner prioritized by days left and difficulty
- Progress analytics sourced from `data/quiz_scores.csv` and `data/chat_history.csv`
- Responsive layout that works on desktop and smaller screens

## Original CLI mode

The standard-library CLI is still available:

```bash
python3 main.py
```
