import { useQuery, useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Bell, LogOut, Plus, Minus, User, TrendingUp, ShieldCheck } from "lucide-react";
import { useLocation, Link } from "wouter";
import { cn } from "@/lib/utils";

export default function Dashboard() {
  const [, setLocation] = useLocation();
  const { data: dashData, isLoading } = useQuery<any>({ 
    queryKey: ["/api/dashboard"] 
  });

  const logoutMutation = useMutation({
    mutationFn: async () => {
      await apiRequest("POST", "/api/logout");
    },
    onSuccess: () => {
      queryClient.setQueryData(["/api/me"], null);
      setLocation("/login");
    }
  });

  if (isLoading) return (
    <div className="flex h-screen items-center justify-center bg-[#080f1e]">
      <div className="w-12 h-12 border-4 border-[#00c853] border-t-transparent rounded-full animate-spin"></div>
    </div>
  );

  if (!dashData) return null;

  const { user, transactions, region } = dashData;

  return (
    <div className="min-h-screen bg-[#080f1e] text-white pb-24">
      <header className="px-6 py-4 flex justify-between items-center sticky top-0 bg-[#080f1e]/80 backdrop-blur-md z-50 border-b border-white/5">
        <span className="font-black text-2xl tracking-tighter text-[#00c853]">MONETAINVEST</span>
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" className="text-white/60">
            <Bell className="w-6 h-6" />
          </Button>
          {user.isAdmin && (
            <Link href="/admin">
              <Button size="icon" variant="ghost" className="text-[#ffab00] animate-pulse">
                <ShieldCheck className="w-6 h-6" />
              </Button>
            </Link>
          )}
          <Button 
            variant="ghost" 
            size="icon" 
            className="text-white/60"
            onClick={() => logoutMutation.mutate()}
          >
            <LogOut className="w-6 h-6" />
          </Button>
        </div>
      </header>

      <main className="px-6 py-6 max-w-lg mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
        <div className="space-y-1 text-center">
          <h2 className="text-white/40 text-xs font-bold uppercase tracking-widest flex items-center justify-center gap-2">
            Hola, {user.name} <span className="text-lg">{region.flag}</span>
          </h2>
        </div>

        <Card className="bg-gradient-to-br from-[#2962ff] to-[#1565c0] border-none rounded-[2rem] p-8 shadow-[0_20px_50px_rgba(41,98,255,0.25)] relative overflow-hidden group">
          <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -mr-16 -mt-16 blur-2xl transition-all group-hover:bg-white/20"></div>
          <div className="relative z-10 space-y-2 text-center">
            <div className="text-white/70 text-sm font-medium">Saldo Total</div>
            <div className="text-5xl font-black tracking-tighter tabular-nums">
              <span className="text-2xl mr-1 font-bold opacity-60">{region.symbol}</span>
              {user.balance.toLocaleString(undefined, { minimumFractionDigits: 2 })}
            </div>
            <div className="text-[10px] uppercase font-bold tracking-[0.2em] text-white/50 pt-2 flex items-center justify-center gap-1">
              <TrendingUp className="w-3 h-3 text-[#00c853]" /> Ganancias diarias automáticas
            </div>
          </div>
        </Card>

        <div className="grid grid-cols-2 gap-4">
          <Button 
            className="h-16 bg-[#00c853] hover:bg-[#00a846] text-white font-bold rounded-2xl text-lg flex items-center gap-3 shadow-lg shadow-[#00c853]/20"
            onClick={() => setLocation("/deposit")}
          >
            <Plus className="w-6 h-6" /> Recargar
          </Button>
          <Button 
            className="h-16 bg-[#2962ff] hover:bg-[#1565c0] text-white font-bold rounded-2xl text-lg flex items-center gap-3 shadow-lg shadow-[#2962ff]/20"
            onClick={() => setLocation("/withdraw")}
          >
            <Minus className="w-6 h-6" /> Retirar
          </Button>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <Card className="bg-[#111a2e] border-white/5 rounded-2xl p-5">
            <div className="text-white/40 text-[10px] uppercase font-bold tracking-widest mb-1">Invertido</div>
            <div className="text-xl font-bold tabular-nums">
              <span className="text-xs mr-1 opacity-50">{region.symbol}</span>
              {user.invested.toLocaleString()}
            </div>
          </Card>
          <Card className="bg-[#111a2e] border-white/5 rounded-2xl p-5">
            <div className="text-white/40 text-[10px] uppercase font-bold tracking-widest mb-1">Total Ganado</div>
            <div className="text-xl font-bold tabular-nums text-[#00c853]">
              <span className="text-xs mr-1 opacity-50">{region.symbol}</span>
              {user.totalEarned.toLocaleString()}
            </div>
          </Card>
        </div>
        
        <div className="space-y-4">
          <div className="flex justify-between items-center px-1">
            <h4 className="font-bold text-lg">Historial Reciente</h4>
            <Button variant="ghost" className="text-[#00c853] p-0 text-xs font-bold uppercase tracking-widest hover:bg-transparent">Ver todo</Button>
          </div>
          
          <div className="space-y-3">
            {transactions && transactions.length > 0 ? (
              transactions.map((tx: any) => (
                <Card key={tx.id} className="bg-[#111a2e] border-white/5 rounded-2xl p-4 transition-all hover:bg-[#1a253a]">
                  <div className="flex justify-between items-center">
                    <div className="flex items-center gap-3">
                      <div className={cn(
                        "w-10 h-10 rounded-full flex items-center justify-center",
                        tx.type === "DEPOSIT" ? "bg-[#00c853]/10 text-[#00c853]" : "bg-[#2962ff]/10 text-[#2962ff]"
                      )}>
                        {tx.type === "DEPOSIT" ? <Plus className="w-5 h-5" /> : <Minus className="w-5 h-5" />}
                      </div>
                      <div className="space-y-0.5">
                        <div className="font-bold text-sm">{tx.type}</div>
                        <div className="text-[10px] text-white/30 uppercase font-bold">{tx.method || "System"}</div>
                      </div>
                    </div>
                    <div className="text-right space-y-1">
                      <div className="font-bold tabular-nums">
                        {tx.type === "DEPOSIT" ? "+" : "-"}{region.symbol}{tx.amount}
                      </div>
                      <Badge variant="outline" className={cn(
                        "text-[10px] uppercase font-bold px-2 py-0 border-none",
                        tx.status === "APPROVED" ? "bg-[#00c853]/20 text-[#00c853]" : 
                        tx.status === "PENDING" ? "bg-[#ffab00]/20 text-[#ffab00]" : 
                        "bg-[#ff5252]/20 text-[#ff5252]"
                      )}>
                        {tx.status}
                      </Badge>
                    </div>
                  </div>
                </Card>
              ))
            ) : (
              <p className="text-center text-white/20 py-8 font-medium italic">Sin movimientos recientes.</p>
            )}
          </div>
        </div>
      </main>

      <nav className="fixed bottom-0 left-0 right-0 h-20 bg-[#0b1221]/90 backdrop-blur-xl border-t border-white/5 flex justify-around items-center px-6 z-50 rounded-t-[2.5rem] shadow-[0_-10px_40px_rgba(0,0,0,0.5)]">
        <NavItem icon={<TrendingUp className="w-6 h-6" />} label="Inicio" active />
        <NavItem icon={<Plus className="w-6 h-6" />} label="Recargar" onClick={() => setLocation("/deposit")} />
        <NavItem icon={<Minus className="w-6 h-6" />} label="Retirar" onClick={() => setLocation("/withdraw")} />
        <NavItem icon={<User className="w-6 h-6" />} label="Perfil" />
      </nav>
    </div>
  );
}

function NavItem({ icon, label, active = false, onClick }: { icon: React.ReactNode, label: string, active?: boolean, onClick?: () => void }) {
  return (
    <div 
      className={cn(
        "flex flex-col items-center gap-1 transition-all duration-300 cursor-pointer group",
        active ? "text-[#00c853]" : "text-white/30 hover:text-white/60"
      )}
      onClick={onClick}
    >
      <div className={cn(
        "p-2 rounded-xl transition-all",
        active ? "bg-[#00c853]/10" : "group-hover:bg-white/5"
      )}>
        {icon}
      </div>
      <span className="text-[10px] font-bold uppercase tracking-tighter">{label}</span>
    </div>
  );
}
