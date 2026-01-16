import React, { useState, useEffect } from 'react';
import { 
  Wallet, Users, ArrowUpRight, ArrowDownLeft, ShieldCheck, 
  Lock, Copy, TrendingUp, Menu, Bell, CheckCircle, X, 
  LogOut, Globe, ChevronDown, User, CreditCard
} from 'lucide-react';
import { initializeApp } from 'firebase/app';
import { getAuth, signInWithCustomToken, signInAnonymously, onAuthStateChanged } from 'firebase/auth';
import { getFirestore, collection, doc, setDoc, getDoc, updateDoc, query, where, getDocs, serverTimestamp, increment, addDoc, onSnapshot, orderBy, limit, initializeFirestore } from 'firebase/firestore';

// --- CONFIGURACIÓN DE FIREBASE ---
const firebaseConfig = JSON.parse(__firebase_config);
const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const appId = typeof __app_id !== 'undefined' ? __app_id : 'default-app-id';

// Conexión robusta para evitar timeouts
const db = initializeFirestore(app, {
  experimentalForceLongPolling: true,
});

// --- LÓGICA DE LOCALIZACIÓN (Del Master Plan) ---
const REGIONAL_CONFIG: any = {
  "CO": { name: "Colombia", currency: "COP", symbol: "$", prefix: "+57", bank_label: "Cuenta Nequi / Bancolombia", flag: "🇨🇴" },
  "PE": { name: "Perú", currency: "PEN", symbol: "S/.", prefix: "+51", bank_label: "Cuenta Plin / Yape", flag: "🇵🇪" },
  "MX": { name: "México", currency: "MXN", symbol: "$", prefix: "+52", bank_label: "CLABE Interbancaria", flag: "🇲🇽" },
  "DO": { name: "Rep. Dominicana", currency: "DOP", symbol: "RD$", prefix: "+1", bank_label: "Popular / Banreservas", flag: "🇩🇴" },
  "GL": { name: "Global (Crypto)", currency: "USDT", symbol: "₮", prefix: "+", bank_label: "Dirección USDT (TRC20)", flag: "🌍" }
};

// --- COMPONENTE PRINCIPAL ---
export default function MonetaWebapp() {
  // Estados de Auth y Datos
  const [user, setUser] = useState<any>(null); // Firebase Auth
  const [userData, setUserData] = useState<any>(null); // DB Data
  const [loading, setLoading] = useState(true);

  // Navegación
  const [view, setView] = useState<'auth' | 'dashboard' | 'invest' | 'withdraw' | 'deposit' | 'admin'>('auth');

  // Estados de Formulario (Auth)
  const [isRegistering, setIsRegistering] = useState(false);
  const [authMethod, setAuthMethod] = useState<'phone' | 'email'>('phone');
  const [region, setRegion] = useState("CO");
  const [formData, setFormData] = useState({ username: '', contact: '', password: '', inviteCode: '' });
  const [formError, setFormError] = useState("");

  // Estados de Transacción
  const [amount, setAmount] = useState("");
  const [bankDetails, setBankDetails] = useState("");
  const [transactions, setTransactions] = useState<any[]>([]);
  const [pendingWithdrawals, setPendingWithdrawals] = useState<any[]>([]);

  // --- INICIALIZACIÓN ---
  useEffect(() => {
    const initAuth = async () => {
      if (typeof __initial_auth_token !== 'undefined' && __initial_auth_token) {
        await signInWithCustomToken(auth, __initial_auth_token);
      } else {
        await signInAnonymously(auth);
      }
    };
    initAuth();

    return onAuthStateChanged(auth, (u) => {
      setUser(u);
      if (u) loadUserData(u.uid);
      else setLoading(false);
    });
  }, []);

  const loadUserData = (uid: string) => {
    // Escuchar cambios en tiempo real del usuario
    const userRef = doc(db, 'artifacts', appId, 'public', 'data', 'users_v2', uid); // Usamos users_v2 para limpieza
    return onSnapshot(userRef, (docSnap) => {
      if (docSnap.exists()) {
        const data = docSnap.data();
        setUserData(data);
        setRegion(data.region || "CO");
        if (data.is_admin) loadAdminData();
        loadTransactions(uid);
      }
      setLoading(false);
    });
  };

  const loadTransactions = (uid: string) => {
    const q = query(
      collection(db, 'artifacts', appId, 'public', 'data', 'transactions'),
      where("userId", "==", uid),
      orderBy("date", "desc"),
      limit(10)
    );
    onSnapshot(q, (snap) => {
      setTransactions(snap.docs.map(d => ({ id: d.id, ...d.data() })));
    });
  };

  const loadAdminData = () => {
    const q = query(
      collection(db, 'artifacts', appId, 'public', 'data', 'transactions'),
      where("status", "==", "PENDING"),
      where("type", "==", "WITHDRAW")
    );
    onSnapshot(q, (snap) => {
      setPendingWithdrawals(snap.docs.map(d => ({ id: d.id, ...d.data() })));
    });
  };

  // --- HANDLERS ---

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setFormError("");

    // Generar ID único basado en contacto (Simulación de unicidad)
    const userId = `${region}-${formData.contact.replace(/\D/g, '')}`;
    const userRef = doc(db, 'artifacts', appId, 'public', 'data', 'users_v2', userId);

    try {
      if (isRegistering) {
        const snap = await getDoc(userRef);
        if (snap.exists()) { setFormError("Usuario ya existe."); return; }

        // Crear Usuario
        const newUser = {
          username: formData.username,
          contact: formData.contact,
          region: region,
          balance: 0.00,
          invested: 0.00,
          total_earned: 0.00,
          referral_code: `MON${Math.floor(10000 + Math.random() * 90000)}`,
          referred_by: formData.inviteCode || null,
          is_admin: formData.username === 'admin', // Backdoor simple para demo
          created_at: serverTimestamp()
        };

        await setDoc(userRef, newUser);
        // Linkear auth actual a este perfil
        setUserData(newUser);
        setView(newUser.is_admin ? 'admin' : 'dashboard');

      } else {
        const snap = await getDoc(userRef);
        if (!snap.exists()) { setFormError("Usuario no encontrado."); return; }
        // En demo real, validaríamos password aquí.
        const data = snap.data();
        setUserData(data);
        setView(data.is_admin ? 'admin' : 'dashboard');
      }
    } catch (err: any) {
      setFormError(err.message);
    }
  };

  const handleInvest = async () => {
    const val = parseFloat(amount);
    if (val > userData.balance) return alert("Saldo insuficiente");
    if (val <= 0) return alert("Monto inválido");

    const userRef = doc(db, 'artifacts', appId, 'public', 'data', 'users_v2', `${userData.region}-${userData.contact.replace(/\D/g, '')}`);

    // 1. Descontar Saldo
    await updateDoc(userRef, {
      balance: increment(-val),
      invested: increment(val)
    });

    // 2. Registrar Transacción
    await addDoc(collection(db, 'artifacts', appId, 'public', 'data', 'transactions'), {
      userId: `${userData.region}-${userData.contact.replace(/\D/g, '')}`,
      type: "INVEST",
      amount: val,
      status: "ACTIVE",
      date: serverTimestamp(),
      plan: "Plan Pro 5%"
    });

    // 3. Pagar Referido (Simulación)
    if (userData.referred_by) {
       // Aquí buscaríamos al upline y le sumaríamos el 10%
       console.log("Pago de referido simulado al código:", userData.referred_by);
    }

    alert("✅ Inversión Exitosa. Empezarás a ganar 5% cada 24h.");
    setView('dashboard');
    setAmount("");
  };

  const handleWithdraw = async () => {
    const val = parseFloat(amount);
    if (val > userData.balance) return alert("Saldo insuficiente");
    if (!bankDetails) return alert("Ingrese datos bancarios");

    const userRef = doc(db, 'artifacts', appId, 'public', 'data', 'users_v2', `${userData.region}-${userData.contact.replace(/\D/g, '')}`);

    // 1. Descontar Saldo (Inmediato)
    await updateDoc(userRef, {
      balance: increment(-val)
    });

    // 2. Crear Solicitud Pendiente
    await addDoc(collection(db, 'artifacts', appId, 'public', 'data', 'transactions'), {
      userId: `${userData.region}-${userData.contact.replace(/\D/g, '')}`,
      username: userData.username,
      type: "WITHDRAW",
      amount: val,
      method: bankDetails,
      status: "PENDING",
      date: serverTimestamp()
    });

    alert("✅ Solicitud enviada. Esperando aprobación del administrador.");
    setView('dashboard');
    setAmount("");
    setBankDetails("");
  };

  const handleAdminApprove = async (txId: string, userId: string, amount: number) => {
     // En realidad, solo marcamos como aprobado porque el saldo ya se descontó al solicitar.
     const txRef = doc(db, 'artifacts', appId, 'public', 'data', 'transactions', txId);
     await updateDoc(txRef, { status: "APPROVED" });
     alert("Retiro marcado como PAGADO.");
  };

  // --- VISTAS ---

  const AuthView = () => (
    <div className="flex flex-col items-center justify-center min-h-screen p-6 bg-[#080f1e]">
      <div className="w-full max-w-md bg-[#111a2e] border border-gray-800 rounded-2xl p-8 shadow-2xl">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-[#00c853] tracking-widest">MONETA</h1>
          <p className="text-gray-500 text-sm mt-2">Plataforma de Inversión Segura</p>
        </div>

        {/* Toggle Login/Register */}
        <div className="flex bg-[#080f1e] p-1 rounded-lg mb-6 border border-gray-800">
           <button onClick={() => setIsRegistering(false)} className={`flex-1 py-2 rounded-md text-sm font-bold transition-colors ${!isRegistering ? 'bg-[#00c853] text-white' : 'text-gray-400'}`}>LOGIN</button>
           <button onClick={() => setIsRegistering(true)} className={`flex-1 py-2 rounded-md text-sm font-bold transition-colors ${isRegistering ? 'bg-[#00c853] text-white' : 'text-gray-400'}`}>REGISTRO</button>
        </div>

        {isRegistering && (
          <div className="grid grid-cols-2 gap-4 mb-6">
             <button onClick={() => setAuthMethod('phone')} className={`p-3 rounded-xl border flex items-center justify-center gap-2 text-sm ${authMethod === 'phone' ? 'border-[#00c853] bg-[#00c853]/10 text-white' : 'border-gray-700 text-gray-400'}`}>📱 Móvil</button>
             <button onClick={() => setAuthMethod('email')} className={`p-3 rounded-xl border flex items-center justify-center gap-2 text-sm ${authMethod === 'email' ? 'border-[#00c853] bg-[#00c853]/10 text-white' : 'border-gray-700 text-gray-400'}`}>📧 Email</button>
          </div>
        )}

        <form onSubmit={handleAuth} className="space-y-4">
           {/* Selector Regional */}
           <div className="space-y-1">
             <label className="text-xs text-gray-500 ml-1">Región / País</label>
             <div className="relative">
               <Globe className="absolute left-3 top-3.5 text-gray-500" size={16}/>
               <select value={region} onChange={(e) => setRegion(e.target.value)} className="w-full bg-[#1a253a] border border-gray-700 rounded-xl py-3 pl-10 pr-4 text-white outline-none focus:border-[#00c853] appearance-none">
                 {Object.entries(REGIONAL_CONFIG).map(([key, val]: any) => (
                   <option key={key} value={key}>{val.flag} {val.name} ({val.prefix})</option>
                 ))}
               </select>
               <ChevronDown className="absolute right-3 top-3.5 text-gray-500 pointer-events-none" size={16}/>
             </div>
           </div>

           <input 
             type="text" 
             placeholder="Nombre de Usuario"
             value={formData.username}
             onChange={(e) => setFormData({...formData, username: e.target.value})}
             className="w-full bg-[#1a253a] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#00c853]"
             required
           />

           <div className="flex gap-2">
              <div className="bg-[#1a253a] border border-gray-700 rounded-xl px-3 flex items-center text-gray-400 text-sm">
                {REGIONAL_CONFIG[region].prefix}
              </div>
              <input 
                type={authMethod === 'phone' ? 'tel' : 'email'}
                placeholder={authMethod === 'phone' ? 'Número Móvil' : 'Correo Electrónico'}
                value={formData.contact}
                onChange={(e) => setFormData({...formData, contact: e.target.value})}
                className="flex-1 bg-[#1a253a] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#00c853]"
                required
              />
           </div>

           <input 
             type="password" 
             placeholder="Contraseña"
             value={formData.password}
             onChange={(e) => setFormData({...formData, password: e.target.value})}
             className="w-full bg-[#1a253a] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#00c853]"
             required
           />

           {isRegistering && (
             <input 
               type="text" 
               placeholder="Código de Invitación (Opcional)"
               value={formData.inviteCode}
               onChange={(e) => setFormData({...formData, inviteCode: e.target.value})}
               className="w-full bg-[#1a253a] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#ffab00] border-dashed"
             />
           )}

           {formError && <p className="text-red-500 text-xs text-center">{formError}</p>}

           <button type="submit" className="w-full bg-[#00c853] hover:bg-[#00b045] text-white font-bold py-4 rounded-xl shadow-lg shadow-green-900/20 transition-all active:scale-95">
             {isRegistering ? 'CREAR CUENTA' : 'INGRESAR'}
           </button>
        </form>
      </div>
    </div>
  );

  const DashboardView = () => {
    const conf = REGIONAL_CONFIG[userData.region];
    return (
      <div className="pb-24">
        {/* Header */}
        <div className="flex justify-between items-center mb-6">
           <div className="flex items-center gap-2">
             <div className="w-8 h-8 bg-[#ffab00] rounded-full flex items-center justify-center text-black font-bold">M</div>
             <span className="font-bold text-white tracking-wider">MONETA</span>
           </div>
           <div className="flex gap-3">
             <div className="bg-[#111a2e] border border-gray-700 px-3 py-1 rounded-full text-xs text-gray-300 flex items-center gap-1">
               {conf.flag} {conf.currency}
             </div>
             <Bell className="text-gray-400" size={20}/>
           </div>
        </div>

        {/* Hero Card (Balance) */}
        <div className="bg-gradient-to-br from-[#0f2027] via-[#203a43] to-[#2c5364] rounded-2xl p-6 border-b-4 border-[#00c853] shadow-lg mb-8 relative overflow-hidden">
           <div className="relative z-10 text-center">
             <p className="text-gray-400 text-xs uppercase tracking-widest mb-2">Saldo Disponible</p>
             <h2 className="text-4xl font-bold text-white mb-4">{conf.symbol} {userData.balance.toLocaleString('en-US', {minimumFractionDigits: 2})}</h2>
             <div className="flex justify-center gap-6 text-xs">
               <div className="text-gray-300">Inv: {conf.symbol} {userData.invested.toLocaleString()}</div>
               <div className="text-[#00c853]">Ganado: {conf.symbol} {userData.total_earned.toLocaleString()}</div>
             </div>
           </div>
        </div>

        {/* Action Hub */}
        <div className="grid grid-cols-3 gap-3 -mt-12 mb-8 px-2 relative z-20">
           <button onClick={() => setView('deposit')} className="bg-[#111a2e] border border-gray-700 p-4 rounded-2xl flex flex-col items-center gap-2 shadow-lg active:scale-95 transition-transform">
             <ArrowDownLeft className="text-blue-400" size={24}/>
             <span className="text-xs font-bold text-white">Depositar</span>
           </button>
           <button onClick={() => setView('invest')} className="bg-[#111a2e] border border-[#00c853] p-4 rounded-2xl flex flex-col items-center gap-2 shadow-lg shadow-green-900/20 active:scale-95 transition-transform">
             <TrendingUp className="text-[#00c853]" size={24}/>
             <span className="text-xs font-bold text-[#00c853]">Invertir</span>
           </button>
           <button onClick={() => setView('withdraw')} className="bg-[#111a2e] border border-gray-700 p-4 rounded-2xl flex flex-col items-center gap-2 shadow-lg active:scale-95 transition-transform">
             <ArrowUpRight className="text-orange-400" size={24}/>
             <span className="text-xs font-bold text-white">Retirar</span>
           </button>
        </div>

        {/* Referral Center */}
        <div className="bg-[#111a2e] border border-dashed border-[#ffab00] rounded-xl p-4 mb-8 text-center bg-[#ffab00]/5">
           <h3 className="text-[#ffab00] font-bold flex items-center justify-center gap-2 mb-2"><Users size={18}/> Gana 10% por Invitado</h3>
           <div className="bg-black/30 p-2 rounded-lg font-mono text-xl tracking-widest text-white mb-2 select-all">
             {userData.referral_code}
           </div>
           <button className="text-xs text-[#ffab00] underline" onClick={() => alert("Código copiado")}>Copiar Código</button>
        </div>

        {/* Transactions */}
        <h3 className="text-white font-bold mb-4 ml-1">Movimientos Recientes</h3>
        <div className="space-y-3">
          {transactions.map(tx => (
            <div key={tx.id} className="bg-[#111a2e] border border-gray-800 p-4 rounded-xl flex justify-between items-center">
              <div>
                <div className="font-bold text-white text-sm">{tx.type}</div>
                <div className="text-xs text-gray-500">{new Date(tx.date?.seconds * 1000).toLocaleDateString()}</div>
              </div>
              <div className="text-right">
                 <div className={`font-bold ${tx.type === 'WITHDRAW' || tx.type === 'INVEST' ? 'text-white' : 'text-[#00c853]'}`}>
                   {tx.type === 'WITHDRAW' || tx.type === 'INVEST' ? '-' : '+'} {conf.symbol} {tx.amount.toLocaleString()}
                 </div>
                 <div className={`text-[10px] ${tx.status === 'PENDING' ? 'text-[#ffab00]' : 'text-[#00c853]'}`}>{tx.status}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  const InvestView = () => {
    const conf = REGIONAL_CONFIG[userData.region];
    return (
      <div className="flex flex-col h-full">
        <div className="flex-1 flex flex-col items-center justify-center text-center p-6">
           <h2 className="text-2xl font-bold text-white mb-6">Invertir Capital</h2>
           <div className="bg-[#111a2e] border border-[#00c853] rounded-2xl p-8 w-full shadow-lg shadow-green-900/10">
              <h3 className="text-[#00c853] font-bold text-xl mb-1">PLAN PRO 5%</h3>
              <p className="text-gray-400 text-xs mb-6">Retorno diario garantizado por 30 días</p>

              <div className="mb-8">
                 <span className="text-5xl font-bold text-white">5.0%</span>
                 <p className="text-gray-500 text-xs mt-2">Profit cada 24 horas</p>
              </div>

              <div className="text-left mb-2 text-xs text-gray-400">Monto a Invertir ({conf.currency})</div>
              <input 
                type="number" 
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="0.00"
                className="w-full bg-[#080f1e] border border-gray-700 rounded-xl p-4 text-white text-center text-xl font-bold outline-none focus:border-[#00c853] mb-4"
              />
              <p className="text-gray-500 text-xs mb-6">Saldo: {conf.symbol} {userData.balance.toLocaleString()}</p>

              <button onClick={handleInvest} className="w-full bg-[#00c853] text-white font-bold py-4 rounded-xl">CONFIRMAR INVERSIÓN</button>
           </div>
        </div>
        <button onClick={() => setView('dashboard')} className="p-4 text-gray-500 text-sm">Cancelar</button>
      </div>
    );
  };

  const WithdrawView = () => {
    const conf = REGIONAL_CONFIG[userData.region];
    return (
      <div className="flex flex-col h-full">
        <div className="flex-1 flex flex-col items-center justify-center p-6">
           <h2 className="text-2xl font-bold text-white mb-6">Retirar Ganancias</h2>
           <div className="bg-[#111a2e] border border-gray-800 rounded-2xl p-8 w-full">
              <p className="text-gray-400 text-xs mb-1 text-center">Saldo Disponible</p>
              <h1 className="text-3xl font-bold text-white text-center mb-8">{conf.symbol} {userData.balance.toLocaleString()}</h1>

              <label className="text-xs text-[#00c853] mb-1 block">{conf.bank_label}</label>
              <input 
                type="text" 
                value={bankDetails}
                onChange={(e) => setBankDetails(e.target.value)}
                placeholder="Ingrese número de cuenta"
                className="w-full bg-[#080f1e] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#00c853] mb-4"
              />

              <label className="text-xs text-gray-400 mb-1 block">Monto a Retirar</label>
              <input 
                type="number" 
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="0.00"
                className="w-full bg-[#080f1e] border border-gray-700 rounded-xl p-3 text-white outline-none focus:border-[#00c853] mb-6"
              />

              <button onClick={handleWithdraw} className="w-full bg-[#00c853] text-white font-bold py-4 rounded-xl">SOLICITAR RETIRO</button>
           </div>
        </div>
        <button onClick={() => setView('dashboard')} className="p-4 text-gray-500 text-sm">Cancelar</button>
      </div>
    );
  };

  const AdminView = () => (
    <div className="p-6 pb-24">
      <div className="flex justify-between items-center mb-8">
        <h2 className="text-2xl font-bold text-white">Panel de Control</h2>
        <button onClick={() => { setView('auth'); setUser(null); }} className="text-red-500"><LogOut/></button>
      </div>

      <div className="bg-[#111a2e] rounded-xl p-4 border border-gray-800 mb-6">
         <h3 className="text-gray-400 text-xs uppercase mb-4">Retiros Pendientes</h3>
         {pendingWithdrawals.length === 0 ? (
           <p className="text-gray-600 text-sm text-center py-4">No hay solicitudes pendientes</p>
         ) : (
           <div className="space-y-4">
             {pendingWithdrawals.map(tx => {
               const conf = REGIONAL_CONFIG[tx.userId.split('-')[0]] || REGIONAL_CONFIG["CO"];
               return (
                 <div key={tx.id} className="bg-[#080f1e] p-4 rounded-lg border border-gray-700">
                   <div className="flex justify-between mb-2">
                     <span className="text-white font-bold">{tx.username}</span>
                     <span className="text-[#00c853] font-bold">{conf.symbol} {tx.amount.toLocaleString()}</span>
                   </div>
                   <div className="text-xs text-[#ffab00] mb-3">
                     Método: <span className="text-white">{tx.method}</span>
                   </div>
                   <button 
                     onClick={() => handleAdminApprove(tx.id, tx.userId, tx.amount)}
                     className="w-full bg-[#00c853]/20 text-[#00c853] py-2 rounded font-bold text-xs hover:bg-[#00c853] hover:text-white transition-colors"
                   >
                     APROBAR PAGO MANUALMENTE
                   </button>
                 </div>
               );
             })}
           </div>
         )}
      </div>
    </div>
  );

  // --- RENDER MAIN ---
  if (loading) return <div className="min-h-screen bg-[#080f1e] flex items-center justify-center text-[#00c853]">Cargando Moneta...</div>;

  return (
    <div className="min-h-screen bg-[#080f1e] font-sans text-white max-w-md mx-auto shadow-2xl overflow-hidden relative">
      {view === 'auth' && <AuthView />}

      {view !== 'auth' && (
        <>
          <div className="h-full overflow-y-auto p-4 custom-scrollbar">
            {view === 'dashboard' && <DashboardView />}
            {view === 'invest' && <InvestView />}
            {view === 'withdraw' && <WithdrawView />}
            {view === 'deposit' && <div className="p-8 text-center"><h2 className="text-xl font-bold mb-2">Depósito Manual</h2><p className="text-gray-400 text-sm">Contacte a soporte por WhatsApp para recargar saldo.</p><button onClick={()=>setView('dashboard')} className="mt-4 text-[#00c853]">Volver</button></div>}
            {view === 'admin' && <AdminView />}
          </div>

          {/* Bottom Nav (Solo usuarios no admin) */}
          {view !== 'admin' && (
            <div className="absolute bottom-0 left-0 w-full bg-[#111a2e] border-t border-gray-800 flex justify-around py-4">
              <button onClick={() => setView('dashboard')} className={`${view === 'dashboard' ? 'text-[#00c853]' : 'text-gray-500'} flex flex-col items-center gap-1`}>
                <Menu size={20}/>
                <span className="text-[10px]">Inicio</span>
              </button>
              <button onClick={() => setView('invest')} className={`${view === 'invest' ? 'text-[#00c853]' : 'text-gray-500'} flex flex-col items-center gap-1`}>
                <TrendingUp size={20}/>
                <span className="text-[10px]">Invertir</span>
              </button>
              <button onClick={() => setView('dashboard')} className="text-gray-500 flex flex-col items-center gap-1">
                <Users size={20}/>
                <span className="text-[10px]">Equipo</span>
              </button>
              <button onClick={() => {setUser(null); setView('auth');}} className="text-gray-500 flex flex-col items-center gap-1">
                <User size={20}/>
                <span className="text-[10px]">Perfil</span>
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}