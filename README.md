# 🧠 QuizMaster - Online Quiz Maker & Challenge Platform

A full-stack, responsive web application for creating, sharing, exploring, and taking interactive quizzes. Built with **Python Flask**, **SQLite / SQLAlchemy**, and **Vanilla HTML5/CSS3/JavaScript** featuring a modern glassmorphic cyberpunk UI design system.

---

## ✨ Features

- 🚀 **Interactive Quiz Taking Experience**:
  - Questions rendered one-by-one with smooth transitions.
  - Live countdown timer with visual warning indicators.
  - Interactive question navigator / jump palette with answered vs unanswered status tracking.
  - Progress bar dynamically updating as questions are completed.
  - Auto-submission when the time limit expires.

- 🛠️ **Dynamic Quiz Builder**:
  - Add and remove questions dynamically without page reloads.
  - Customize multiple-choice options with intuitive radio selectors for correct answers.
  - Configure title, description, category, difficulty (`Easy`, `Medium`, `Hard`), and time limits.
  - Add optional explanations and solution hints for post-quiz learning.

- 📊 **Instant Scoring & Deep Answer Breakdown**:
  - Animated circular SVG score gauge with percentage calculation.
  - Performance rating badges (🏆 *Outstanding Mastery*, 👏 *Good Effort*, 💪 *Keep Practicing*).
  - Complete review key showing what the user picked vs the correct answer, accompanied by detailed explanations.

- 👤 **Personalized User Authentication & Dashboard**:
  - Secure registration and login with `werkzeug.security` password hashing.
  - User dashboard featuring real-time statistics (Quizzes Created, Quizzes Completed, Average Score %, Total Plays Received).
  - Tabbed interface to manage created quizzes (view/delete) and browse historical attempt logs.

- 🎨 **Modern Aesthetics & Responsive Design**:
  - Glassmorphic translucent cards, vibrant gradients, and micro-interactions.
  - One-click Light / Dark Theme toggle with persistent local storage.
  - Fully responsive on mobile phones, tablets, and wide desktop screens.

- 🌱 **Pre-seeded Ready-to-Play Content**:
  - Comes out of the box with 4 rich curated quizzes across Web Development, Python Programming, Science & Universe Trivia, and World Geography.

---

## 📁 Project Structure

```
Online Quiz Maker/
├── app.py                     # Flask application, models, routes & seeder
├── requirements.txt           # Python dependencies
├── static/
│   ├── css/
│   │   └── style.css          # Glassmorphism & Cyber Gradient CSS design system
│   └── js/
│       ├── main.js            # Theme toggle, flash alerts & mobile navigation
│       ├── quiz_builder.js    # Dynamic quiz creation form & validation
│       └── quiz_player.js     # One-by-one quiz player, live timer & submission
├── templates/
│   ├── base.html              # Core layout template with responsive navbar & footer
│   ├── index.html             # Landing page with hero, live stats & featured quizzes
│   ├── login.html             # Glassmorphic user sign-in page
│   ├── register.html          # User registration page
│   ├── quizzes.html           # Quiz library with search, category & difficulty filters
│   ├── quiz_detail.html       # Quiz overview, instructions & high score leaderboard
│   ├── create_quiz.html       # Dynamic quiz builder interface
│   ├── take_quiz.html         # Interactive quiz taking player
│   ├── quiz_result.html       # Results page with animated score dial & review key
│   └── dashboard.html         # User dashboard with stats, history & quiz manager
├── test_app.py                # Automated unit & integration test suite
└── README.md                  # Project documentation
```

---

## 🚀 How to Run Locally

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the Application
```bash
python app.py
```

### 3. Open in Browser
Visit `http://127.0.0.1:5000` in your web browser.

---

## 🔑 Demo Account Credentials

A pre-configured creator account is initialized automatically on first run:
- **Username**: `QuizMaster`
- **Password**: `quiz123`

*(You can also register your own new accounts at any time!)*
