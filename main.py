import os
import random
import datetime
import math
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# ==============================================================================
# [1] APP CONFIG & DATABASE SETUP (Replit Optimized)
# ==============================================================================

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "MONETA_DEV_KEY_2026")

# Configure SQLite Database (Saved locally in Replit)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'moneta.db')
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
    invested = db.Column(db.Float, default=0.0)
    total_earned = db.Column(db.Float, default=0.0)
    is_admin = db.Column(db.Boolean, default=False)
    transactions = db.relationship('Transaction', backref='user', lazy=True)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(20))
    amount = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(50))
    proof = db.Column(db.String(200))
    status = db.Column(db.String(20), default="PENDING")
    date = db.Column(db.DateTime, default=datetime.datetime.utcnow)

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
# [3] STYLES & ANIMATIONS
# ==============================================================================

COMMON_HEAD = """
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/animate.css/4.1.1/animate.min.css"/>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
    :root { --bg-dark: #080f1e; --card-bg: #111a2e; --green: #00c853; --blue: #2962ff; --text: #fff; --input: #1a253a; --danger: #ff5252; }
    * { box-sizing: border-box; }
    body { font-family: 'Poppins', sans-serif; background: var(--bg-dark); color: var(--text); margin: 0; padding-bottom: 80px; }
    a { text-decoration: none; color: inherit; }
    
    .slide-in { animation: fadeInUp 0.6s ease-out; }
    .container { padding: 20px; max-width: 500px; margin: 0 auto; }
    
    .btn { display: block; width: 100%; padding: 14px; border-radius: 12px; border: none; font-weight: 600; cursor: pointer; text-align: center; font-size: 1rem; margin-top: 10px; }
    .btn-green { background: var(--green); color: white; }
    .btn-blue { background: var(--blue); color: white; }
    .btn-danger { background: var(--danger); color: white; }
    
    .card { background: var(--card-bg); padding: 20px; border-radius: 16px; margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.05); }
    .balance-card { background: linear-gradient(135deg, #2962ff 0%, #1565c0 100%); border-radius: 20px; padding: 25px; box-shadow: 0 8px 20px rgba(41, 98, 255, 0.3); text-align: center; }

    .header { padding: 15px 20px; display: flex; justify-content: space-between; align-items: center; background: var(--bg-dark); position: sticky; top: 0; z-index: 50; border-bottom: 1px solid #1a253a; }
    .bottom-nav { position: fixed; bottom: 0; left: 0; width: 100%; background: #0b1221; display: flex; justify-content: space-around; padding: 12px 0; border-top: 1px solid #2d3748; z-index: 100; }
    .nav-item { display: flex; flex-direction: column; align-items: center; color: #a0aec0; font-size: 0.75rem; }
    .nav-item.active { color: var(--green); transform: translateY(-2px); }
    
    .input { width: 100%; padding: 16px; background: var(--input); border: 1px solid #2d3748; border-radius: 10px; color: white; margin-bottom: 15px; font-size: 1rem; }
    .input:focus { outline: none; border-color: var(--green); }
    
    .badge { padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 0.7rem; }
    .badge-pending { background: #ffab00; color: black; }
    .badge-approved { background: #00c853; color: white; }
    .badge-rejected { background: #ff5252; color: white; }
    
    .text-center { text-align: center; }
    label { display: block; font-size: 0.85rem; color: #aaa; margin-bottom: 5px; }
</style>
"""

FLASH_JS = """
{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    <script>
      document.addEventListener('DOMContentLoaded', function() {
        {% for category, message in messages %}
          Swal.fire({ icon: '{{ category }}', title: '{{ message }}', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853' });
        {% endfor %}
      });
    </script>
  {% endif %}
{% endwith %}
"""

# ==============================================================================
# [4] HTML TEMPLATES
# ==============================================================================

LOGIN_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="container slide-in" style="padding-top: 50px;">
        <div style="text-align: center; margin-bottom: 20px;">
            <h1 style="color: var(--green); margin:0;">MONETA</h1>
            <p style="color: #888;">Plataforma de Inversion</p>
        </div>
        <div class="card">
            <h2 style="text-align: center;">Iniciar Sesion</h2>
            <form method="POST" data-testid="form-login">
                <input type="text" name="username" class="input" placeholder="Usuario" required data-testid="input-username">
                <input type="password" name="password" class="input" placeholder="Contrasena" required data-testid="input-password">
                <button type="submit" class="btn btn-green" data-testid="button-login">Entrar</button>
            </form>
        </div>
        <div style="text-align: center; margin-top: 15px;">
            <a href="/register" style="color: var(--green);" data-testid="link-register">Crear Cuenta Nueva</a>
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
        <div class="card">
            <form method="POST" data-testid="form-register">
                <input type="text" name="username" class="input" placeholder="Nombre de Usuario" required data-testid="input-username">
                <input type="text" name="phone" class="input" placeholder="Telefono" required data-testid="input-phone">
                <select name="region" class="input" data-testid="select-region">
                    <option value="CO">Colombia (COP)</option>
                    <option value="PE">Peru (PEN)</option>
                    <option value="DO">Rep. Dominicana (DOP)</option>
                    <option value="MX">Mexico (MXN)</option>
                </select>
                <input type="password" name="password" class="input" placeholder="Contrasena" required data-testid="input-password">
                <button type="submit" class="btn btn-green" data-testid="button-register">Registrarse</button>
            </form>
        </div>
        <div style="text-align: center; margin-top: 15px;"><a href="/" style="color: var(--green);" data-testid="link-login">Ya tienes cuenta? Entrar</a></div>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header slide-in">
        <span style="font-weight: bold; color: var(--green);">MONETA</span>
        <a href="/logout" style="color: #aaa;" data-testid="button-logout">Salir</a>
    </div>
    <div class="container slide-in">
        <div class="balance-card">
            <div style="opacity: 0.8;">Saldo Total</div>
            <div style="font-size: 2.5rem; font-weight: bold; margin: 10px 0;" data-testid="text-balance">
                {{ region.symbol }} {{ "%.2f"|format(user.balance) }}
            </div>
            <div style="font-size: 0.8rem; opacity: 0.7;">{{ region.name }} ({{ region.currency }})</div>
        </div>
        
        <a href="/payment-methods" class="btn" style="background: linear-gradient(135deg, #1a253a 0%, #2d3748 100%); border: 1px solid #3d4a5c; margin-top: 15px;" data-testid="button-configure">
            &#9881; Configurar Metodos de Pago
        </a>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 20px 0;">
            <a href="/deposit" class="btn btn-green" data-testid="button-deposit">+ Recargar</a>
            <a href="/withdraw" class="btn btn-blue" data-testid="button-withdraw">- Retirar</a>
        </div>
        
        <div class="card">
            <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                <div>
                    <div style="color: #aaa; font-size: 0.8rem;">Invertido</div>
                    <div style="font-weight: bold;" data-testid="text-invested">{{ region.symbol }} {{ "%.2f"|format(user.invested) }}</div>
                </div>
                <div style="text-align: right;">
                    <div style="color: #aaa; font-size: 0.8rem;">Ganado</div>
                    <div style="font-weight: bold; color: var(--green);" data-testid="text-earned">{{ region.symbol }} {{ "%.2f"|format(user.total_earned) }}</div>
                </div>
            </div>
        </div>
        
        <h4 style="margin-bottom: 10px;">Historial Reciente</h4>
        {% if transactions %}
            {% for tx in transactions %}
            <div class="card" style="padding: 12px; margin-bottom: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <span style="font-size: 0.85rem;">{{ tx.type }}</span>
                        <div style="font-size: 0.75rem; color: #666;">{{ tx.method }}</div>
                    </div>
                    <div style="text-align: right;">
                        <div style="font-weight: bold;">{{ region.symbol }} {{ "%.2f"|format(tx.amount) }}</div>
                        <span class="badge badge-{{ tx.status.lower() }}">{{ tx.status }}</span>
                    </div>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="card text-center" style="color: #666;">
                <p>Sin movimientos aun.</p>
            </div>
        {% endif %}
    </div>
    <div class="bottom-nav">
        <a href="/dashboard" class="nav-item active" data-testid="nav-home"><div style="font-size:1.4rem;">&#127968;</div><div>Inicio</div></a>
        <a href="/deposit" class="nav-item" data-testid="nav-deposit"><div style="font-size:1.4rem;">+</div><div>Recargar</div></a>
        <a href="/withdraw" class="nav-item" data-testid="nav-withdraw"><div style="font-size:1.4rem;">-</div><div>Retirar</div></a>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

DEPOSIT_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header">
        <a href="/dashboard" data-testid="button-back" style="color: var(--green);">&#8592; Volver</a>
        <span style="font-weight: bold;">RECARGAR</span>
        <span></span>
    </div>
    <div class="container slide-in">
        {% if region.show_bank %}
        <div class="card">
            <h3 style="color: var(--green); margin-top: 0;">&#127974; Transferencia Bancaria</h3>
            <div style="border-bottom: 1px solid #2d3748; padding-bottom: 10px; margin-bottom: 10px;">
                <small style="color:#aaa;">Banco/App</small>
                <div style="font-weight: bold;">{{ region.bank_info.bank_name }}</div>
            </div>
            <div style="border-bottom: 1px solid #2d3748; padding-bottom: 10px; margin-bottom: 10px;">
                <small style="color:#aaa;">Titular</small>
                <div style="font-weight: bold;">{{ region.bank_info.holder }}</div>
            </div>
            <div style="border-bottom: 1px solid #2d3748; padding-bottom: 10px; margin-bottom: 10px;">
                <small style="color:#aaa;">Tipo</small>
                <div style="font-weight: bold;">{{ region.bank_info.type }}</div>
            </div>
            <div>
                <small style="color:#aaa;">Cuenta / Numero</small>
                <div style="font-weight: bold; font-size: 1.2rem;" data-testid="text-bank-account">{{ region.bank_info.account }}</div>
            </div>
        </div>
        {% endif %}

        <div class="card">
            <h3 style="color: var(--green); margin-top: 0;">&#129689; USDT (Global)</h3>
            <div style="background: #0d1626; padding: 10px; border-radius: 8px; font-family: monospace; word-break: break-all; border: 1px solid #2d3748;" data-testid="text-crypto-address">
                {{ crypto.address }}
            </div>
            <small style="color: var(--danger);">Red: BEP20 (BNB Smart Chain)</small>
        </div>

        <form method="POST" class="card" data-testid="form-deposit">
            <h3>Reportar Pago</h3>
            <label>Monto ({{ region.symbol }})</label>
            <input type="number" name="amount" class="input" placeholder="0.00" step="0.01" required data-testid="input-amount">
            
            <label>Metodo utilizado</label>
            <select name="method" class="input" data-testid="select-method">
                {% if region.show_bank %}
                <option value="{{ region.bank_info.bank_name }}">Banco Local</option>
                {% endif %}
                <option value="USDT">Criptomoneda (USDT)</option>
            </select>
            <input type="text" name="proof" class="input" placeholder="ID de Transaccion / Comprobante" required data-testid="input-proof">
            <button type="submit" class="btn btn-green" data-testid="button-submit">Confirmar Recarga</button>
        </form>
    </div>
    """ + FLASH_JS + """
</body></html>
"""

WITHDRAW_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header">
        <a href="/dashboard" data-testid="button-back" style="color: var(--green);">&#8592; Volver</a>
        <span style="font-weight: bold;">RETIRAR</span>
        <span></span>
    </div>
    <div class="container slide-in">
        <div class="card">
            <div style="text-align: center;">
                <div style="color: #aaa;">Balance Disponible</div>
                <div style="font-size: 1.8rem; font-weight: bold; color: var(--green);" data-testid="text-balance">
                    {{ region.symbol }} {{ "%.2f"|format(user.balance) }}
                </div>
            </div>
        </div>
        
        <div class="card" id="saved-methods-container">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <h4 style="margin: 0;">Metodos Guardados</h4>
                <a href="/payment-methods" style="color: var(--green); font-size: 0.8rem;" data-testid="link-configure">&#9881; Configurar</a>
            </div>
            <div id="saved-methods-list"></div>
        </div>

        <form method="POST" class="card" data-testid="form-withdraw">
            <h3>Solicitar Retiro</h3>
            <label>Monto ({{ region.symbol }})</label>
            <input type="number" name="amount" class="input" placeholder="0.00" step="0.01" required data-testid="input-amount">
            
            <label>Cuenta destino</label>
            <select name="method_select" id="method-select" class="input" data-testid="select-method">
                <option value="">-- Seleccionar metodo guardado --</option>
            </select>
            <input type="hidden" name="bank_account" id="bank-account-input">
            <input type="text" id="manual-account" class="input" placeholder="O ingresa manualmente: cuenta o wallet" data-testid="input-manual-account">
            
            <button type="submit" class="btn btn-green" data-testid="button-submit">Solicitar Retiro</button>
        </form>
        
        <div class="text-center" style="color: #666; font-size: 0.8rem; margin-top: 10px;">
            Los retiros son procesados en 24-48 horas habiles.
        </div>
    </div>
    <script>
        const userId = '{{ user.id }}';
        const storageKey = 'userPaymentMethods_' + userId;
        
        function loadSavedMethods() {
            const methods = JSON.parse(localStorage.getItem(storageKey) || '[]');
            const listEl = document.getElementById('saved-methods-list');
            const selectEl = document.getElementById('method-select');
            
            if (methods.length === 0) {
                listEl.innerHTML = '<p style="color: #666; font-size: 0.85rem; text-align: center;">No tienes metodos guardados. <a href="/payment-methods" style="color: var(--green);">Agregar</a></p>';
            } else {
                listEl.innerHTML = methods.map((m, i) => {
                    if (m.type === 'bank') {
                        return '<div style="padding: 8px; background: #0d1626; border-radius: 8px; margin-bottom: 5px; font-size: 0.85rem;"><span style="color: var(--green);">&#127974;</span> ' + m.bank + ' - ' + m.account + '</div>';
                    } else {
                        return '<div style="padding: 8px; background: #0d1626; border-radius: 8px; margin-bottom: 5px; font-size: 0.85rem;"><span style="color: var(--green);">&#129689;</span> USDT - ' + m.wallet.substring(0,10) + '...</div>';
                    }
                }).join('');
                
                methods.forEach((m, i) => {
                    const opt = document.createElement('option');
                    if (m.type === 'bank') {
                        opt.value = 'BANK:' + m.bank + ':' + m.account + ':' + m.holder;
                        opt.textContent = '&#127974; ' + m.bank + ' - ' + m.account;
                    } else {
                        opt.value = 'USDT:' + m.wallet;
                        opt.textContent = '&#129689; USDT - ' + m.wallet.substring(0,10) + '...';
                    }
                    selectEl.appendChild(opt);
                });
            }
        }
        
        document.getElementById('method-select').addEventListener('change', function() {
            document.getElementById('bank-account-input').value = this.value;
            if (this.value) {
                document.getElementById('manual-account').value = '';
            }
        });
        
        document.getElementById('manual-account').addEventListener('input', function() {
            document.getElementById('bank-account-input').value = this.value;
            document.getElementById('method-select').value = '';
        });
        
        document.querySelector('form').addEventListener('submit', function(e) {
            const bankAccount = document.getElementById('bank-account-input').value || document.getElementById('manual-account').value;
            if (!bankAccount) {
                e.preventDefault();
                Swal.fire({icon: 'error', title: 'Selecciona o ingresa una cuenta destino', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853'});
                return false;
            }
            document.getElementById('bank-account-input').value = bankAccount;
        });
        
        loadSavedMethods();
    </script>
    """ + FLASH_JS + """
</body></html>
"""

PAYMENT_METHODS_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """
<style>
    .modal-overlay { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.8); z-index: 200; justify-content: center; align-items: center; }
    .modal-overlay.active { display: flex; }
    .modal-content { background: var(--card-bg); border-radius: 16px; padding: 25px; width: 90%; max-width: 400px; max-height: 80vh; overflow-y: auto; }
    .method-option { padding: 20px; background: #0d1626; border-radius: 12px; margin-bottom: 10px; cursor: pointer; border: 2px solid transparent; transition: all 0.3s; }
    .method-option:hover { border-color: var(--green); }
    .method-card { background: #0d1626; border-radius: 12px; padding: 15px; margin-bottom: 10px; position: relative; }
    .delete-btn { position: absolute; top: 10px; right: 10px; background: var(--danger); border: none; color: white; width: 24px; height: 24px; border-radius: 50%; cursor: pointer; font-size: 0.8rem; }
</style>
</head>
<body>
    <div class="header">
        <a href="/dashboard" data-testid="button-back" style="color: var(--green);">&#8592; Volver</a>
        <span style="font-weight: bold;">Metodos de Pago</span>
        <span></span>
    </div>
    <div class="container slide-in">
        <div class="card text-center">
            <div style="font-size: 2rem;">&#128179;</div>
            <div>Configura tus metodos de retiro</div>
            <div style="color: #aaa; font-size: 0.8rem;">Estos metodos estaran disponibles en todas las monedas</div>
        </div>
        
        <h4>Metodos Guardados</h4>
        <div id="methods-list"></div>
        
        <button class="btn btn-green" onclick="openAddModal()" data-testid="button-add-method">+ Agregar Nuevo Metodo</button>
    </div>
    
    <!-- Selection Modal -->
    <div class="modal-overlay" id="select-modal">
        <div class="modal-content slide-in">
            <h3 style="margin-top: 0; text-align: center;">Seleccionar Tipo</h3>
            <div class="method-option" onclick="showBankForm()" data-testid="option-bank">
                <div style="font-size: 1.5rem; margin-bottom: 5px;">&#127974;</div>
                <div style="font-weight: bold;">Transferencia Bancaria</div>
                <div style="font-size: 0.8rem; color: #aaa;">Agrega una cuenta bancaria local</div>
            </div>
            <div class="method-option" onclick="showUsdtForm()" data-testid="option-usdt">
                <div style="font-size: 1.5rem; margin-bottom: 5px;">&#129689;</div>
                <div style="font-weight: bold;">USDT (BEP20)</div>
                <div style="font-size: 0.8rem; color: #aaa;">Agrega una billetera crypto</div>
            </div>
            <button class="btn" style="background: #2d3748; margin-top: 10px;" onclick="closeModals()">Cancelar</button>
        </div>
    </div>
    
    <!-- Bank Form Modal -->
    <div class="modal-overlay" id="bank-modal">
        <div class="modal-content slide-in">
            <h3 style="margin-top: 0; text-align: center;">&#127974; Cuenta Bancaria</h3>
            <form id="bank-form">
                <label>Banco</label>
                <input type="text" class="input" id="bank-name" placeholder="Ej: Bancolombia, BBVA..." required data-testid="input-bank-name">
                
                <label>Tipo de Cuenta</label>
                <select class="input" id="account-type" data-testid="select-account-type">
                    <option value="Ahorros">Ahorros</option>
                    <option value="Corriente">Corriente</option>
                </select>
                
                <label>Numero de Cuenta</label>
                <input type="text" class="input" id="account-number" placeholder="Numero de cuenta" required data-testid="input-account-number">
                
                <label>Titular</label>
                <input type="text" class="input" id="holder-name" placeholder="Nombre completo del titular" required data-testid="input-holder-name">
                
                <label>Documento/ID</label>
                <input type="text" class="input" id="document-id" placeholder="Cedula o documento" required data-testid="input-document-id">
                
                <button type="submit" class="btn btn-green" data-testid="button-save-bank">Guardar Metodo</button>
            </form>
            <button class="btn" style="background: #2d3748;" onclick="closeModals()">Cancelar</button>
        </div>
    </div>
    
    <!-- USDT Form Modal -->
    <div class="modal-overlay" id="usdt-modal">
        <div class="modal-content slide-in">
            <h3 style="margin-top: 0; text-align: center;">&#129689; Billetera USDT</h3>
            <form id="usdt-form">
                <label>Red</label>
                <input type="text" class="input" value="BEP20 (BNB Smart Chain)" readonly style="opacity: 0.7;" data-testid="input-network">
                
                <label>Direccion de Billetera</label>
                <input type="text" class="input" id="wallet-address" placeholder="0x..." required data-testid="input-wallet-address">
                
                <button type="submit" class="btn btn-green" data-testid="button-save-usdt">Guardar Metodo</button>
            </form>
            <button class="btn" style="background: #2d3748;" onclick="closeModals()">Cancelar</button>
        </div>
    </div>
    
    <script>
        const userId = '{{ user.id }}';
        const storageKey = 'userPaymentMethods_' + userId;
        
        function getMethods() {
            return JSON.parse(localStorage.getItem(storageKey) || '[]');
        }
        
        function saveMethods(methods) {
            localStorage.setItem(storageKey, JSON.stringify(methods));
            renderMethods();
        }
        
        function renderMethods() {
            const methods = getMethods();
            const listEl = document.getElementById('methods-list');
            
            if (methods.length === 0) {
                listEl.innerHTML = '<div class="card text-center" style="color: #666;"><p>No tienes metodos guardados.</p></div>';
                return;
            }
            
            listEl.innerHTML = methods.map((m, i) => {
                if (m.type === 'bank') {
                    return '<div class="method-card" data-testid="method-card-' + i + '"><button class="delete-btn" onclick="deleteMethod(' + i + ')" data-testid="button-delete-' + i + '">X</button><div style="display: flex; align-items: center; gap: 10px;"><span style="font-size: 1.5rem;">&#127974;</span><div><div style="font-weight: bold;">' + m.bank + '</div><div style="font-size: 0.8rem; color: #aaa;">' + m.accountType + ' - ' + m.account + '</div><div style="font-size: 0.8rem; color: #aaa;">Titular: ' + m.holder + '</div></div></div></div>';
                } else {
                    return '<div class="method-card" data-testid="method-card-' + i + '"><button class="delete-btn" onclick="deleteMethod(' + i + ')" data-testid="button-delete-' + i + '">X</button><div style="display: flex; align-items: center; gap: 10px;"><span style="font-size: 1.5rem;">&#129689;</span><div><div style="font-weight: bold;">USDT (BEP20)</div><div style="font-size: 0.8rem; color: #aaa; word-break: break-all;">' + m.wallet + '</div></div></div></div>';
                }
            }).join('');
        }
        
        function deleteMethod(index) {
            Swal.fire({
                title: 'Eliminar metodo?',
                icon: 'warning',
                showCancelButton: true,
                confirmButtonColor: '#ff5252',
                cancelButtonColor: '#2d3748',
                confirmButtonText: 'Si, eliminar',
                cancelButtonText: 'Cancelar',
                background: '#111a2e',
                color: '#fff'
            }).then((result) => {
                if (result.isConfirmed) {
                    const methods = getMethods();
                    methods.splice(index, 1);
                    saveMethods(methods);
                    Swal.fire({icon: 'success', title: 'Metodo eliminado', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853'});
                }
            });
        }
        
        function openAddModal() {
            document.getElementById('select-modal').classList.add('active');
        }
        
        function closeModals() {
            document.querySelectorAll('.modal-overlay').forEach(m => m.classList.remove('active'));
        }
        
        function showBankForm() {
            closeModals();
            document.getElementById('bank-modal').classList.add('active');
        }
        
        function showUsdtForm() {
            closeModals();
            document.getElementById('usdt-modal').classList.add('active');
        }
        
        document.getElementById('bank-form').addEventListener('submit', function(e) {
            e.preventDefault();
            const methods = getMethods();
            methods.push({
                type: 'bank',
                bank: document.getElementById('bank-name').value,
                accountType: document.getElementById('account-type').value,
                account: document.getElementById('account-number').value,
                holder: document.getElementById('holder-name').value,
                document: document.getElementById('document-id').value
            });
            saveMethods(methods);
            closeModals();
            this.reset();
            Swal.fire({icon: 'success', title: 'Cuenta bancaria guardada', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853'});
        });
        
        document.getElementById('usdt-form').addEventListener('submit', function(e) {
            e.preventDefault();
            const wallet = document.getElementById('wallet-address').value;
            if (!wallet.startsWith('0x') || wallet.length < 40) {
                Swal.fire({icon: 'error', title: 'Direccion de wallet invalida', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853'});
                return;
            }
            const methods = getMethods();
            methods.push({
                type: 'usdt',
                network: 'BEP20',
                wallet: wallet
            });
            saveMethods(methods);
            closeModals();
            this.reset();
            Swal.fire({icon: 'success', title: 'Wallet USDT guardada', background: '#111a2e', color: '#fff', confirmButtonColor: '#00c853'});
        });
        
        renderMethods();
    </script>
    """ + FLASH_JS + """
</body></html>
"""

ADMIN_HTML = """
<!DOCTYPE html><html><head>""" + COMMON_HEAD + """</head>
<body>
    <div class="header">
        <span style="color: #ff5252; font-weight: bold;">ADMIN PANEL</span>
        <a href="/logout" style="color: #aaa;">Salir</a>
    </div>
    <div class="container slide-in">
        <div class="card text-center">
            <div style="font-size: 2rem;">&#128737;</div>
            <div>Administracion del Sistema</div>
            <div style="color: #aaa; font-size: 0.8rem;">{{ total_users }} usuarios | {{ pending_count }} pendientes</div>
        </div>
        
        <h3>Solicitudes Pendientes</h3>
        {% if transactions %}
            {% for tx in transactions %}
            <div class="card">
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: var(--green); font-weight: bold;">{{ tx.user.username }}</span>
                    <span class="badge badge-pending">{{ tx.type }}</span>
                </div>
                <div style="margin: 10px 0;">
                    <div style="font-size: 1.2rem; font-weight: bold;" data-testid="text-tx-amount-{{ tx.id }}">{{ tx.amount }}</div>
                    <div style="font-size: 0.8rem; color: #aaa;">Metodo: {{ tx.method }}</div>
                    <div style="font-size: 0.8rem; color: #aaa;">Prueba: {{ tx.proof }}</div>
                </div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <form action="/admin/action/{{ tx.id }}/approve" method="POST">
                        <button class="btn btn-green" style="padding: 8px;" data-testid="button-approve-{{ tx.id }}">Aprobar</button>
                    </form>
                    <form action="/admin/action/{{ tx.id }}/reject" method="POST">
                        <button class="btn btn-danger" style="padding: 8px;" data-testid="button-reject-{{ tx.id }}">Rechazar</button>
                    </form>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="card text-center"><p style="color: #666;">No hay solicitudes pendientes.</p></div>
        {% endif %}
    </div>
    """ + FLASH_JS + """
</body></html>
"""

# ==============================================================================
# [5] ROUTES & LOGIC
# ==============================================================================

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            if user.is_admin:
                return redirect(url_for('admin_panel'))
            return redirect(url_for('dashboard'))
        
        flash('Credenciales incorrectas', 'error')
    return render_template_string(LOGIN_HTML)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        
        if User.query.filter_by(username=username).first():
            flash('Este usuario ya existe', 'error')
            return redirect(url_for('register'))
            
        new_user = User(
            username=username,
            password=generate_password_hash(request.form.get('password')),
            phone=request.form.get('phone'),
            region=request.form.get('region'),
            is_admin=False
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Cuenta creada exitosamente.', 'success')
        return redirect(url_for('login'))
    return render_template_string(REGISTER_HTML)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])
    txs = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).limit(5).all()
    
    return render_template_string(DASHBOARD_HTML, user=user, region=region_data, transactions=txs)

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
        
        new_tx = Transaction(
            user_id=user.id,
            type="DEPOSIT",
            amount=amount,
            method=request.form.get('method'),
            proof=request.form.get('proof'),
            status="PENDING"
        )
        db.session.add(new_tx)
        db.session.commit()
        flash('Solicitud enviada. Espera aprobacion.', 'success')
        return redirect(url_for('dashboard'))
        
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])
    return render_template_string(DEPOSIT_HTML, region=region_data, crypto=CRYPTO_WALLET)

@app.route('/withdraw', methods=['GET', 'POST'])
def withdraw():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    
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
        
        if amount > user.balance:
            flash('Saldo insuficiente', 'error')
            return redirect(url_for('withdraw'))
        
        bank_account = request.form.get('bank_account')
        
        new_tx = Transaction(
            user_id=user.id,
            type="WITHDRAW",
            amount=amount,
            method=f"BANK:{bank_account}",
            proof="Pending",
            status="PENDING"
        )
        db.session.add(new_tx)
        db.session.commit()
        
        flash('Retiro solicitado. Espera aprobacion.', 'success')
        return redirect(url_for('dashboard'))
    
    region_data = REGIONAL_CONFIG.get(user.region, REGIONAL_CONFIG['CO'])
    return render_template_string(WITHDRAW_HTML, user=user, region=region_data)

@app.route('/payment-methods')
def payment_methods():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    return render_template_string(PAYMENT_METHODS_HTML, user=user)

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
        return "Denied"
    
    tx = Transaction.query.get(tx_id)
    if not tx:
        return "Not found"
    
    user = User.query.get(tx.user_id)
    
    if action == 'approve':
        tx.status = 'APPROVED'
        if tx.type == 'DEPOSIT':
            user.balance += tx.amount
            flash(f'Deposito de {tx.amount} aprobado para {user.username}', 'success')
        elif tx.type == 'WITHDRAW':
            user.balance -= tx.amount
            flash(f'Retiro de {tx.amount} aprobado para {user.username}', 'success')
        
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
# [6] DB INITIALIZATION
# ==============================================================================

def init_db():
    with app.app_context():
        os.makedirs('instance', exist_ok=True)
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            db.session.add(User(
                username='admin',
                password=generate_password_hash('admin123'),
                is_admin=True,
                region='CO'
            ))
            db.session.commit()
            print(">>> ADMIN CREATED: admin / admin123")

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)
