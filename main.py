import os
import math
import datetime
import random
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_apscheduler import APScheduler

# ==============================================================================
# [1] APP CONFIGURATION & DATABASE
# ==============================================================================
app = Flask(__name__)
app.secret_key = "MONETA_REPLIT_MASTER_KEY_2026"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///moneta.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
scheduler = APScheduler()

# --- DATABASE MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    region = db.Column(db.String(5), default="CO")
    balance = db.Column(db.Float, default=0.0)
    invested = db.Column(db.Float, default=0.0)
    total_earned = db.Column(db.Float, default=0.0)
    is_admin = db.Column(db.Boolean, default=False)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    username = db.Column(db.String(80))
    type = db.Column(db.String(20)) # DEPOSIT, WITHDRAW, DAILY_PROFIT
    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(50)) 
    proof = db.Column(db.String(200))
    status = db.Column(db.String(20), default="PENDING")
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Investment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    plan_name = db.Column(db.String(50))
    amount = db.Column(db.Float, nullable=False)
    daily_rate = db.Column(db.Float, default=0.05)
    status = db.Column(db.String(20), default="ACTIVE")

# ==============================================================================
# [2] AUTOMATION LOGIC (The "Grandmaster" Heart)
# ==============================================================================
def distribute_daily_profits():
    with app.app_context():
        active_invs = Investment.query.filter_by(status="ACTIVE").all()
        for inv in active_invs:
            profit = inv.amount * inv.daily_rate
            user = User.query.get(inv.user_id)
            if user:
                user.balance += profit
                user.total_earned += profit
                # Create history log
                log = Transaction(user_id=user.id, username=user.username, type="DAILY_PROFIT", 
                                  amount=profit, method="System", status="APPROVED", proof="Auto-Yield")
                db.session.add(log)
        db.session.commit()
        print(f"Profit Cycle Complete: {datetime.datetime.now()}")

# ==============================================================================
# [3] UI STRINGS
# ==============================================================================
COMMON_HEAD = """
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<style>
    body { font-family: sans-serif; background: #080f1e; color: white; padding: 20px; }
    .card { background: #111a2e; padding: 20px; border-radius: 15px; margin-bottom: 10px; border: 1px solid #1a253a; }
    .btn { display: block; width: 100%; padding: 12px; border-radius: 8px; border: none; font-weight: bold; cursor: pointer; text-align: center; }
    .btn-green { background: #00c853; color: white; }
    .input { width: 100%; padding: 12px; margin: 10px 0; background: #1a253a; border: 1px solid #2d3748; color: white; border-radius: 8px; }
</style>
"""

# ==============================================================================
# [4] ROUTES
# ==============================================================================
@app.route('/')
def home():
    if 'user_id' in session: return redirect(url_for('dashboard'))
    return render_template_string(COMMON_HEAD + '<h1>MONETAINVEST</h1><a href="/login" class="btn btn-green">Login</a>')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form.get('username')).first()
        if user and user.password == request.form.get('password'):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            return redirect(url_for('admin_panel' if user.is_admin else 'dashboard'))
        flash('Invalid Credentials', 'error')
    return render_template_string(COMMON_HEAD + '<form method="POST" class="card"><h2>Login</h2><input name="username" class="input" placeholder="User"><input name="password" type="password" class="input" placeholder="Pass"><button class="btn btn-green">Enter</button></form>')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    txs = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    return render_template_string(COMMON_HEAD + f'<div class="card"><h3>Balance: ${user.balance:,.2f}</h3><p>Invested: ${user.invested}</p></div><a href="/invest" class="btn btn-green">Invest Now</a><hr>' + "".join([f"<p>{t.type}: +${t.amount}</p>" for t in txs]))

@app.route('/invest', methods=['GET', 'POST'])
def invest():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    if request.method == 'POST':
        amount_str = request.form.get('amount', '')
        try:
            amt = float(amount_str)
            if not math.isfinite(amt):
                flash('Invalid amount', 'error')
                return redirect(url_for('invest'))
        except (ValueError, TypeError):
            flash('Invalid amount', 'error')
            return redirect(url_for('invest'))
        
        if user.balance >= amt:
            user.balance -= amt
            user.invested += amt
            db.session.add(Investment(user_id=user.id, plan_name="Plan Pro 5%", amount=amt))
            db.session.commit()
            return redirect(url_for('dashboard'))
    return render_template_string(COMMON_HEAD + '<form method="POST" class="card"><h2>Invest (5% Daily)</h2><input name="amount" class="input" type="number"><button class="btn btn-green">Activate</button></form>')

@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'): return "Access Denied"
    pending = Transaction.query.filter_by(status="PENDING").all()
    return render_template_string(COMMON_HEAD + "<h2>Admin</h2>" + "".join([f"<div class='card'>{p.username}: ${p.amount} <a href='/approve/{p.id}'>[Approve]</a></div>" for p in pending]))

@app.route('/approve/<int:tx_id>')
def approve(tx_id):
    tx = Transaction.query.get(tx_id)
    user = User.query.get(tx.user_id)
    user.balance += tx.amount
    tx.status = "APPROVED"
    db.session.commit()
    return redirect(url_for('admin_panel'))

# ==============================================================================
# [5] STARTUP
# ==============================================================================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            db.session.add(User(username="admin", password="password123", is_admin=True))
            db.session.commit()
    
    scheduler.add_job(id='profit_job', func=distribute_daily_profits, trigger='interval', seconds=86400)
    scheduler.init_app(app)
    scheduler.start()
    app.run(host='0.0.0.0', port=5000)
