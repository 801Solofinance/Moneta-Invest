import { useState } from "react";
import { useLocation } from "wouter";
import { useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useToast } from "@/hooks/use-toast";

export default function Login() {
  const [, setLocation] = useLocation();
  const { toast } = useToast();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");

  const loginMutation = useMutation({
    mutationFn: async () => {
      const res = await apiRequest("POST", "/api/login", { username, password });
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["/api/me"] });
      setLocation("/");
    },
    onError: () => {
      toast({ title: "Error", description: "Invalid credentials", variant: "destructive" });
    }
  });

  return (
    <div className="flex h-screen items-center justify-center bg-[#080f1e] p-4 text-white">
      <div className="w-full max-w-md space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        <div className="text-center">
          <h1 className="text-4xl font-bold tracking-tighter text-[#00c853]">MONETA</h1>
          <p className="text-muted-foreground mt-2 font-medium uppercase tracking-widest text-xs">Plataforma de Inversión</p>
        </div>

        <Card className="border-white/5 bg-[#111a2e] text-white shadow-2xl">
          <CardHeader>
            <CardTitle className="text-center text-xl font-semibold">Iniciar Sesión</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Input
                placeholder="Usuario"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12 focus:ring-[#00c853]"
              />
            </div>
            <div className="space-y-2">
              <Input
                type="password"
                placeholder="Contraseña"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="border-white/10 bg-[#1a253a] h-12 focus:ring-[#00c853]"
              />
            </div>
            <Button
              className="w-full h-12 bg-[#00c853] hover:bg-[#00a846] text-white font-bold text-lg rounded-xl shadow-[0_4px_15px_rgba(0,200,83,0.3)] transition-all active:scale-[0.98]"
              onClick={() => loginMutation.mutate()}
              disabled={loginMutation.isPending}
            >
              {loginMutation.isPending ? "Entrando..." : "Entrar"}
            </Button>
            
            <div className="text-center pt-2">
              <Button 
                variant="ghost" 
                className="text-[#00c853] hover:text-[#00e676] hover:bg-transparent"
                onClick={() => setLocation("/register")}
              >
                Crear Cuenta Nueva
              </Button>
            </div>
          </CardContent>
        </Card>

        <footer className="text-center pt-8">
          <p className="text-white/30 text-[10px] uppercase font-bold tracking-[0.2em]">
            System Admin: @CHARLESMARTINELI
          </p>
        </footer>
      </div>
    </div>
  );
}
