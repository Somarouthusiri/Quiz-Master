import os
from datetime import datetime, timezone
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, session, jsonify, abort
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'online-quiz-maker-secret-key-2026')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz_maker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    quizzes = db.relationship('Quiz', backref='creator', lazy=True, cascade="all, delete-orphan")
    attempts = db.relationship('QuizAttempt', backref='user', lazy=True, cascade="all, delete-orphan")

    def __init__(self, username=None, email=None, password_hash=None, **kwargs):
        super().__init__(**kwargs)
        if username is not None:
            self.username = username
        if email is not None:
            self.email = email
        if password_hash is not None:
            self.password_hash = password_hash

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Quiz(db.Model):
    __tablename__ = 'quizzes'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), nullable=False, default='General Knowledge')
    difficulty = db.Column(db.String(20), nullable=False, default='Medium')  # Easy, Medium, Hard
    time_limit = db.Column(db.Integer, default=5)  # in minutes; 0 for unlimited
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    is_published = db.Column(db.Boolean, default=True)

    questions = db.relationship('Question', backref='quiz', lazy=True, cascade="all, delete-orphan", order_by="Question.order")
    attempts = db.relationship('QuizAttempt', backref='quiz', lazy=True, cascade="all, delete-orphan")

    def __init__(self, title=None, description=None, category='General Knowledge', difficulty='Medium', time_limit=5, creator_id=None, is_published=True, **kwargs):
        super().__init__(**kwargs)
        if title is not None:
            self.title = title
        if description is not None:
            self.description = description
        self.category = category
        self.difficulty = difficulty
        self.time_limit = time_limit
        if creator_id is not None:
            self.creator_id = creator_id
        self.is_published = is_published

    @property
    def question_count(self):
        return len(self.questions)

    @property
    def total_attempts(self):
        return len(self.attempts)

    @property
    def average_score(self):
        if not self.attempts:
            return 0
        total = sum(a.percentage for a in self.attempts)
        return round(total / len(self.attempts), 1)


class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=True)
    order = db.Column(db.Integer, default=0)

    options = db.relationship('Option', backref='question', lazy=True, cascade="all, delete-orphan")

    def __init__(self, quiz_id=None, question_text=None, explanation=None, order=0, **kwargs):
        super().__init__(**kwargs)
        if quiz_id is not None:
            self.quiz_id = quiz_id
        if question_text is not None:
            self.question_text = question_text
        if explanation is not None:
            self.explanation = explanation
        self.order = order


class Option(db.Model):
    __tablename__ = 'options'
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    option_text = db.Column(db.String(255), nullable=False)
    is_correct = db.Column(db.Boolean, default=False, nullable=False)

    def __init__(self, question_id=None, option_text=None, is_correct=False, **kwargs):
        super().__init__(**kwargs)
        if question_id is not None:
            self.question_id = question_id
        if option_text is not None:
            self.option_text = option_text
        self.is_correct = is_correct


class QuizAttempt(db.Model):
    __tablename__ = 'quiz_attempts'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    time_taken_seconds = db.Column(db.Integer, default=0)
    completed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    answers = db.relationship('UserAnswer', backref='attempt', lazy=True, cascade="all, delete-orphan")

    def __init__(self, quiz_id=None, user_id=None, score=0, total_questions=0, percentage=0.0, time_taken_seconds=0, **kwargs):
        super().__init__(**kwargs)
        if quiz_id is not None:
            self.quiz_id = quiz_id
        if user_id is not None:
            self.user_id = user_id
        self.score = score
        self.total_questions = total_questions
        self.percentage = percentage
        self.time_taken_seconds = time_taken_seconds


class UserAnswer(db.Model):
    __tablename__ = 'user_answers'
    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey('quiz_attempts.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    selected_option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=True)
    is_correct = db.Column(db.Boolean, default=False)

    question = db.relationship('Question')
    selected_option = db.relationship('Option')

    def __init__(self, attempt_id=None, question_id=None, selected_option_id=None, is_correct=False, **kwargs):
        super().__init__(**kwargs)
        if attempt_id is not None:
            self.attempt_id = attempt_id
        if question_id is not None:
            self.question_id = question_id
        self.selected_option_id = selected_option_id
        self.is_correct = is_correct


# ---------------------------------------------------------------------------
# Auth Helper, Cache Headers & Context Processor
# ---------------------------------------------------------------------------

@app.after_request
def add_cache_control_headers(response):
    """Prevent browser caching of pages to ensure authentication check on back/re-entry."""
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.before_request
def require_login():
    """Global guard: Home page, auth, session clearing, and static assets are public; all other features require login."""
    public_endpoints = {'index', 'login', 'register', 'logout', 'api_clear_session', 'static'}
    if request.endpoint and request.endpoint not in public_endpoints:
        if 'user_id' not in session:
            if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'Authentication required. Please log in.'}), 401
            
            flash('Please log in to continue.', 'warning')
            target_path = request.path
            if request.query_string:
                target_path += '?' + request.query_string.decode('utf-8')
            
            return redirect(url_for('login', next=target_path))

@app.route('/api/clear-session', methods=['GET', 'POST'])
def api_clear_session():
    """Clear server session when user tab session expires upon re-entering the site."""
    session.clear()
    return jsonify({'success': True, 'message': 'Session cleared'})

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in or register to access this page.', 'warning')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_current_user():
    user = None
    if 'user_id' in session:
        user = db.session.get(User, session['user_id'])
    return dict(current_user=user)


# ---------------------------------------------------------------------------
# Core Routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    featured_quizzes = Quiz.query.filter_by(is_published=True).order_by(Quiz.created_at.desc()).limit(6).all()
    stats = {
        'total_quizzes': Quiz.query.filter_by(is_published=True).count(),
        'total_attempts': QuizAttempt.query.count(),
        'total_users': User.query.count(),
    }
    categories = ['Technology', 'Science', 'Programming', 'General Knowledge', 'History', 'Geography']
    return render_template('index.html', featured_quizzes=featured_quizzes, stats=stats, categories=categories)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html', username=username, email=email)

        if len(username) < 3:
            flash('Username must be at least 3 characters long.', 'danger')
            return render_template('register.html', username=username, email=email)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html', username=username, email=email)

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html', username=username, email=email)

        from sqlalchemy import func
        if User.query.filter(func.lower(User.username) == username.lower()).first():
            flash('Username is already taken. Please choose another.', 'danger')
            return render_template('register.html', email=email)

        if User.query.filter(func.lower(User.email) == email.lower()).first():
            flash('Email is already registered. Please login instead.', 'danger')
            return render_template('register.html', username=username)

        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        session.clear()
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        session.permanent = False
        flash(f'Account created successfully! Welcome, {new_user.username}.', 'success')
        return redirect(url_for('index'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_id = request.form.get('login_id', '').strip()
        password_raw = request.form.get('password', '')
        password_clean = password_raw.strip()
        remember = request.form.get('remember')

        if not login_id or not password_raw:
            flash('Please provide both username/email and password.', 'danger')
            return render_template('login.html', login_id=login_id)

        from sqlalchemy import func
        user = User.query.filter(
            (func.lower(User.username) == login_id.lower()) | 
            (func.lower(User.email) == login_id.lower())
        ).first()

        if user and (user.check_password(password_raw) or user.check_password(password_clean)):
            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session.permanent = bool(remember)
            flash(f'Welcome back, {user.username}!', 'success')
            
            next_page = request.args.get('next')
            if not next_page or any(p in next_page for p in ['/login', '/register', '/logout']):
                next_page = url_for('index')
            return redirect(next_page)
        else:
            flash('Invalid username/email or password. Please check your credentials.', 'danger')
            return render_template('login.html', login_id=login_id)

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been successfully logged out.', 'info')
    return redirect(url_for('login'))


# ---------------------------------------------------------------------------
# Quiz Browsing & Search
# ---------------------------------------------------------------------------

@app.route('/quizzes')
def quizzes():
    category = request.args.get('category', '').strip()
    difficulty = request.args.get('difficulty', '').strip()
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'newest')

    query = Quiz.query.filter_by(is_published=True)

    if category and category != 'All':
        query = query.filter(Quiz.category.ilike(category))

    if difficulty and difficulty != 'All':
        query = query.filter(Quiz.difficulty.ilike(difficulty))

    if search:
        query = query.filter(
            (Quiz.title.ilike(f'%{search}%')) |
            (Quiz.description.ilike(f'%{search}%')) |
            (Quiz.category.ilike(f'%{search}%'))
        )

    if sort_by == 'oldest':
        query = query.order_by(Quiz.created_at.asc())
    elif sort_by == 'questions':
        # Subquery for question count sort or standard order
        query = query.order_by(Quiz.created_at.desc())
    else:
        query = query.order_by(Quiz.created_at.desc())

    quiz_list = query.all()

    all_categories = db.session.query(Quiz.category).distinct().all()
    categories = sorted(list(set([c[0] for c in all_categories if c[0]])))

    return render_template(
        'quizzes.html',
        quizzes=quiz_list,
        categories=categories,
        selected_category=category or 'All',
        selected_difficulty=difficulty or 'All',
        search_query=search,
        selected_sort=sort_by
    )


# ---------------------------------------------------------------------------
# Quiz Creation & Editing
# ---------------------------------------------------------------------------

@app.route('/quiz/create', methods=['GET', 'POST'])
@login_required
def create_quiz():
    if request.method == 'POST':
        # Handles JSON payload from dynamic builder or standard form
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form

        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        category = data.get('category', 'General Knowledge').strip()
        difficulty = data.get('difficulty', 'Medium').strip()
        time_limit = int(data.get('time_limit', 5) or 0)

        if not title:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Quiz title is required.'}), 400
            flash('Quiz title is required.', 'danger')
            return render_template('create_quiz.html')

        questions_data = data.get('questions', [])
        if not questions_data or len(questions_data) == 0:
            if request.is_json:
                return jsonify({'success': False, 'error': 'Please add at least one question.'}), 400
            flash('Please add at least one question with options.', 'danger')
            return render_template('create_quiz.html')

        new_quiz = Quiz(
            title=title,
            description=description,
            category=category,
            difficulty=difficulty,
            time_limit=time_limit,
            creator_id=session['user_id']
        )
        db.session.add(new_quiz)
        db.session.flush()

        for idx, q_data in enumerate(questions_data):
            q_text = q_data.get('question_text', '').strip()
            if not q_text:
                continue

            explanation = q_data.get('explanation', '').strip()
            question = Question(
                quiz_id=new_quiz.id,
                question_text=q_text,
                explanation=explanation,
                order=idx + 1
            )
            db.session.add(question)
            db.session.flush()

            options = q_data.get('options', [])
            correct_index = int(q_data.get('correct_option', 0))

            for opt_idx, opt_text in enumerate(options):
                opt_str = str(opt_text).strip()
                if not opt_str:
                    continue
                is_correct = (opt_idx == correct_index)
                option = Option(
                    question_id=question.id,
                    option_text=opt_str,
                    is_correct=is_correct
                )
                db.session.add(option)

        db.session.commit()

        if request.is_json:
            return jsonify({
                'success': True,
                'quiz_id': new_quiz.id,
                'redirect_url': url_for('quiz_detail', quiz_id=new_quiz.id)
            })

        flash('Quiz created successfully!', 'success')
        return redirect(url_for('quiz_detail', quiz_id=new_quiz.id))

    return render_template('create_quiz.html')


@app.route('/quiz/<int:quiz_id>')
def quiz_detail(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if not quiz or not quiz.is_published:
        abort(404)

    # Fetch recent attempts for leaderboard / stats
    top_attempts = QuizAttempt.query.filter_by(quiz_id=quiz_id).order_by(QuizAttempt.score.desc(), QuizAttempt.time_taken_seconds.asc()).limit(5).all()

    user_best_attempt = None
    if 'user_id' in session:
        user_best_attempt = QuizAttempt.query.filter_by(
            quiz_id=quiz_id, user_id=session['user_id']
        ).order_by(QuizAttempt.score.desc()).first()

    return render_template(
        'quiz_detail.html',
        quiz=quiz,
        top_attempts=top_attempts,
        user_best_attempt=user_best_attempt
    )


@app.route('/quiz/<int:quiz_id>/take')
@login_required
def take_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if not quiz or not quiz.is_published:
        abort(404)

    if not quiz.questions:
        flash('This quiz has no questions yet.', 'warning')
        return redirect(url_for('quiz_detail', quiz_id=quiz_id))

    return render_template('take_quiz.html', quiz=quiz)


@app.route('/api/quiz/<int:quiz_id>')
@login_required
def api_quiz_data(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if not quiz or not quiz.is_published:
        return jsonify({'error': 'Quiz not found'}), 404

    data = {
        'id': quiz.id,
        'title': quiz.title,
        'category': quiz.category,
        'time_limit': quiz.time_limit,
        'total_questions': len(quiz.questions),
        'questions': []
    }

    for q in quiz.questions:
        data['questions'].append({
            'id': q.id,
            'text': q.question_text,
            'options': [{'id': opt.id, 'text': opt.option_text} for opt in q.options]
        })

    return jsonify(data)


@app.route('/quiz/<int:quiz_id>/submit', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if not quiz:
        abort(404)

    user_id = session['user_id']
    time_taken = 0

    if request.is_json:
        data = request.get_json()
        submitted_answers = data.get('answers', {})  # { question_id_str: option_id }
        time_taken = int(data.get('time_taken', 0))
    else:
        submitted_answers = {}
        time_taken = int(request.form.get('time_taken', 0))
        for q in quiz.questions:
            opt_val = request.form.get(f'question_{q.id}')
            if opt_val:
                submitted_answers[str(q.id)] = int(opt_val)

    score = 0
    total_questions = len(quiz.questions)

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=user_id,
        score=0,
        total_questions=total_questions,
        percentage=0.0,
        time_taken_seconds=time_taken
    )
    db.session.add(attempt)
    db.session.flush()

    for q in quiz.questions:
        selected_opt_id = submitted_answers.get(str(q.id))
        is_correct = False

        if selected_opt_id is not None:
            selected_opt_id = int(selected_opt_id)
            # Check correctness
            opt = Option.query.filter_by(id=selected_opt_id, question_id=q.id).first()
            if opt and opt.is_correct:
                is_correct = True
                score += 1

        user_ans = UserAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            selected_option_id=selected_opt_id if selected_opt_id else None,
            is_correct=is_correct
        )
        db.session.add(user_ans)

    attempt.score = score
    attempt.percentage = round((score / total_questions * 100), 1) if total_questions > 0 else 0.0
    db.session.commit()

    if request.is_json:
        return jsonify({
            'success': True,
            'attempt_id': attempt.id,
            'redirect_url': url_for('quiz_result', attempt_id=attempt.id)
        })

    return redirect(url_for('quiz_result', attempt_id=attempt.id))


@app.route('/quiz/result/<int:attempt_id>')
@login_required
def quiz_result(attempt_id):
    attempt = db.session.get(QuizAttempt, attempt_id)
    if not attempt:
        abort(404)

    # Permission check: user who took it or creator
    if attempt.user_id != session['user_id'] and attempt.quiz.creator_id != session['user_id']:
        flash('You do not have permission to view this result.', 'danger')
        return redirect(url_for('dashboard'))

    # Prepare detailed review data
    review_data = []
    for user_ans in attempt.answers:
        q = user_ans.question
        correct_option = Option.query.filter_by(question_id=q.id, is_correct=True).first()
        review_data.append({
            'question': q,
            'selected_option': user_ans.selected_option,
            'correct_option': correct_option,
            'is_correct': user_ans.is_correct,
            'all_options': q.options
        })

    return render_template(
        'quiz_result.html',
        attempt=attempt,
        quiz=attempt.quiz,
        review_data=review_data
    )


# ---------------------------------------------------------------------------
# User Dashboard
# ---------------------------------------------------------------------------

@app.route('/dashboard')
@login_required
def dashboard():
    user = db.session.get(User, session['user_id'])
    my_quizzes = Quiz.query.filter_by(creator_id=user.id).order_by(Quiz.created_at.desc()).all()
    my_attempts = QuizAttempt.query.filter_by(user_id=user.id).order_by(QuizAttempt.completed_at.desc()).all()

    # User statistics
    total_taken = len(my_attempts)
    avg_score = round(sum(a.percentage for a in my_attempts) / total_taken, 1) if total_taken > 0 else 0
    total_created = len(my_quizzes)
    total_plays_received = sum(len(q.attempts) for q in my_quizzes)

    stats = {
        'total_taken': total_taken,
        'avg_score': avg_score,
        'total_created': total_created,
        'total_plays_received': total_plays_received
    }

    return render_template(
        'dashboard.html',
        user=user,
        my_quizzes=my_quizzes,
        my_attempts=my_attempts,
        stats=stats
    )


@app.route('/quiz/<int:quiz_id>/delete', methods=['POST'])
@login_required
def delete_quiz(quiz_id):
    quiz = db.session.get(Quiz, quiz_id)
    if not quiz:
        abort(404)

    if quiz.creator_id != session['user_id']:
        flash('You are not authorized to delete this quiz.', 'danger')
        return redirect(url_for('dashboard'))

    db.session.delete(quiz)
    db.session.commit()
    flash(f'Quiz "{quiz.title}" has been deleted.', 'info')
    return redirect(url_for('dashboard'))


# ---------------------------------------------------------------------------
# Database Seeder for Initial Rich Data
# ---------------------------------------------------------------------------

def seed_database():
    with app.app_context():
        db.create_all()

        if User.query.count() == 0:
            # Create a demo admin/creator user
            demo_user = User(username='QuizMaster', email='master@quizmaker.com')
            demo_user.set_password('quiz123')
            db.session.add(demo_user)
            db.session.flush()

            # 1. Web Development Quiz
            quiz1 = Quiz(
                title='Mastering Web Development & HTML/CSS/JS',
                description='Test your fundamental and modern knowledge of HTML5, CSS Flexbox/Grid, and modern JavaScript ES6+.',
                category='Programming',
                difficulty='Medium',
                time_limit=5,
                creator_id=demo_user.id
            )
            db.session.add(quiz1)
            db.session.flush()

            q1_items = [
                {
                    'text': 'Which HTML5 element is used for the primary navigation block in a document?',
                    'explanation': 'The <nav> element represents a section of a page whose purpose is to provide navigation links.',
                    'options': [('<nav>', True), ('<header>', False), ('<section>', False), ('<menu>', False)]
                },
                {
                    'text': 'In CSS Flexbox, which property aligns items along the cross-axis?',
                    'explanation': '`align-items` aligns flex items along the cross axis, while `justify-content` aligns along the main axis.',
                    'options': [('justify-content', False), ('align-items', True), ('flex-direction', False), ('cross-align', False)]
                },
                {
                    'text': 'What is the output of `typeof null` in JavaScript?',
                    'explanation': 'In JavaScript, `typeof null` returns "object", which is a historical bug retained for backward compatibility.',
                    'options': [('null', False), ('undefined', False), ('object', True), ('number', False)]
                },
                {
                    'text': 'Which keyword declares a block-scoped variable that cannot be reassigned in modern JavaScript?',
                    'explanation': '`const` defines block-scoped constants that cannot be reassigned after declaration.',
                    'options': [('let', False), ('var', False), ('const', True), ('immutable', False)]
                },
                {
                    'text': 'What does CSS specificity hierarchy prioritize when all rules target the same element?',
                    'explanation': 'Inline styles have highest specificity (1,0,0,0), followed by IDs (0,1,0,0), Classes/Attributes (0,0,1,0), and Elements (0,0,0,1).',
                    'options': [('Class selectors', False), ('ID selectors', False), ('Inline styles', True), ('Universal selector', False)]
                }
            ]

            for idx, item in enumerate(q1_items):
                question = Question(quiz_id=quiz1.id, question_text=item['text'], explanation=item['explanation'], order=idx+1)
                db.session.add(question)
                db.session.flush()
                for opt_text, is_correct in item['options']:
                    db.session.add(Option(question_id=question.id, option_text=opt_text, is_correct=is_correct))

            # 2. Python Programming Mastery
            quiz2 = Quiz(
                title='Python Core Concepts & Algorithms',
                description='Challenge yourself with Python data structures, list comprehensions, decorators, and OOP fundamentals.',
                category='Technology',
                difficulty='Easy',
                time_limit=4,
                creator_id=demo_user.id
            )
            db.session.add(quiz2)
            db.session.flush()

            q2_items = [
                {
                    'text': 'Which of the following data types is mutable in Python?',
                    'explanation': 'Lists and dictionaries are mutable, while tuples, strings, and integers are immutable.',
                    'options': [('Tuple', False), ('String', False), ('List', True), ('Frozenset', False)]
                },
                {
                    'text': 'What is the correct syntax for a Python list comprehension that squares even numbers from 0 to 9?',
                    'explanation': '[x**2 for x in range(10) if x % 2 == 0] generates squares of 0, 2, 4, 6, 8.',
                    'options': [
                        ('[x**2 for x in range(10) if x % 2 == 0]', True),
                        ('[x*2 for x in range(10) where x % 2 == 0]', False),
                        ('[x**2 if x % 2 == 0 in range(10)]', False),
                        ('for x in range(10): x**2 if x % 2 == 0', False)
                    ]
                },
                {
                    'text': 'What special method in Python is known as the initializer/constructor of a class?',
                    'explanation': '__init__ is invoked automatically when creating an instance of a class.',
                    'options': [('__construct__', False), ('__init__', True), ('__new__', False), ('__main__', False)]
                },
                {
                    'text': 'What will `bool([])` evaluate to in Python?',
                    'explanation': 'Empty collections (lists, tuples, dicts, sets, strings) evaluate to False (falsy values).',
                    'options': [('True', False), ('False', True), ('None', False), ('SyntaxError', False)]
                }
            ]

            for idx, item in enumerate(q2_items):
                question = Question(quiz_id=quiz2.id, question_text=item['text'], explanation=item['explanation'], order=idx+1)
                db.session.add(question)
                db.session.flush()
                for opt_text, is_correct in item['options']:
                    db.session.add(Option(question_id=question.id, option_text=opt_text, is_correct=is_correct))

            # 3. Science & Universe Trivia
            quiz3 = Quiz(
                title='Cosmos & Quantum: Science Trivia Challenge',
                description='Explore the wonders of astronomy, physics, and planetary exploration in this quick science quiz.',
                category='Science',
                difficulty='Hard',
                time_limit=6,
                creator_id=demo_user.id
            )
            db.session.add(quiz3)
            db.session.flush()

            q3_items = [
                {
                    'text': 'What is the nearest star system to our Solar System?',
                    'explanation': 'Alpha Centauri (specifically Proxima Centauri) is the closest star system at approximately 4.24 light-years away.',
                    'options': [('Sirius', False), ('Proxima Centauri', True), ('Betelgeuse', False), ('Vega', False)]
                },
                {
                    'text': 'What fundamental force is responsible for holding atomic nuclei together?',
                    'explanation': 'The strong nuclear force (strong interaction) binds protons and neutrons together in atomic nuclei.',
                    'options': [('Electromagnetic force', False), ('Gravitational force', False), ('Strong nuclear force', True), ('Weak nuclear force', False)]
                },
                {
                    'text': 'Which planet in our solar system has the highest surface temperature?',
                    'explanation': 'Venus has a dense greenhouse atmosphere making its surface roughly 465°C (870°F), hotter than Mercury.',
                    'options': [('Mercury', False), ('Venus', True), ('Mars', False), ('Jupiter', False)]
                },
                {
                    'text': 'What is the speed of light in a vacuum approximately in kilometers per second?',
                    'explanation': 'The speed of light in vacuum (c) is precisely 299,792 km/s (approx. 300,000 km/s).',
                    'options': [('150,000 km/s', False), ('300,000 km/s', True), ('1,000,000 km/s', False), ('30,000 km/s', False)]
                }
            ]

            for idx, item in enumerate(q3_items):
                question = Question(quiz_id=quiz3.id, question_text=item['text'], explanation=item['explanation'], order=idx+1)
                db.session.add(question)
                db.session.flush()
                for opt_text, is_correct in item['options']:
                    db.session.add(Option(question_id=question.id, option_text=opt_text, is_correct=is_correct))

            # 4. World Geography & Landmarks
            quiz4 = Quiz(
                title='World Wonders & Geography Quiz',
                description='How well do you know international capitals, continents, oceans, and natural wonders?',
                category='Geography',
                difficulty='Easy',
                time_limit=3,
                creator_id=demo_user.id
            )
            db.session.add(quiz4)
            db.session.flush()

            q4_items = [
                {
                    'text': 'What is the longest river in the world by general consensus?',
                    'explanation': 'The Nile River in Africa is traditionally recognized as the longest river at about 6,650 km.',
                    'options': [('Amazon River', False), ('Nile River', True), ('Yangtze River', False), ('Mississippi River', False)]
                },
                {
                    'text': 'What is the capital city of Australia?',
                    'explanation': 'Canberra is the capital of Australia, chosen as a compromise between Sydney and Melbourne.',
                    'options': [('Sydney', False), ('Melbourne', False), ('Canberra', True), ('Brisbane', False)]
                },
                {
                    'text': 'Which country possesses the largest number of natural islands in the world?',
                    'explanation': 'Sweden has over 267,570 islands, the most of any country in the world.',
                    'options': [('Indonesia', False), ('Philippines', False), ('Sweden', True), ('Canada', False)]
                }
            ]

            for idx, item in enumerate(q4_items):
                question = Question(quiz_id=quiz4.id, question_text=item['text'], explanation=item['explanation'], order=idx+1)
                db.session.add(question)
                db.session.flush()
                for opt_text, is_correct in item['options']:
                    db.session.add(Option(question_id=question.id, option_text=opt_text, is_correct=is_correct))

            db.session.commit()
            print("Database initialized and pre-seeded with sample quizzes!")

# Run database creation
with app.app_context():
    seed_database()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
