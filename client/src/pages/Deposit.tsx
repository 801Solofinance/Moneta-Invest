import { useState } from "react";
import { useLocation } from "wouter";
import { useQuery, useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useToast } from "@/hooks/use-toast";
import { ArrowLeft, Plus, Wallet, ShieldCheck } from "lucide-react";

export default function Deposit() {
  const [, setLocation] = useLocation();
  const { toast } = useToast();
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("USDT");
  const [proof, setProof] = useState("");

  const { data: dashData, isLoading: isDashLoading } = useQuery<any>({ 
    queryKey: ["/api/dashboard"] 
  });

  const depositMutation = useMutation({
    mutationFn: async () => {
      const res = await apiRequest("POST", "/api/deposit", { 
        amount: parseFloat(amount), 
        method, 
        proof 
      });
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["/api/dashboard"] });
      toast({ title: "Enviado", description: "Solicitud de recarga enviada al Admin." });
      setLocation("/");
    },
    onError: () => {
      toast({ title: "Error", description: "No se pudo procesar la recarga", variant: "destructive" });
    }
  });

  if (isDashLoading) return <div className="p-8 text-white bg-[#080f1e] min-h-screen">Cargando...</div>;

  const { region, crypto } = dashData;

  return (
    <div className="min-h-screen bg-[#080f1e] text-white">
      <header className="p-4 border-b border-white/5 flex items-center justify-between sticky top-0 bg-[#080f1e] z-50">
        <Button variant="ghost" size="icon" onClick={() => setLocation("/")}>
          <ArrowLeft className="w-6 h-6" />
        </Button>
        <h1 className="font-bold tracking-widest uppercase text-sm">Recargar</h1>
        <div className="w-10"></div>
      </header>

      <div className="p-4 max-w-lg mx-auto space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        {region.show_bank && (
          <Card className="bg-[#111a2e] border-[#00c853]/20 overflow-hidden">
            <CardHeader className="pb-2">
              <CardTitle className="text-[#00c853] flex items-center gap-2 text-lg">
                <ShieldCheck className="w-5 h-5" /> Transferencia Bancaria
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1">
                <p className="text-white/40 text-[10px] uppercase font-bold">Banco/App</p>
                <p className="font-bold">{region.bank_info.bank_name}</p>
              </div>
              <div className="space-y-1">
                <p className="text-white/40 text-[10px] uppercase font-bold">Titular</p>
                <p className="font-bold">{region.bank_info.holder}</p>
              </div>
              <div className="bg-[#0d1626] p-4 rounded-xl border border-white/5">
                <p className="text-white/40 text-[10px] uppercase font-bold mb-1">Cuenta / Número</p>
                <p className="text-xl font-bold tracking-tight text-[#00c853]">{region.bank_info.account}</p>
              </div>
            </CardContent>
          </Card>
        )}

        <Card className="bg-[#111a2e] border-white/5">
          <CardHeader className="pb-2">
            <CardTitle className="text-[#00c853] flex items-center gap-2 text-lg">
              <Wallet className="w-5 h-5" /> USDT (Global)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="bg-[#0d1626] p-4 rounded-xl border border-white/5 font-mono text-xs break-all">
              {crypto.address}
            </div>
            <p className="text-[#ff5252] text-[10px] font-bold uppercase tracking-tighter">
              Red: {crypto.network}
            </p>
          </CardContent>
        </Card>

        <Card className="bg-[#111a2e] border-white/5">
          <CardContent className="pt-6 space-y-4">
            <h3 className="font-bold text-lg mb-2">Reportar Pago</h3>
            <div className="space-y-2">
              <label className="text-white/40 text-xs font-bold uppercase">Monto ({region.symbol})</label>
              <Input
                type="number"
                placeholder="0.00"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12"
              />
            </div>
            <div className="space-y-2">
              <label className="text-white/40 text-xs font-bold uppercase">Comprobante / ID</label>
              <Input
                placeholder="ID de Transacción"
                value={proof}
                onChange={(e) => setProof(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12"
              />
            </div>
            <Button
              className="w-full h-14 bg-[#00c853] hover:bg-[#00a846] text-white font-bold rounded-2xl shadow-lg"
              onClick={() => depositMutation.mutate()}
              disabled={depositMutation.isPending || !amount || !proof}
            >
              {depositMutation.isPending ? "Procesando..." : "Confirmar Recarga"}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
