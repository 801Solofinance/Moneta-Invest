import os
import math
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
import datetime
import random

# ==============================================================================
# [1] APP CONFIGURATION & DATABASE (SQLite for Replit)
# ==============================================================================

app = Flask(__name__)
app.secret_key = "MONETA_REPLIT_MASTER_KEY"

# Database Config - This creates a file named 'moneta.db' in your Replit folder
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///moneta.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- DATABASE MODELS ---

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    region = db.Column(db.String(5), default="CO")
    balance = db.Column(db.Float, default=0.0)
    bonus_locked = db.Column(db.Float, default=100.0)
    vip_level = db.Column(db.Integer, default=0)
    referral_code = db.Column(db.String(20), unique=True)
    is_admin = db.Column(db.Boolean, default=False)
    invested = db.Column(db.Float, default=0.0)
    total_earned = db.Column(db.Float, default=0.0)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    username = db.Column(db.String(80)) # Helper for admin view
    type = db.Column(db.String(20)) # DEPOSIT, WITHDRAW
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
    daily_rate = db.Column(db.Float)
    start_date = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    status = db.Column(db.String(20), default="ACTIVE")

# ==============================================================================
# [2] REGIONAL CONFIGURATION
# ==============================================================================

CRYPTO_WALLET = {
    "network": "USDT (BEP20)",
    "address": "0xa1b498b062bc8fe0fdb6b6633519e7970e5f7eb8"
}

REGIONAL_CONFIG = {
    "CO": {"name": "Colombia", "currency": "COP", "symbol": "$", "show_bank": True, 
           "bank_info": {"bank_name": "Bancolombia", "holder": "Jose Jimenez", "account": "00100007120", "type": "Ahorro"}},
    "PE": {"name": "Peru", "currency": "PEN", "symbol": "S/.", "show_bank": True, 
           "bank_info": {"bank_name": "Plin", "holder": "CASTILLO BLAYDER", "account": "953401571", "type": "Movil"}},
    "DO": {"name": "Dominican Rep.", "currency": "DOP", "symbol": "RD$", "show_bank": False, "bank_info": None},
    "MX": {"name": "Mexico", "currency": "MXN", "symbol": "$", "show_bank": False, "bank_info": None}
}

# ==============================================================================
# [3] ANIMATIONS & STYLES (The "Dominvest" Look)
# ==============================================================================

COMMON_HEAD = """
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css"/>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
    :root { --bg-dark: #080f1e; --card-bg: #111a2e; --green: #00c853; --blue: #2962ff; --text: #fff; --input: #1a253a; --gold: #ffab00; --danger: #ff5252; }
    * { box-sizing: border-box; }
    body { font-family: 'Poppins', sans-serif; background: var(--bg-dark); color: var(--text); margin: 0; padding-bottom: 80px; }
    a { text-decoration: none; color: inherit; }
    
    .slide-in { animation: fadeInUp 0.6s ease-out; }
    .container { padding: 20px; max-width: 500px; margin: 0 auto; }
    
    .btn { display: block; width: 100%; padding: 14px; border-radius: 12px; border: none; font-weight: 600; cursor: pointer; text-align: center; font-size: 1rem; transition: transform 0.1s; }
    .btn:active { transform: scale(0.98); }
    .btn-green { background: var(--green); color: white; box-shadow: 0 4px 15px rgba(0,200,83,0.3); }
    .btn-blue { background: var(--blue); color: white; }
    .btn-danger { background: var(--danger); color: white; }
    
    .card { background: var(--card-bg); padding: 20px; border-radius: 16px; margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.05); }
    .balance-card { background: linear-gradient(135deg, #2962ff 0%, #1565c0 100%); border-radius: 20px; padding: 25px; box-shadow: 0 8px 20px rgba(41, 98, 255, 0.3); text-align: center; }

    .header { padding: 15px 20px; display: flex; justify-content: space-between; align-items: center; background: var(--bg-dark); position: sticky; top: 0; z-index: 50; border-bottom: 1px solid #1a253a; }
    .bottom-nav { position: fixed; bottom: 0; left: 0; width: 100%; background: #0b1221; display: flex; justify-content: space-around; padding: 12px 0; border-top: 1px solid #2d3748; z-index: 100; }
    .nav-item { display: flex; flex-direction: column; align-items: center; color: #a0aec0; font-size: 0.75rem; }
    .nav-item.active { color: var(--green); transform: translateY(-2px); }
    
    .input { width: 100%; padding: 16px; background: var(--input); border: 1px solid #2d3748; border-radius: 10px; color: white; margin-bottom: 15px; }
    
    /* ADMIN BADGES */
    .badge { padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 0.7rem; }
    .badge-pending { background: #ffab00; color: black; }
    .badge-approved { background: #00c853; color: white; }
    .badge-rejected { background: #ff5252; color: white; }
</style>
"""

FLASH_JS = """
{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    <script>
      document.addEventListener('DOMContentLoaded', function() {
        {% for category, message in messages %}
          Swal.fire({ 
            icon: '{{ category }}', 
            title: '{{ message }}', 
            background: '#111a2e', 
            color: '#fff', 
            confirmButtonColor: '#00c853',
            showConfirmButton: false,
            timer: 2000
          });
        {% endfor %}
      });
    </script>
  {% endif %}
{% endwith %}
"""

# ==============================================================================
# [4] HTML TEMPLATES (UI Pages)
# ==============================================================================

LOGIN_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="container slide-in" style="padding-top: 50px;">
        <div style="text-align: center; margin-bottom: 20px;">
            <h1 style="color: var(--green); margin:0;">MONETA</h1>
            <p style="color: #888;">Plataforma de Inversión</p>
        </div>
        <div class="card">
            <h2 style="text-align: center;">Iniciar Sesión</h2>
            <form method="POST">
                <input type="text" name="username" class="input" placeholder="Usuario" required>
                <input type="password" name="password" class="input" placeholder="Contraseña" required>
                <button type="submit" class="btn btn-green">Entrar</button>
            </form>
        </div>
        <div style="text-align: center; margin-top: 15px;">
            <a href="/register" style="color: var(--green);">Crear Cuenta Nueva</a>
        </div>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

REGISTER_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="container slide-in" style="padding-top: 30px;">
        <div style="text-align: center; margin-bottom: 20px;"><h2 style="color: var(--green);">Registro</h2></div>
        <form method="POST">
            <input type="text" name="username" class="input" placeholder="Nombre de Usuario" required>
            <input type="text" name="phone" class="input" placeholder="Teléfono" required>
            <select name="region" class="input">
                <option value="CO">Colombia (COP)</option>
                <option value="PE">Perú (PEN)</option>
                <option value="DO">Rep. Dominicana (DOP)</option>
                <option value="MX">México (MXN)</option>
            </select>
            <input type="password" name="password" class="input" placeholder="Contraseña" required>
            <input type="text" name="referral" class="input" placeholder="Código de Referido (Opcional)">
            <button type="submit" class="btn btn-green">Registrarse</button>
        </form>
        <div style="text-align: center; margin-top: 15px;"><a href="/" style="color: var(--green);">¿Ya tienes cuenta? Entrar</a></div>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header slide-in">
        <span style="font-weight: bold; color: var(--green);">MONETA</span>
        <div>🔔 <a href="/logout">➡️</a></div>
    </div>
    <div class="container slide-in">
        <div class="balance-card animate__animated animate__pulse">
            <div style="opacity: 0.8;">Saldo Total</div>
            <div style="font-size: 2.5rem; font-weight: bold; margin: 10px 0;">
                {{ region.symbol }} {{ "%.2f"|format(user.balance) }}
            </div>
            <div style="font-size: 0.8rem;">Ganancias diarias automáticas</div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 20px 0;">
            <a href="/deposit" class="btn btn-green">➕ Recargar</a>
            <a href="/withdraw" class="btn btn-blue">➖ Retirar</a>
        </div>

        <div class="card">
            <div style="display: flex; justify-content: space-between; padding-bottom: 10px; margin-bottom: 10px; border-bottom: 1px solid #2d3748;">
                <span>Invertido</span><span style="font-weight: bold;">{{ region.symbol }} {{ user.invested }}</span>
            </div>
            <div style="display: flex; justify-content: space-between;">
                <span>Total Ganado</span><span style="color: var(--green); font-weight: bold;">{{ region.symbol }} {{ user.total_earned }}</span>
            </div>
        </div>
        
        <h4 style="margin-bottom: 10px;">Historial Reciente</h4>
        {% if transactions %}
            {% for tx in transactions %}
            <div class="card" style="padding: 10px; margin-bottom: 5px;">
                <div style="display: flex; justify-content: space-between;">
                    <span style="font-size: 0.8rem;">{{ tx.type }} ({{ tx.method }})</span>
                    <span class="badge badge-{{ tx.status.lower() }}">{{ tx.status }}</span>
                </div>
                <div style="font-weight: bold; text-align: right;">{{ region.symbol }} {{ tx.amount }}</div>
            </div>
            {% endfor %}
        {% else %}
            <p style="text-align: center; color: #666;">Sin movimientos recientes.</p>
        {% endif %}
    </div>
    <div class="bottom-nav">
        <a href="/dashboard" class="nav-item active"><div style="font-size:1.4rem;">🏠</div><div>Inicio</div></a>
        <a href="/deposit" class="nav-item"><div style="font-size:1.4rem;">➕</div><div>Recargar</div></a>
        <a href="/withdraw" class="nav-item"><div style="font-size:1.4rem;">➖</div><div>Retirar</div></a>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

DEPOSIT_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header">
        <a href="/dashboard">⬅️ Volver</a><span style="font-weight: bold;">RECARGAR</span><span></span>
    </div>
    <div class="container slide-in">
        {% if region.show_bank %}
        <div class="card animate__animated animate__fadeIn">
            <h3 style="color: var(--green); margin-top: 0;">🏦 Transferencia Bancaria</h3>
            <div style="border-bottom: 1px solid #2d3748; padding-bottom: 10px; margin-bottom: 10px;">
                <small style="color:#aaa;">Banco/App</small><div style="font-weight: bold;">{{ region.bank_info.bank_name }}</div>
            </div>
            <div style="border-bottom: 1px solid #2d3748; padding-bottom: 10px; margin-bottom: 10px;">
                <small style="color:#aaa;">Titular</small><div style="font-weight: bold;">{{ region.bank_info.holder }}</div>
            </div>
            <div>
                <small style="color:#aaa;">Cuenta / Número</small><div style="font-weight: bold; font-size: 1.2rem;">{{ region.bank_info.account }}</div>
            </div>
        </div>
        {% endif %}

        <div class="card animate__animated animate__fadeIn">
            <h3 style="color: var(--green); margin-top: 0;">🪙 USDT (Global)</h3>
            <div style="background: #0d1626; padding: 10px; border-radius: 8px; font-family: monospace; word-break: break-all; border: 1px solid #2d3748;">
                {{ crypto.address }}
            </div>
            <small style="color: var(--danger);">Red: BEP20 (BNB Smart Chain)</small>
        </div>

        <form method="POST" class="card" onsubmit="return confirmDeposit()">
            <h3>Reportar Pago</h3>
            <label>Monto ({{ region.symbol }})</label>
            <input type="number" name="amount" class="input" placeholder="0.00" required>
            
            <label>Método utilizado</label>
            <select name="method" class="input">
                {% if region.show_bank %}
                <option value="{{ region.bank_info.bank_name }}">Banco Local</option>
                {% endif %}
                <option value="USDT">Criptomoneda (USDT)</option>
            </select>
            <input type="text" name="proof" class="input" placeholder="ID de Transacción / Comprobante" required>
            <button type="submit" class="btn btn-green">Confirmar Recarga</button>
        </form>
    </div>
    <script>
        function confirmDeposit() {
            Swal.fire({ title: 'Procesando...', text: 'Enviando solicitud al Admin...', icon: 'info', showConfirmButton: false });
            return true;
        }
    </script>
    """ + FLASH_JS + """
</body></html>
"""

ADMIN_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header">
        <span style="color: #ff5252; font-weight: bold;">ADMIN PANEL</span><a href="/logout">Salir</a>
    </div>
    <div class="container slide-in">
        <div class="card text-center" style="border: 1px solid #ff5252;">
            <div style="font-size: 2rem;">👑</div>
            <div>MODO ADMINISTRADOR (SQLite)</div>
        </div>
        
        <h3>Solicitudes Pendientes</h3>
        {% if transactions %}
            {% for tx in transactions %}
            <div class="card animate__animated animate__fadeIn">
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: var(--green); font-weight: bold;">{{ tx.username }}</span>
                    <span class="badge badge-pending">PENDIENTE</span>
                </div>
                <div style="margin: 10px 0;">
                    <div style="font-size: 1.2rem; font-weight: bold;">{{ tx.amount }}</div>
                    <div style="font-size: 0.8rem; color: #aaa;">Método: {{ tx.method }}</div>
                    <div style="font-size: 0.8rem; color: #aaa;">Prueba: {{ tx.proof }}</div>
                </div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <form action="/admin/action/{{ tx.id }}/approve" method="POST">
                        <button class="btn btn-green" style="padding: 8px;">Aprobar ✅</button>
                    </form>
                    <form action="/admin/action/{{ tx.id }}/reject" method="POST">
                        <button class="btn btn-danger" style="padding: 8px;">Rechazar ❌</button>
                    </form>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="card text-center"><p>No hay solicitudes pendientes.</p></div>
        {% endif %}
    </div>
    """ + FLASH_JS + """
</body></html>
"""

# ==============================================================================
# [5] ROUTES & LOGIC
# ==============================================================================

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.password == password:
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            if user.is_admin: return redirect(url_for('admin_panel'))
            return redirect(url_for('dashboard'))
        
        flash('Datos incorrectos', 'error')
    return render_template_string(LOGIN_HTML)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        if User.query.filter_by(username=username).first():
            flash('Usuario ya existe', 'error')
            return redirect(url_for('register'))
            
        new_user = User(
            username=username,
            password=request.form.get('password'),
            phone=request.form.get('phone'),
            region=request.form.get('region'),
            referral_code=f"REF{random.randint(10000,99999)}"
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Cuenta creada. Inicia sesión.', 'success')
        return redirect(url_for('login'))
    return render_template_string(REGISTER_HTML)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    if not user: return redirect(url_for('logout'))
    
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).limit(5).all()
    
    return render_template_string(DASHBOARD_HTML, user=user, region=region_data, transactions=transactions)

@app.route('/deposit', methods=['GET', 'POST'])
def deposit():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        amount_str = request.form.get('amount', '')
        try:
            amount = float(amount_str)
            if not math.isfinite(amount):
                flash('Monto inválido.', 'error')
                return redirect(url_for('deposit'))
        except (ValueError, TypeError):
            flash('Monto inválido.', 'error')
            return redirect(url_for('deposit'))
        tx = Transaction(
            user_id=user.id,
            username=user.username,
            type="DEPOSIT",
            amount=amount,
            method=request.form.get('method'),
            proof=request.form.get('proof'),
            status="PENDING"
        )
        db.session.add(tx)
        db.session.commit()
        flash('Solicitud enviada al Admin.', 'success')
        return redirect(url_for('dashboard'))
        
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])
    return render_template_string(DEPOSIT_HTML, region=region_data, crypto=CRYPTO_WALLET)

@app.route('/withdraw')
def withdraw():
    flash('Módulo en mantenimiento.', 'info')
    return redirect(url_for('dashboard'))

def process_daily_profits():
    active_investments = Investment.query.filter_by(status="ACTIVE").all()
    for inv in active_investments:
        profit = inv.amount * inv.daily_rate
        user = User.query.get(inv.user_id)
        user.balance += profit
        user.total_earned += profit
    db.session.commit()
    print("Daily profits processed for all users.")

@app.route('/invest', methods=['GET', 'POST'])
def invest():
    if 'user_id' not in session: return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])

    if request.method == 'POST':
        amount_str = request.form.get('amount', '')
        try:
            amount = float(amount_str)
            if not math.isfinite(amount):
                flash('Monto no válido', 'error')
                return redirect(url_for('invest'))
        except (ValueError, TypeError):
            flash('Monto no válido', 'error')
            return redirect(url_for('invest'))
        
        if user.balance >= amount and amount >= 10:
            user.balance -= amount
            user.invested += amount
            
            new_inv = Investment(
                user_id=user.id,
                plan_name="Plan Pro 5%",
                amount=amount,
                daily_rate=0.05
            )
            db.session.add(new_inv)
            db.session.commit()
            flash(f'¡Inversión de {amount} exitosa!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Saldo insuficiente (Mínimo 10)', 'error')
            
    return render_template_string(INVEST_HTML, user=user, region=region_data)

# --- ADMIN ROUTES ---

@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'): return redirect(url_for('login'))
    transactions = Transaction.query.filter_by(status="PENDING").all()
    return render_template_string(ADMIN_HTML, transactions=transactions)

@app.route('/admin/action/<int:tx_id>/<action>', methods=['POST'])
def admin_action(tx_id, action):
    if not session.get('is_admin'): return "Denied"
    
    tx = Transaction.query.get(tx_id)
    if not tx: return "Tx Not Found"
    
    user = User.query.get(tx.user_id)
    
    if action == 'approve':
        tx.statu
