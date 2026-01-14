import os
import math
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import random

app = Flask(__name__)
app.secret_key = "MONETA_GRANDMASTER_KEY_2026"

# Database Configuration
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'moneta.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==============================================================================
# [1] DATABASE MODELS
# ==============================================================================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), unique=True, nullable=True)
    password = db.Column(db.String(120), nullable=False)
    region = db.Column(db.String(5), default="CO")
    balance = db.Column(db.Float, default=0.0)
    invested = db.Column(db.Float, default=0.0)
    total_earned = db.Column(db.Float, default=0.0)
    bonus_locked = db.Column(db.Float, default=100.0)
    referral_code = db.Column(db.String(20), unique=True)
    is_admin = db.Column(db.Boolean, default=False)
    transactions = db.relationship('Transaction', backref='user', lazy=True)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(20))  # DEPOSIT, WITHDRAW
    amount = db.Column(db.Float)
    method = db.Column(db.String(50))
    proof = db.Column(db.String(200))
    status = db.Column(db.String(20), default='PENDING')
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)

# ==============================================================================
# [2] CONFIGURATION & DATA (Derived from PDFs & Images)
# ==============================================================================

# Bank Details from Image 11106.jpg
BANK_DETAILS = {
    "name": "Banreservas",
    "holder": "Francisco de la Cruz",
    "account": "4261832617"
}

# USDT Wallet
CRYPTO_WALLET = {
    "network": "BEP20 (BSC)",
    "address": "0x742d35Cc6634C0532925a3b844Bc9e7595f2bD45"
}

# Withdrawal Logic from MonetaInvest.pdf (Page 4)
def get_daily_fee():
    day = datetime.datetime.now().weekday()  # 0=Mon, 6=Sun
    # Mon=18%, Tue=16%, Wed=14%, Thu=12%, Fri=10%, Sat=5%, Sun=Closed
    fees = {0: 18, 1: 16, 2: 14, 3: 12, 4: 10, 5: 5, 6: 0}
    return fees.get(day, 0)

# Investment Plans from PDF
INVESTMENT_PLANS = [
    {"id": 1, "capital": 10.50, "daily": 0.26, "monthly": 7.88, "total": 31.50},
    {"id": 2, "capital": 17.50, "daily": 0.44, "monthly": 13.13, "total": 52.50},
    {"id": 3, "capital": 35.00, "daily": 0.88, "monthly": 26.25, "total": 105.00},
    {"id": 4, "capital": 70.00, "daily": 1.75, "monthly": 52.50, "total": 210.00},
    {"id": 5, "capital": 105.00, "daily": 2.63, "monthly": 78.75, "total": 315.00},
    {"id": 6, "capital": 140.00, "daily": 3.50, "monthly": 105.00, "total": 420.00},
    {"id": 7, "capital": 175.00, "daily": 4.38, "monthly": 131.25, "total": 525.00},
    {"id": 8, "capital": 350.00, "daily": 8.75, "monthly": 262.50, "total": 1050.00},
    {"id": 9, "capital": 1050.00, "daily": 26.25, "monthly": 787.50, "total": 3150.00},
    {"id": 10, "capital": 1750.00, "daily": 43.75, "monthly": 1312.50, "total": 5250.00},
    {"id": 11, "capital": 3500.00, "daily": 87.50, "monthly": 2625.00, "total": 10500.00},
]

# ==============================================================================
# [3] CSS THEME (The "Dominvest" Dark Navy Look)
# ==============================================================================

CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
    
    :root {
        --bg-dark: #080f1e;
        --card-bg: #111a2e;
        --primary-green: #00c853;
        --primary-blue: #2962ff;
        --text-white: #ffffff;
        --text-gray: #a0aec0;
        --input-bg: #1a253a;
        --gold: #ffab00;
        --danger: #ff5252;
    }

    * { box-sizing: border-box; }
    body { font-family: 'Poppins', sans-serif; background: var(--bg-dark); color: var(--text-white); margin: 0; padding-bottom: 80px; }
    a { text-decoration: none; color: inherit; }
    
    .container { padding: 20px; max-width: 500px; margin: 0 auto; }
    .text-center { text-align: center; }
    .text-green { color: var(--primary-green); }
    .text-gold { color: var(--gold); }
    .text-muted { color: var(--text-gray); font-size: 0.9rem; }
    .flex { display: flex; align-items: center; justify-content: space-between; }
    .mt-2 { margin-top: 15px; }
    .mb-2 { margin-bottom: 15px; }
    
    .btn { display: block; width: 100%; padding: 14px; border-radius: 12px; border: none; font-weight: 600; cursor: pointer; font-size: 1rem; text-align: center; transition: 0.2s; }
    .btn-green { background: var(--primary-green); color: white; box-shadow: 0 4px 12px rgba(0, 200, 83, 0.3); }
    .btn-green:hover { transform: translateY(-2px); }
    .btn-outline { background: transparent; border: 1px solid var(--primary-green); color: var(--primary-green); }
    .btn-danger { background: var(--danger); color: white; }
    
    .form-group { margin-bottom: 15px; text-align: left; }
    .label { display: block; margin-bottom: 8px; color: var(--text-gray); font-size: 0.9rem; }
    .input { width: 100%; padding: 16px; background: var(--input-bg); border: 1px solid #2d3748; border-radius: 10px; color: white; font-size: 1rem; }
    .input:focus { outline: none; border-color: var(--primary-green); }

    .card { background: var(--card-bg); padding: 20px; border-radius: 16px; margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.05); }
    .balance-card { background: linear-gradient(135deg, #2962ff 0%, #1565c0 100%); border-radius: 20px; padding: 25px; box-shadow: 0 8px 20px rgba(41, 98, 255, 0.3); text-align: center; color: white; }

    .header { padding: 15px 20px; display: flex; justify-content: space-between; align-items: center; background: var(--bg-dark); position: sticky; top: 0; z-index: 50; }
    .bottom-nav { position: fixed; bottom: 0; left: 0; width: 100%; background: #0b1221; display: flex; justify-content: space-around; padding: 12px 0; border-top: 1px solid #2d3748; z-index: 100; }
    .nav-item { display: flex; flex-direction: column; align-items: center; color: var(--text-gray); font-size: 0.75rem; }
    .nav-item.active { color: var(--primary-green); }
    .nav-icon { font-size: 1.4rem; margin-bottom: 4px; }

    .sidebar { position: fixed; top: 0; left: -100%; width: 280px; height: 100%; background: #0b1221; z-index: 200; transition: 0.3s; padding: 20px; border-right: 1px solid #2d3748; }
    .sidebar.open { left: 0; }
    .sidebar-link { display: flex; align-items: center; padding: 15px; color: var(--text-gray); border-radius: 10px; margin-bottom: 5px; }
    .sidebar-link:hover { background: rgba(255,255,255,0.05); color: white; }
    .overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.7); z-index: 150; display: none; }
    .overlay.show { display: block; }

    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; }
    
    .action-btn { background: var(--input-bg); padding: 15px; border-radius: 12px; display: flex; align-items: center; justify-content: space-between; color: white; border: 1px solid #2d3748; }
    .action-btn.green { background: var(--primary-green); border: none; }
    .action-btn.blue { background: var(--primary-blue); border: none; }
    
    .tab-group { background: var(--input-bg); padding: 5px; border-radius: 12px; display: flex; margin-bottom: 20px; }
    .tab { flex: 1; text-align: center; padding: 10px; border-radius: 8px; font-size: 0.9rem; color: var(--text-gray); cursor: pointer; }
    .tab.active { background: var(--primary-green); color: white; font-weight: 600; }

    .flash-success { background: rgba(0, 200, 83, 0.2); border: 1px solid var(--primary-green); color: var(--primary-green); padding: 12px; border-radius: 8px; margin-bottom: 15px; text-align: center; }
    .flash-error { background: rgba(255, 82, 82, 0.2); border: 1px solid var(--danger); color: var(--danger); padding: 12px; border-radius: 8px; margin-bottom: 15px; text-align: center; }
    .flash-info { background: rgba(41, 98, 255, 0.2); border: 1px solid var(--primary-blue); color: #64b5f6; padding: 12px; border-radius: 8px; margin-bottom: 15px; text-align: center; }

    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 12px; text-align: left; border-bottom: 1px solid #2d3748; }
    th { color: var(--text-gray); font-weight: 500; }
    .status-pending { color: var(--gold); }
    .status-approved { color: var(--primary-green); }
    .status-rejected { color: var(--danger); }
</style>
<script>
    function toggleSidebar() {
        document.getElementById('sidebar').classList.toggle('open');
        document.getElementById('overlay').classList.toggle('show');
    }
</script>
"""

FLASH_MESSAGES = """
{% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
        {% for category, message in messages %}
            <div class="flash-{{ category }}">{{ message }}</div>
        {% endfor %}
    {% endif %}
{% endwith %}
"""

# ==============================================================================
# [4] HTML PAGE TEMPLATES
# ==============================================================================

LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Login</title>""" + CSS + """</head>
<body>
    <div class="container" style="padding-top: 50px;">
        <div class="text-center mb-2">
            <h1 class="text-green" style="font-size: 2rem; margin-bottom: 5px;">MONETA</h1>
            <p class="text-muted">Plataforma de Inversion DOP</p>
        </div>
        
        <div class="card" style="margin-top: 30px;">
            <h2 class="text-center">Iniciar Sesion</h2>
            <p class="text-center text-muted mb-2">Ingresa a tu cuenta</p>
            
            """ + FLASH_MESSAGES + """

            <form method="POST" data-testid="form-login">
                <div class="form-group">
                    <label class="label">Usuario, Correo o Telefono</label>
                    <input type="text" name="login_input" class="input" placeholder="Usuario, Correo o Telefono" required data-testid="input-login">
                </div>
                <div class="form-group">
                    <label class="label">Contrasena</label>
                    <input type="password" name="password" class="input" placeholder="Tu contrasena" required data-testid="input-password">
                </div>
                <button type="submit" class="btn btn-green" data-testid="button-login">Iniciar Sesion</button>
            </form>
            
            <div class="text-center mt-2">
                <span class="text-muted">No tienes cuenta?</span> <a href="/register" class="text-green" data-testid="link-register">Registrate aqui</a>
            </div>
        </div>
        
        <div class="flex mt-2 text-muted" style="font-size: 0.8rem; padding: 0 20px;">
            <div class="text-center">4.5% Diario</div>
            <div class="text-center">Seguro</div>
            <div class="text-center">Retiros</div>
        </div>
    </div>
</body>
</html>
"""

REGISTER_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MONETA - Registro</title>
    """ + CSS + """
    <style>
        .toggle-container { display: flex; background: #111a2e; border-radius: 12px; padding: 5px; margin-bottom: 20px; border: 1px solid #2d3748; }
        .toggle-btn { flex: 1; padding: 10px; text-align: center; border-radius: 8px; cursor: pointer; color: #888; font-size: 0.9rem; transition: 0.3s; }
        .toggle-btn.active { background: var(--primary-green); color: white; font-weight: bold; }
        .hidden { display: none; }
        .phone-row { display: flex; gap: 10px; }
        .phone-prefix { width: 70px; text-align: center; background: #1a2744; }
    </style>
</head>
<body>
    <div class="container" style="padding-top: 30px;">
        <div class="text-center mb-2">
            <h2 class="text-green">Crear Cuenta</h2>
            <p class="text-muted">Selecciona tu metodo de registro</p>
        </div>

        """ + FLASH_MESSAGES + """

        <div class="toggle-container">
            <div id="btn-phone" class="toggle-btn active" onclick="setMethod('phone')" data-testid="toggle-phone">Telefono</div>
            <div id="btn-email" class="toggle-btn" onclick="setMethod('email')" data-testid="toggle-email">Email</div>
        </div>

        <div class="card">
            <form method="POST" data-testid="form-register">
                <input type="hidden" name="auth_method" id="auth_method" value="phone">
                
                <div class="form-group">
                    <label class="label">Nombre de Usuario (Nick)</label>
                    <input type="text" name="username" class="input" placeholder="Crear un Usuario" required data-testid="input-username">
                </div>

                <div class="form-group">
                    <label class="label">Pais (Define tu moneda)</label>
                    <select name="region" id="region-selector" class="input" onchange="updatePrefix()" data-testid="select-region">
                        <option value="CO" data-prefix="+57">Colombia (COP)</option>
                        <option value="PE" data-prefix="+51">Peru (PEN)</option>
                        <option value="MX" data-prefix="+52">Mexico (MXN)</option>
                        <option value="DO" data-prefix="+1">Rep. Dominicana (DOP)</option>
                    </select>
                </div>

                <div id="field-phone" class="form-group">
                    <label class="label">Numero Movil</label>
                    <div class="phone-row">
                        <input type="text" id="phone-prefix" class="input phone-prefix" value="+57" readonly>
                        <input type="text" name="phone" class="input" placeholder="300 123 4567" data-testid="input-phone" style="flex: 1;">
                    </div>
                </div>

                <div id="field-email" class="form-group hidden">
                    <label class="label">Correo Electronico</label>
                    <input type="email" name="email" class="input" placeholder="ejemplo@gmail.com" data-testid="input-email">
                </div>

                <div class="form-group">
                    <label class="label">Contrasena Segura</label>
                    <input type="password" name="password" class="input" placeholder="Minimo 6 caracteres" required data-testid="input-password">
                </div>

                <div class="form-group">
                    <label class="label">Codigo de Referido (Opcional)</label>
                    <input type="text" name="referral" class="input" placeholder="Codigo de quien te invito" data-testid="input-referral">
                </div>
                
                <button type="submit" class="btn btn-green" style="margin-top: 15px;" data-testid="button-register">Registrarse</button>
            </form>
        </div>
        
        <div class="text-center mt-2">
            <a href="/" class="text-green" data-testid="link-login">Ya tienes cuenta? Entrar</a>
        </div>
    </div>

    <script>
        function setMethod(method) {
            document.getElementById('auth_method').value = method;
            document.getElementById('btn-phone').classList.toggle('active', method === 'phone');
            document.getElementById('btn-email').classList.toggle('active', method === 'email');
            
            if (method === 'phone') {
                document.getElementById('field-phone').classList.remove('hidden');
                document.getElementById('field-email').classList.add('hidden');
            } else {
                document.getElementById('field-phone').classList.add('hidden');
                document.getElementById('field-email').classList.remove('hidden');
            }
        }

        function updatePrefix() {
            var select = document.getElementById('region-selector');
            var prefix = select.options[select.selectedIndex].getAttribute('data-prefix');
            document.getElementById('phone-prefix').value = prefix;
        }
    </script>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Dashboard</title>""" + CSS + """</head>
<body>
    <div class="overlay" id="overlay" onclick="toggleSidebar()"></div>
    <div class="sidebar" id="sidebar">
        <div style="font-size: 1.5rem; color: var(--primary-green); font-weight: bold; margin-bottom: 30px;">MONETA</div>
        <a href="/dashboard" class="sidebar-link" data-testid="sidebar-dashboard">Panel</a>
        <a href="/plans" class="sidebar-link" data-testid="sidebar-plans">Planes VIP</a>
        <a href="/deposit" class="sidebar-link" data-testid="sidebar-deposit">Recargar</a>
        <a href="/withdraw" class="sidebar-link" data-testid="sidebar-withdraw">Retirar</a>
        <a href="/referrals" class="sidebar-link" data-testid="sidebar-referrals">Referidos</a>
        <a href="/history" class="sidebar-link" data-testid="sidebar-history">Historial</a>
        <a href="/logout" class="sidebar-link" style="color: var(--danger);" data-testid="sidebar-logout">Salir</a>
    </div>

    <div class="header">
        <div class="flex">
            <span onclick="toggleSidebar()" style="font-size: 1.5rem; cursor: pointer;" data-testid="button-menu">&#9776;</span>
            <span class="text-green" style="font-weight: bold; margin-left: 15px;">MONETA</span>
        </div>
        <div><a href="/logout" data-testid="button-logout-header">Salir</a></div>
    </div>

    <div class="container">
        """ + FLASH_MESSAGES + """
        
        <div class="balance-card">
            <div class="flex" style="justify-content: flex-start; gap: 10px; margin-bottom: 10px;">
                <span>Saldo Total</span>
            </div>
            <div style="font-size: 2.8rem; font-weight: bold; margin: 10px 0;" data-testid="text-balance">RD$ {{ "%.2f"|format(user.balance) }}</div>
            <div style="font-size: 0.8rem; opacity: 0.8;">Ganancias acreditadas automaticamente cada dia</div>
        </div>

        <div class="grid-2 mb-2">
            <a href="/deposit" class="action-btn green" data-testid="button-deposit">
                <div class="flex" style="gap: 10px;">+ Recargar</div> <span>&gt;</span>
            </a>
            <a href="/withdraw" class="action-btn blue" data-testid="button-withdraw">
                <div class="flex" style="gap: 10px;">- Retirar</div> <span>&gt;</span>
            </a>
            <a href="/plans" class="action-btn" data-testid="button-invest">
                <div class="flex text-green" style="gap: 10px;">Invertir</div> <span>&gt;</span>
            </a>
            <a href="/referrals" class="action-btn" data-testid="button-referrals">
                <div class="flex" style="color: #4299e1; gap: 10px;">Referidos</div> <span>&gt;</span>
            </a>
        </div>

        <div class="grid-2">
            <div class="card" style="padding: 15px;">
                <div class="label">Capital Invertido</div>
                <div style="font-weight: bold; font-size: 1.1rem;" data-testid="text-invested">RD$ {{ "%.2f"|format(user.invested) }}</div>
            </div>
            <div class="card" style="padding: 15px;">
                <div class="label">Total Ganado</div>
                <div class="text-green" style="font-weight: bold; font-size: 1.1rem;" data-testid="text-total-earned">RD$ {{ "%.2f"|format(user.total_earned) }}</div>
            </div>
        </div>
        
        <div class="card" style="padding: 15px; margin-top: 10px;">
            <div class="label">Region</div>
            <div style="font-weight: bold; font-size: 1.1rem;" data-testid="text-region">{{ user.region }}</div>
        </div>
    </div>

    <div class="bottom-nav">
        <a href="/dashboard" class="nav-item active" data-testid="nav-home">
            <div class="nav-icon">&#127968;</div> <div>Inicio</div>
        </a>
        <a href="/deposit" class="nav-item" data-testid="nav-deposit">
            <div class="nav-icon">+</div> <div>Recargar</div>
        </a>
        <a href="/plans" class="nav-item" data-testid="nav-invest">
            <div class="nav-icon">&#128081;</div> <div>Invertir</div>
        </a>
        <a href="/withdraw" class="nav-item" data-testid="nav-withdraw">
            <div class="nav-icon">-</div> <div>Retirar</div>
        </a>
        <a href="/referrals" class="nav-item" data-testid="nav-referrals">
            <div class="nav-icon">&#128101;</div> <div>Referidos</div>
        </a>
    </div>
</body>
</html>
"""

DEPOSIT_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Recargar</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex"><a href="/dashboard" data-testid="button-back">X</a> <span class="text-green" style="font-weight: bold; margin-left: 15px;">RECARGAR</span></div>
    </div>

    <div class="container">
        """ + FLASH_MESSAGES + """
        
        <div class="text-center mb-2">
            <h2>Recargar Saldo</h2>
            <p class="text-muted">Selecciona tu metodo de pago</p>
        </div>

        <div class="tab-group">
            <div class="tab active">Banreservas</div>
            <div class="tab">USDT BEP20</div>
        </div>

        <div class="text-green mb-2" style="font-weight: 600;">Cuenta Banreservas</div>
        <div class="card" style="background: #1a253a;">
            <div class="flex mb-2" style="border-bottom: 1px solid #2d3748; padding-bottom: 10px;">
                <div><div class="label">Banco</div><div style="font-weight: bold;" data-testid="text-bank-name">{{ bank.name }}</div></div>
            </div>
            <div class="flex mb-2" style="border-bottom: 1px solid #2d3748; padding-bottom: 10px;">
                <div><div class="label">Titular</div><div style="font-weight: bold;" data-testid="text-bank-holder">{{ bank.holder }}</div></div>
            </div>
            <div class="flex">
                <div><div class="label">Numero de Cuenta</div><div style="font-weight: bold;" data-testid="text-bank-account">{{ bank.account }}</div></div>
            </div>
        </div>
        
        <div class="card" style="background: #1a253a; margin-top: 15px;">
            <div class="text-gold mb-2" style="font-weight: 600;">USDT BEP20 (Binance Smart Chain)</div>
            <div class="label">Direccion de Wallet</div>
            <div style="font-weight: bold; word-break: break-all; font-size: 0.85rem;" data-testid="text-crypto-address">{{ crypto.address }}</div>
        </div>

        <form method="POST" data-testid="form-deposit">
            <div class="form-group mt-2">
                <label class="label">Monto a Depositar (RD$)</label>
                <input type="number" name="amount" class="input" placeholder="RD$ 0" step="0.01" required data-testid="input-amount">
                <div class="text-muted" style="font-size: 0.8rem; margin-top: 5px;">Monto minimo: RD$100</div>
            </div>
            
            <div class="form-group">
                <label class="label">Metodo de Pago</label>
                <select name="method" class="input" required data-testid="select-method">
                    <option value="BANRESERVAS">Banreservas</option>
                    <option value="USDT_BEP20">USDT BEP20</option>
                </select>
            </div>
            
            <div class="form-group">
                <label class="label">ID de Transaccion / Comprobante</label>
                <input type="text" name="proof" class="input" placeholder="Ej: 123456789 o Hash de TX" required data-testid="input-proof">
            </div>

            <div style="background: rgba(255, 171, 0, 0.1); border: 1px solid var(--gold); padding: 15px; border-radius: 12px; margin-bottom: 20px;">
                <span class="text-gold">Importante</span>
                <p class="text-muted" style="margin: 5px 0 0 0;">Asegurate de que el comprobante sea correcto.</p>
            </div>

            <button type="submit" class="btn btn-green" data-testid="button-submit-deposit">Enviar Deposito</button>
        </form>
    </div>
</body>
</html>
"""

WITHDRAW_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Retirar</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex"><a href="/dashboard" data-testid="button-back">X</a> <span class="text-green" style="font-weight: bold; margin-left: 15px;">RETIRAR</span></div>
    </div>

    <div class="container">
        """ + FLASH_MESSAGES + """
        
        <div class="text-center mb-2">
            <h2>Retirar Fondos</h2>
            <p class="text-muted">Solicita un retiro a tu cuenta</p>
        </div>

        <div class="card flex">
            <div>
                <div class="label">Balance Disponible</div>
                <div style="font-size: 1.5rem; font-weight: bold;" data-testid="text-available-balance">RD$ {{ "%.2f"|format(user.balance) }}</div>
            </div>
        </div>
        
        <div class="card">
            <div class="label">Comision de Retiro Hoy</div>
            <div class="text-gold" style="font-size: 1.2rem; font-weight: bold;" data-testid="text-fee">{{ fee }}%</div>
            <div class="text-muted" style="font-size: 0.8rem;">Sabados tienen la comision mas baja (5%)</div>
        </div>

        <form method="POST" data-testid="form-withdraw">
            <div class="form-group">
                <label class="label">Monto a Retirar (RD$)</label>
                <input type="number" name="amount" class="input" placeholder="RD$ 0" step="0.01" required data-testid="input-withdraw-amount">
                <div class="text-muted" style="font-size: 0.8rem; margin-top: 5px;">Minimo: RD$100 | Maximo: Tu balance</div>
            </div>
            
            <div class="form-group">
                <label class="label">Cuenta Bancaria (Nequi/Banreservas)</label>
                <input type="text" name="bank_account" class="input" placeholder="Numero de cuenta destino" required data-testid="input-bank-account">
            </div>

            <button type="submit" class="btn btn-green" data-testid="button-submit-withdraw">Solicitar Retiro</button>
        </form>
        
        <div class="text-muted text-center mt-2" style="font-size: 0.8rem;">
            Horario de retiros: Lunes a Sabado 10:00 AM - 5:00 PM (UTC-5)
        </div>
    </div>
</body>
</html>
"""

REFERRALS_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Referidos</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex"><a href="/dashboard" data-testid="button-back">X</a> <span class="text-green" style="font-weight: bold; margin-left: 15px;">REFERIDOS</span></div>
    </div>

    <div class="container">
        <div class="text-center mb-2">
            <h2>Sistema de Referidos</h2>
            <p class="text-muted">Gana comisiones invitando amigos</p>
        </div>

        <div class="card text-center">
            <div class="label">Tu Codigo de Referido</div>
            <div class="text-green" style="font-size: 1.5rem; font-weight: bold;" data-testid="text-referral-code">{{ user.referral_code }}</div>
            <p class="text-muted">Comparte este codigo con tus amigos</p>
        </div>
        
        <div class="card">
            <div class="text-green" style="font-weight: 600; margin-bottom: 15px;">Comisiones por Nivel</div>
            <div class="flex mb-2">
                <span>Nivel 1 (Directos)</span>
                <span class="text-green">10%</span>
            </div>
            <div class="flex mb-2">
                <span>Nivel 2</span>
                <span class="text-green">5%</span>
            </div>
            <div class="flex">
                <span>Nivel 3</span>
                <span class="text-green">3%</span>
            </div>
        </div>
        
        <div class="card">
            <div class="label">Referidos Totales</div>
            <div style="font-size: 1.5rem; font-weight: bold;" data-testid="text-referral-count">{{ referral_count }}</div>
        </div>
    </div>
</body>
</html>
"""

PLANS_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Planes VIP</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex"><a href="/dashboard" data-testid="button-back">X</a> <span class="text-green" style="font-weight: bold; margin-left: 15px;">PLANES VIP</span></div>
    </div>

    <div class="container">
        """ + FLASH_MESSAGES + """
        
        <div class="text-center mb-2">
            <h2>Planes de Inversion</h2>
            <p class="text-muted">ROI del 2.5% diario durante 100 dias</p>
        </div>
        
        <div class="card">
            <div class="label">Tu Balance Disponible</div>
            <div class="text-green" style="font-size: 1.5rem; font-weight: bold;" data-testid="text-plan-balance">RD$ {{ "%.2f"|format(user.balance) }}</div>
        </div>

        {% for plan in plans %}
        <div class="card" style="border-left: 3px solid var(--primary-green);">
            <div class="flex">
                <div>
                    <div style="font-weight: bold;">Plan {{ plan.id }}</div>
                    <div class="text-muted">Capital: RD$ {{ "%.2f"|format(plan.capital) }}</div>
                </div>
                <div class="text-right">
                    <div class="text-green">+RD$ {{ "%.2f"|format(plan.daily) }}/dia</div>
                    <div class="text-muted" style="font-size: 0.8rem;">Total: RD$ {{ "%.2f"|format(plan.total) }}</div>
                </div>
            </div>
            <form method="POST" style="margin-top: 10px;">
                <input type="hidden" name="plan_id" value="{{ plan.id }}">
                <button type="submit" class="btn btn-outline" style="padding: 8px;" data-testid="button-invest-plan-{{ plan.id }}">Invertir</button>
            </form>
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""

HISTORY_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Historial</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex"><a href="/dashboard" data-testid="button-back">X</a> <span class="text-green" style="font-weight: bold; margin-left: 15px;">HISTORIAL</span></div>
    </div>

    <div class="container">
        <div class="text-center mb-2">
            <h2>Historial de Transacciones</h2>
        </div>

        {% if transactions %}
        {% for tx in transactions %}
        <div class="card">
            <div class="flex">
                <div>
                    <div style="font-weight: bold;">{{ tx.type }}</div>
                    <div class="text-muted" style="font-size: 0.8rem;">{{ tx.date.strftime('%d/%m/%Y %H:%M') }}</div>
                </div>
                <div class="text-right">
                    <div style="font-weight: bold;">RD$ {{ "%.2f"|format(tx.amount) }}</div>
                    <div class="status-{{ tx.status.lower() }}">{{ tx.status }}</div>
                </div>
            </div>
        </div>
        {% endfor %}
        {% else %}
        <div class="card text-center text-muted">
            <p>No tienes transacciones aun</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

ADMIN_HTML = """
<!DOCTYPE html>
<html>
<head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>MONETA - Admin</title>""" + CSS + """</head>
<body>
    <div class="header">
        <div class="flex">
            <span class="text-green" style="font-weight: bold;">ADMIN PANEL</span>
        </div>
        <div><a href="/logout" class="text-muted" data-testid="button-admin-logout">Salir</a></div>
    </div>

    <div class="container">
        """ + FLASH_MESSAGES + """
        
        <div class="grid-2 mb-2">
            <div class="card text-center">
                <div class="label">Usuarios</div>
                <div class="text-green" style="font-size: 1.5rem; font-weight: bold;" data-testid="text-total-users">{{ total_users }}</div>
            </div>
            <div class="card text-center">
                <div class="label">Pendientes</div>
                <div class="text-gold" style="font-size: 1.5rem; font-weight: bold;" data-testid="text-pending-count">{{ pending_count }}</div>
            </div>
        </div>

        <h3>Transacciones Pendientes</h3>
        
        {% if transactions %}
        {% for tx in transactions %}
        <div class="card">
            <div class="flex mb-2">
                <div>
                    <div style="font-weight: bold;" data-testid="text-tx-user-{{ tx.id }}">Usuario #{{ tx.user_id }}</div>
                    <div class="text-muted">{{ tx.type }} - {{ tx.method }}</div>
                </div>
                <div class="text-right">
                    <div class="text-green" style="font-weight: bold;" data-testid="text-tx-amount-{{ tx.id }}">RD$ {{ "%.2f"|format(tx.amount) }}</div>
                    <div class="text-muted" style="font-size: 0.8rem;">{{ tx.date.strftime('%d/%m/%Y') }}</div>
                </div>
            </div>
            <div class="text-muted mb-2" style="font-size: 0.8rem;">Comprobante: {{ tx.proof }}</div>
            <div class="grid-2">
                <form method="POST" action="/admin/action/{{ tx.id }}/approve">
                    <button type="submit" class="btn btn-green" style="padding: 8px;" data-testid="button-approve-{{ tx.id }}">Aprobar</button>
                </form>
                <form method="POST" action="/admin/action/{{ tx.id }}/reject">
                    <button type="submit" class="btn btn-danger" style="padding: 8px;" data-testid="button-reject-{{ tx.id }}">Rechazar</button>
                </form>
            </div>
        </div>
        {% endfor %}
        {% else %}
        <div class="card text-center text-muted">
            <p>No hay transacciones pendientes</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
"""

# ==============================================================================
# [5] SERVER ROUTES
# ==============================================================================

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_input = request.form.get('login_input')
        password = request.form.get('password')
        
        user = User.query.filter(
            (User.username == login_input) | 
            (User.email == login_input) | 
            (User.phone == login_input)
        ).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            return redirect(url_for('admin_panel' if user.is_admin else 'dashboard'))
        
        flash('Credenciales incorrectas.', 'error')
            
    return render_template_string(LOGIN_HTML)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        method = request.form.get('auth_method')
        password = request.form.get('password')
        region = request.form.get('region')
        referral = request.form.get('referral')
        
        if User.query.filter_by(username=username).first():
            flash('Este usuario ya existe.', 'error')
            return redirect(url_for('register'))

        new_user = User(
            username=username,
            password=generate_password_hash(password),
            region=region,
            referral_code=f"REF{random.randint(10000,99999)}",
            balance=0.0
        )

        if method == 'phone':
            phone_number = request.form.get('phone')
            if not phone_number:
                flash('El telefono es obligatorio.', 'error')
                return redirect(url_for('register'))
            new_user.phone = phone_number
        
        elif method == 'email':
            email_addr = request.form.get('email')
            if not email_addr:
                flash('El email es obligatorio.', 'error')
                return redirect(url_for('register'))
            new_user.email = email_addr

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Registro exitoso!', 'success')
            return redirect(url_for('login'))
        except:
            flash('Error: El Email o Telefono ya estan registrados.', 'error')
            return redirect(url_for('register'))

    return render_template_string(REGISTER_HTML)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    return render_template_string(DASHBOARD_HTML, user=user)

@app.route('/deposit', methods=['GET', 'POST'])
def deposit():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        amount_str = request.form.get('amount', '')
        try:
            amount = float(amount_str)
            if not math.isfinite(amount) or amount <= 0:
                flash('Monto invalido.', 'error')
                return redirect(url_for('deposit'))
        except (ValueError, TypeError):
            flash('Monto invalido.', 'error')
            return redirect(url_for('deposit'))
        
        if amount < 100:
            flash('El monto minimo es RD$100', 'error')
            return redirect(url_for('deposit'))
        
        method = request.form.get('method')
        proof = request.form.get('proof')
        
        new_tx = Transaction(
            user_id=user.id,
            type="DEPOSIT",
            amount=amount,
            method=method,
            proof=proof,
            status="PENDING"
        )
        db.session.add(new_tx)
        db.session.commit()
        
        flash('Deposito enviado. Espera aprobacion del administrador.', 'success')
        return redirect(url_for('dashboard'))
        
    return render_template_string(DEPOSIT_HTML, user=user, bank=BANK_DETAILS, crypto=CRYPTO_WALLET)

@app.route('/withdraw', methods=['GET', 'POST'])
def withdraw():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    fee = get_daily_fee()
    
    if datetime.datetime.now().weekday() == 6:
        flash('Los retiros estan cerrados los domingos', 'info')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        amount_str = request.form.get('amount', '')
        try:
            amount = float(amount_str)
            if not math.isfinite(amount) or amount <= 0:
                flash('Monto invalido.', 'error')
                return redirect(url_for('withdraw'))
        except (ValueError, TypeError):
            flash('Monto invalido.', 'error')
            return redirect(url_for('withdraw'))
        
        if amount < 100:
            flash('El monto minimo es RD$100', 'error')
            return redirect(url_for('withdraw'))
            
        if amount > user.balance:
            flash('Saldo insuficiente', 'error')
            return redirect(url_for('withdraw'))
        
        bank_account = request.form.get('bank_account')
        
        new_tx = Transaction(
            user_id=user.id,
            type="WITHDRAW",
            amount=amount,
            method=f"BANK:{bank_account}",
            proof=f"FEE:{fee}%",
            status="PENDING"
        )
        db.session.add(new_tx)
        db.session.commit()
        
        flash('Retiro solicitado. Espera aprobacion.', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template_string(WITHDRAW_HTML, user=user, fee=fee)

@app.route('/referrals')
def referrals():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    referral_count = 0
    return render_template_string(REFERRALS_HTML, user=user, referral_count=referral_count)

@app.route('/plans', methods=['GET', 'POST'])
def plans():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        plan_id = int(request.form.get('plan_id', 0))
        plan = next((p for p in INVESTMENT_PLANS if p['id'] == plan_id), None)
        
        if not plan:
            flash('Plan no encontrado', 'error')
            return redirect(url_for('plans'))
        
        if user.balance < plan['capital']:
            flash('Saldo insuficiente para este plan', 'error')
            return redirect(url_for('plans'))
        
        user.balance -= plan['capital']
        user.invested += plan['capital']
        db.session.commit()
        
        flash(f'Inversion en Plan {plan_id} exitosa!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template_string(PLANS_HTML, user=user, plans=INVESTMENT_PLANS)

@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    return render_template_string(HISTORY_HTML, user=user, transactions=transactions)

# --- ADMIN ROUTES ---

@app.route('/admin')
def admin_panel():
    if not session.get('is_admin'):
        return redirect(url_for('login'))
    
    total_users = User.query.count()
    pending_txs = Transaction.query.filter_by(status="PENDING").all()
    
    return render_template_string(ADMIN_HTML, total_users=total_users, pending_count=len(pending_txs), transactions=pending_txs)

@app.route('/admin/action/<int:tx_id>/<action>', methods=['POST'])
def admin_action(tx_id, action):
    if not session.get('is_admin'):
        return "Access Denied"
    
    tx = Transaction.query.get(tx_id)
    if not tx:
        return "Transaction not found"
    
    user = User.query.get(tx.user_id)
    
    if action == 'approve':
        tx.status = 'APPROVED'
        if tx.type == 'DEPOSIT':
            user.balance += tx.amount
            flash(f'Deposito de RD${tx.amount} aprobado para {user.username}', 'success')
        elif tx.type == 'WITHDRAW':
            # Extract fee from proof
            fee_str = tx.proof.replace('FEE:', '').replace('%', '')
            try:
                fee = float(fee_str)
            except:
                fee = 10
            net_amount = tx.amount * (1 - fee / 100)
            user.balance -= tx.amount
            flash(f'Retiro de RD${net_amount:.2f} aprobado para {user.username}', 'success')
            
    elif action == 'reject':
        tx.status = 'REJECTED'
        flash('Transaccion rechazada', 'error')
        
    db.session.commit()
    return redirect(url_for('admin_panel'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ==============================================================================
# [6] INIT DATABASE
# ==============================================================================

def init_db():
    with app.app_context():
        os.makedirs('instance', exist_ok=True)
        db.create_all()
        # Create Admin if not exists
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password=generate_password_hash('admin123'),
                is_admin=True,
                region='CO',
                referral_code='ADMIN001'
            )
            db.session.add(admin)
            db.session.commit()
            print(">>> ADMIN CREATED: User='admin', Pass='admin123'")

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)
