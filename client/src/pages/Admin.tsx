import { useQuery, useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/hooks/use-toast";
import { ArrowLeft, CheckCircle, XCircle } from "lucide-react";
import { useLocation } from "wouter";

export default function Admin() {
  const [, setLocation] = useLocation();
  const { toast } = useToast();
  const { data: transactions, isLoading } = useQuery({ 
    queryKey: ["/api/admin/transactions"] 
  });

  const approveMutation = useMutation({
    mutationFn: async (id: number) => {
      await apiRequest("POST", `/api/admin/approve/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["/api/admin/transactions"] });
      toast({ title: "Approved", description: "Transaction approved successfully" });
    }
  });

  if (isLoading) return <div className="p-8 text-white bg-[#080f1e] min-h-screen">Cargando...</div>;

  const pending = transactions?.filter((t: any) => t.status === "PENDING") || [];

  return (
    <div className="min-h-screen bg-[#080f1e] text-white">
      <header className="p-4 border-b border-white/5 flex items-center justify-between sticky top-0 bg-[#080f1e] z-50">
        <Button variant="ghost" size="icon" onClick={() => setLocation("/")}>
          <ArrowLeft className="w-6 h-6" />
        </Button>
        <h1 className="text-[#ff5252] font-bold tracking-widest uppercase text-sm">Admin Panel</h1>
        <div className="w-10"></div>
      </header>

      <div className="p-4 max-w-2xl mx-auto space-y-6">
        <Card className="bg-[#111a2e] border-[#ff5252]/20 text-center p-6">
          <div className="text-4xl mb-2">👑</div>
          <div className="font-bold text-lg">MODO ADMINISTRADOR</div>
        </Card>

        <div className="space-y-4">
          <h3 className="text-xl font-bold px-1">Solicitudes Pendientes</h3>
          {pending.length === 0 ? (
            <div className="card text-center p-12 bg-[#111a2e] rounded-2xl border-white/5">
              <p className="text-white/40 font-medium">No hay solicitudes pendientes.</p>
            </div>
          ) : (
            pending.map((tx: any) => (
              <Card key={tx.id} className="bg-[#111a2e] border-white/5 overflow-hidden animate-in fade-in zoom-in duration-300">
                <CardContent className="p-4 space-y-4">
                  <div className="flex justify-between items-start">
                    <div className="space-y-1">
                      <span className="text-[#00c853] font-bold text-lg">{tx.username}</span>
                      <div className="text-xs text-white/40 uppercase tracking-tighter">{tx.type} ({tx.method})</div>
                    </div>
                    <Badge className="bg-[#ffab00] text-black font-bold">PENDIENTE</Badge>
                  </div>

                  <div className="bg-[#0d1626] p-3 rounded-xl border border-white/5">
                    <div className="text-2xl font-bold tracking-tight">${tx.amount}</div>
                    <div className="text-[10px] text-white/30 uppercase font-bold mt-1">Prueba: {tx.proof}</div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <Button 
                      className="bg-[#00c853] hover:bg-[#00a846] text-white font-bold rounded-xl h-12"
                      onClick={() => approveMutation.mutate(tx.id)}
                      disabled={approveMutation.isPending}
                    >
                      <CheckCircle className="w-4 h-4 mr-2" /> Aprobar
                    </Button>
                    <Button 
                      variant="destructive"
                      className="bg-[#ff5252] hover:bg-[#d32f2f] text-white font-bold rounded-xl h-12"
                    >
                      <XCircle className="w-4 h-4 mr-2" /> Rechazar
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
