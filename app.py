import os
import json
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, redirect, url_for,
                   request, session as flask_session, flash)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from questions import get_questions_for_topic, check_answer, TOPICS

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'learnstar-dev-change-in-prod')

# ── Database ──────────────────────────────────────────────────────────────
database_url = os.environ.get('DATABASE_URL', 'sqlite:///learnstar.db')
if database_url.startswith('postgres://'):          # Render uses postgres://, SQLAlchemy needs postgresql://
    database_url = database_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ── Models ────────────────────────────────────────────────────────────────

class User(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    username     = db.Column(db.String(50), unique=True, nullable=False)
    display_name = db.Column(db.String(50), nullable=False)
    password_hash= db.Column(db.String(256), nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    sessions     = db.relationship('LearningSession', backref='user', lazy=True)
    used_qs      = db.relationship('UsedQuestion', backref='user', lazy=True)


class LearningSession(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    topic      = db.Column(db.String(50), nullable=False)
    subject    = db.Column(db.String(20), nullable=False)
    score      = db.Column(db.Integer, default=0)
    total      = db.Column(db.Integer, default=10)
    completed  = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    questions  = db.relationship('SessionQuestion', backref='session', lazy=True,
                                 order_by='SessionQuestion.position')


class SessionQuestion(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    session_id    = db.Column(db.Integer, db.ForeignKey('learning_session.id'), nullable=False)
    position      = db.Column(db.Integer, nullable=False)
    question_id   = db.Column(db.String(120), nullable=False)
    question_data = db.Column(db.Text, nullable=False)   # full JSON blob
    user_answer   = db.Column(db.String(500))
    is_correct    = db.Column(db.Boolean)
    hint_used     = db.Column(db.Boolean, default=False)


class UsedQuestion(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_id = db.Column(db.String(120), nullable=False)

# ── Auth decorators ───────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if 'user_id' not in flask_session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapped

def admin_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not flask_session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return wrapped

# ── Student routes ────────────────────────────────────────────────────────

@app.route('/')
def index():
    return redirect(url_for('dashboard') if 'user_id' in flask_session else url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in flask_session:
        return redirect(url_for('dashboard'))
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            flask_session['user_id']      = user.id
            flask_session['display_name'] = user.display_name
            return redirect(url_for('dashboard'))
        error = 'Wrong name or password — try again!'
    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in flask_session:
        return redirect(url_for('dashboard'))
    error = None
    if request.method == 'POST':
        username  = request.form.get('username', '').strip()
        password  = request.form.get('password', '')
        password2 = request.form.get('password2', '')
        if len(username) < 2:
            error = 'Your name must be at least 2 characters!'
        elif len(password) < 4:
            error = 'Password must be at least 4 characters!'
        elif password != password2:
            error = "Passwords don't match — check and try again!"
        elif User.query.filter_by(username=username.lower()).first():
            error = 'That name is already taken! Try a different one.'
        else:
            user = User(username=username.lower(), display_name=username,
                        password_hash=generate_password_hash(password))
            db.session.add(user)
            db.session.commit()
            flask_session['user_id']      = user.id
            flask_session['display_name'] = user.display_name
            return redirect(url_for('dashboard'))
    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    flask_session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(flask_session['user_id'])
    sessions = (LearningSession.query
                .filter_by(user_id=user.id, completed=True)
                .order_by(LearningSession.created_at.desc())
                .all())

    total_correct   = sum(s.score for s in sessions)
    total_attempted = sum(s.total  for s in sessions)
    avg_score = round(total_correct / total_attempted * 100) if total_attempted else 0

    # Per-topic stats for "weak topic" highlights
    topic_stats = {}
    for s in sessions:
        t = topic_stats.setdefault(s.topic, {'correct': 0, 'total': 0})
        t['correct'] += s.score
        t['total']   += s.total
    for t in topic_stats.values():
        t['pct'] = round(t['correct'] / t['total'] * 100) if t['total'] else 0

    return render_template('dashboard.html',
        user=user, sessions=sessions[:8],
        total_sessions=len(sessions),
        total_correct=total_correct,
        avg_score=avg_score,
        topic_stats=topic_stats,
        topics=TOPICS,
    )


@app.route('/session/start', methods=['POST'])
@login_required
def start_session():
    topic   = request.form.get('topic', '').strip()
    user_id = flask_session['user_id']

    used_ids = {uq.question_id for uq in UsedQuestion.query.filter_by(user_id=user_id).all()}
    questions = get_questions_for_topic(topic, used_ids)
    if not questions:
        flash('Could not generate questions for that topic.')
        return redirect(url_for('dashboard'))

    subject = questions[0]['subject']
    sess = LearningSession(user_id=user_id, topic=topic, subject=subject)
    db.session.add(sess)
    db.session.flush()

    for i, q in enumerate(questions, start=1):
        db.session.add(SessionQuestion(
            session_id    = sess.id,
            position      = i,
            question_id   = q['id'],
            question_data = json.dumps(q),
        ))

    db.session.commit()
    return redirect(url_for('session_page', session_id=sess.id))


@app.route('/session/<int:session_id>')
@login_required
def session_page(session_id):
    sess = LearningSession.query.get_or_404(session_id)
    if sess.user_id != flask_session['user_id']:
        return redirect(url_for('dashboard'))
    if sess.completed:
        return redirect(url_for('results', session_id=session_id))
    questions = []
    for sq in sess.questions:
        q = json.loads(sq.question_data)
        q['position'] = sq.position
        questions.append(q)
    return render_template('session.html', session=sess, questions=questions)


@app.route('/session/<int:session_id>/submit', methods=['POST'])
@login_required
def submit_session(session_id):
    sess = LearningSession.query.get_or_404(session_id)
    if sess.user_id != flask_session['user_id'] or sess.completed:
        return redirect(url_for('dashboard'))

    user_id = flask_session['user_id']
    score   = 0

    for sq in sess.questions:
        q           = json.loads(sq.question_data)
        user_answer = request.form.get(f'answer_{sq.position}', '').strip()
        sq.user_answer = user_answer
        sq.hint_used   = (request.form.get(f'hint_used_{sq.position}') == '1')
        sq.is_correct  = check_answer(q, user_answer)
        if sq.is_correct:
            score += 1
        # Record as used
        exists = UsedQuestion.query.filter_by(user_id=user_id,
                                              question_id=sq.question_id).first()
        if not exists:
            db.session.add(UsedQuestion(user_id=user_id, question_id=sq.question_id))

    sess.score     = score
    sess.completed = True
    db.session.commit()
    return redirect(url_for('results', session_id=session_id))


@app.route('/session/<int:session_id>/results')
@login_required
def results(session_id):
    sess = LearningSession.query.get_or_404(session_id)
    if sess.user_id != flask_session['user_id']:
        return redirect(url_for('dashboard'))

    questions = []
    for sq in sess.questions:
        q = json.loads(sq.question_data)
        q['position']    = sq.position
        q['user_answer'] = sq.user_answer
        q['is_correct']  = sq.is_correct
        q['hint_used']   = sq.hint_used
        questions.append(q)

    pct = round(sess.score / sess.total * 100)
    return render_template('results.html', session=sess, questions=questions, pct=pct)


# ── Admin routes ──────────────────────────────────────────────────────────

@app.route('/admin', methods=['GET', 'POST'])
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if flask_session.get('admin_logged_in'):
        return redirect(url_for('admin_dashboard'))
    error = None
    if request.method == 'POST':
        pwd = request.form.get('password', '')
        admin_pwd = os.environ.get('ADMIN_PASSWORD', 'learnstar-admin')
        if pwd == admin_pwd:
            flask_session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        error = 'Wrong password!'
    return render_template('admin/login.html', error=error)


@app.route('/admin/logout')
def admin_logout():
    flask_session.pop('admin_logged_in', None)
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    users = User.query.order_by(User.created_at.desc()).all()
    rows  = []
    for u in users:
        completed = [s for s in u.sessions if s.completed]
        tc   = sum(s.score for s in completed)
        ta   = sum(s.total for s in completed)
        avg  = round(tc / ta * 100) if ta else 0
        last = max((s.created_at for s in completed), default=None)
        rows.append(dict(user=u, sessions=len(completed),
                         total_correct=tc, avg=avg, last_active=last))

    total_students  = len(users)
    total_sessions  = sum(r['sessions'] for r in rows)
    overall_correct = sum(r['total_correct'] for r in rows)
    overall_q       = sum(sum(s.total for s in u.sessions if s.completed) for u in users)
    overall_avg     = round(overall_correct / overall_q * 100) if overall_q else 0

    return render_template('admin/dashboard.html',
        rows=rows,
        total_students=total_students,
        total_sessions=total_sessions,
        overall_avg=overall_avg,
    )


@app.route('/admin/student/<int:student_id>')
@admin_required
def admin_student(student_id):
    student  = User.query.get_or_404(student_id)
    sessions = (LearningSession.query
                .filter_by(user_id=student_id, completed=True)
                .order_by(LearningSession.created_at)
                .all())

    # ── Topic breakdown with per-topic trend ──────────────────────────────
    topic_sessions_map = {}
    for s in sessions:
        topic_sessions_map.setdefault(s.topic, []).append(s)

    topic_stats = {}
    for topic, tsessions in topic_sessions_map.items():
        correct  = sum(s.score for s in tsessions)
        total    = sum(s.total for s in tsessions)
        pct      = round(correct / total * 100) if total else 0
        # trend: difference between first and most recent session for this topic
        if len(tsessions) >= 2:
            first_pct = round(tsessions[0].score / tsessions[0].total * 100)
            last_pct  = round(tsessions[-1].score / tsessions[-1].total * 100)
            t_trend   = last_pct - first_pct
        else:
            t_trend = None
        topic_stats[topic] = {
            'correct': correct, 'total': total,
            'sessions': len(tsessions), 'pct': pct, 'trend': t_trend,
        }

    # ── Overall trend: first half vs second half of all sessions ──────────
    if len(sessions) >= 4:
        mid         = len(sessions) // 2
        first_half  = sessions[:mid]
        second_half = sessions[mid:]
        avg_first   = round(sum(s.score / s.total for s in first_half)  / len(first_half)  * 100)
        avg_second  = round(sum(s.score / s.total for s in second_half) / len(second_half) * 100)
        trend_delta = avg_second - avg_first
        if trend_delta >= 5:
            trend = 'improving'
        elif trend_delta <= -5:
            trend = 'declining'
        else:
            trend = 'stable'
    else:
        trend = 'new'
        trend_delta = 0
        avg_first = avg_second = 0

    # ── Hint usage stats ──────────────────────────────────────────────────
    all_sqs      = [sq for s in sessions for sq in s.questions]
    hint_qs      = [sq for sq in all_sqs if sq.hint_used]
    no_hint_qs   = [sq for sq in all_sqs if not sq.hint_used]
    hint_count   = len(hint_qs)
    hint_rate    = round(hint_count / len(all_sqs) * 100) if all_sqs else 0
    hint_acc     = round(sum(1 for sq in hint_qs    if sq.is_correct) / hint_count          * 100) if hint_count       else 0
    no_hint_acc  = round(sum(1 for sq in no_hint_qs if sq.is_correct) / len(no_hint_qs) * 100) if no_hint_qs else 0

    # ── Insights ──────────────────────────────────────────────────────────
    insights = []
    if trend == 'improving':
        insights.append({'type': 'positive',
            'text': 'Scores are improving — up {}% on average comparing recent sessions to earlier ones.'.format(abs(trend_delta))})
    elif trend == 'declining':
        insights.append({'type': 'warning',
            'text': 'Scores have dropped by {}% on average — may benefit from extra support or review.'.format(abs(trend_delta))})
    elif trend == 'stable':
        insights.append({'type': 'neutral',
            'text': 'Scores are consistent — performing at a steady level across sessions.'})

    weak_topics   = [t for t, s in topic_stats.items() if s['pct'] < 60]
    strong_topics = [t for t, s in topic_stats.items() if s['pct'] >= 80]

    if weak_topics:
        insights.append({'type': 'warning',
            'text': 'Struggling with: {}. These topics score below 60%.'.format(', '.join(weak_topics))})
    if strong_topics:
        insights.append({'type': 'positive',
            'text': 'Performing well in: {}.'.format(', '.join(strong_topics))})

    # Most improved topic (needs >= 2 sessions and >= 10% improvement)
    most_improved     = None
    best_improvement  = 9   # threshold
    for topic, s in topic_stats.items():
        if s['trend'] is not None and s['trend'] > best_improvement:
            best_improvement = s['trend']
            most_improved    = topic
    if most_improved:
        insights.append({'type': 'positive',
            'text': '{} shows the most improvement — up {}% from first to most recent session.'.format(
                most_improved, best_improvement)})

    if hint_count > 0:
        if hint_acc >= no_hint_acc:
            insights.append({'type': 'neutral',
                'text': 'Hints are helping — {}% accuracy when using a hint vs {}% without.'.format(hint_acc, no_hint_acc)})
        else:
            insights.append({'type': 'neutral',
                'text': 'Uses hints on {}% of questions but accuracy is similar with or without ({}% vs {}%).'.format(
                    hint_rate, hint_acc, no_hint_acc)})

    # ── Chart data (up to last 30 sessions) ───────────────────────────────
    chart_sess   = sessions[-30:]
    chart_labels = [s.created_at.strftime('%-d %b') for s in chart_sess]
    chart_scores = [round(s.score / s.total * 100)   for s in chart_sess]
    chart_topics = [s.topic                           for s in chart_sess]

    # ── ALL sessions with full Q&A detail (most recent first) ────────────
    session_details = []
    for s in sessions[::-1]:
        qs = []
        for sq in s.questions:
            q = json.loads(sq.question_data)
            qs.append(dict(
                text          = q.get('text', ''),
                user_answer   = sq.user_answer,
                correct_answer= q['answer'],
                is_correct    = sq.is_correct,
                hint_used     = sq.hint_used,
                feedback      = q['feedback_incorrect'] if not sq.is_correct else q['feedback_correct'],
            ))
        session_details.append(dict(session=s, questions=qs))

    total_correct   = sum(s.score for s in sessions)
    total_attempted = sum(s.total  for s in sessions)
    avg_score = round(total_correct / total_attempted * 100) if total_attempted else 0

    return render_template('admin/student.html',
        student=student, sessions=sessions,
        topic_stats=topic_stats,
        trend=trend, trend_delta=trend_delta,
        insights=insights,
        hint_count=hint_count, hint_rate=hint_rate,
        hint_acc=hint_acc, no_hint_acc=no_hint_acc,
        chart_labels=json.dumps(chart_labels),
        chart_scores=json.dumps(chart_scores),
        chart_topics=json.dumps(chart_topics),
        session_details=session_details,
        total_sessions=len(sessions),
        total_correct=total_correct,
        avg_score=avg_score,
    )

# ── Boot ──────────────────────────────────────────────────────────────────
# Must be after all model definitions so create_all() sees every table

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
