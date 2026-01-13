import { useState } from "react";
import { useLocation } from "wouter";
import { useQuery, useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useToast } from "@/hooks/use-toast";
import { ArrowLeft, Minus } from "lucide-react";

export default function Withdraw() {
  const [, setLocation] = useLocation();
  const { toast } = useToast();
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("");

  const { data: dashData, isLoading: isDashLoading } = useQuery<any>({ 
    queryKey: ["/api/dashboard"] 
  });

  const withdrawMutation = useMutation({
    mutationFn: async () => {
      const res = await apiRequest("POST", "/api/withdraw", { 
        amount: parseFloat(amount), 
        method 
      });
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["/api/dashboard"] });
      toast({ title: "Solicitado", description: "Tu retiro ha sido procesado." });
      setLocation("/");
    },
    onError: (err: any) => {
      toast({ title: "Error", description: "No se pudo procesar el retiro", variant: "destructive" });
    }
  });

  if (isDashLoading) return <div className="p-8 text-white bg-[#080f1e] min-h-screen">Cargando...</div>;

  const { user, region } = dashData;

  return (
    <div className="min-h-screen bg-[#080f1e] text-white">
      <header className="p-4 border-b border-white/5 flex items-center justify-between sticky top-0 bg-[#080f1e] z-50">
        <Button variant="ghost" size="icon" onClick={() => setLocation("/")}>
          <ArrowLeft className="w-6 h-6" />
        </Button>
        <h1 className="font-bold tracking-widest uppercase text-sm">Retirar</h1>
        <div className="w-10"></div>
      </header>

      <div className="p-4 max-w-lg mx-auto space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        <Card className="bg-gradient-to-br from-[#1a253a] to-[#111a2e] border-white/5 p-6 text-center">
          <p className="text-white/40 text-xs font-bold uppercase tracking-widest mb-1">Disponible</p>
          <div className="text-3xl font-black text-[#00c853]">
            {region.symbol} {user.balance.toLocaleString()}
          </div>
        </Card>

        <Card className="bg-[#111a2e] border-white/5">
          <CardContent className="pt-6 space-y-6">
            <div className="space-y-2">
              <label className="text-white/40 text-xs font-bold uppercase">Monto a retirar ({region.symbol})</label>
              <Input
                type="number"
                placeholder={`Mínimo: ${region.min_withdraw}`}
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12"
              />
            </div>
            
            <div className="space-y-2">
              <label className="text-white/40 text-xs font-bold uppercase">Método de pago / Cuenta</label>
              <Input
                placeholder="Nequi, Plin, USDT Address, etc."
                value={method}
                onChange={(e) => setMethod(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12"
              />
            </div>

            <div className="bg-[#ff5252]/5 border border-[#ff5252]/20 p-4 rounded-xl space-y-2 text-xs">
              <p className="text-[#ff5252] font-bold uppercase tracking-widest">⚠️ Horario de Retiros</p>
              <p className="text-white/60">Lunes a Sábado: 10:00 AM - 5:00 PM (Hora Colombia)</p>
              <p className="text-white/60 italic">*Máximo un retiro por día.</p>
            </div>

            <Button
              className="w-full h-14 bg-[#2962ff] hover:bg-[#1565c0] text-white font-bold rounded-2xl shadow-lg"
              onClick={() => withdrawMutation.mutate()}
              disabled={withdrawMutation.isPending || !amount || !method}
            >
              {withdrawMutation.isPending ? "Procesando..." : "Confirmar Retiro"}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
