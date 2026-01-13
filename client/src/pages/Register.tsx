import { useState } from "react";
import { useLocation } from "wouter";
import { useMutation } from "@tanstack/react-query";
import { apiRequest, queryClient } from "@/lib/queryClient";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useToast } from "@/hooks/use-toast";

export default function Register() {
  const [, setLocation] = useLocation();
  const { toast } = useToast();
  const [formData, setFormData] = useState({
    username: "",
    password: "",
    name: "",
    phone: "",
    region: "CO",
    referral: ""
  });

  const registerMutation = useMutation({
    mutationFn: async () => {
      const res = await apiRequest("POST", "/api/register", formData);
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["/api/me"] });
      setLocation("/");
    },
    onError: (err: any) => {
      toast({ title: "Error", description: "Registration failed", variant: "destructive" });
    }
  });

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#080f1e] p-4 text-white">
      <div className="w-full max-w-md space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
        <div className="text-center">
          <h2 className="text-3xl font-bold text-[#00c853]">Registro</h2>
        </div>

        <Card className="border-white/5 bg-[#111a2e] text-white shadow-2xl">
          <CardContent className="space-y-4 pt-6">
            <Input
              placeholder="Nombre Completo"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              className="border-white/10 bg-[#1a253a] h-12"
            />
            <Input
              placeholder="Usuario"
              value={formData.username}
              onChange={(e) => setFormData({...formData, username: e.target.value})}
              className="border-white/10 bg-[#1a253a] h-12"
            />
            <Input
              placeholder="Teléfono"
              value={formData.phone}
              onChange={(e) => setFormData({...formData, phone: e.target.value})}
              className="border-white/10 bg-[#1a253a] h-12"
            />
            <Select 
              value={formData.region} 
              onValueChange={(val) => setFormData({...formData, region: val})}
            >
              <SelectTrigger className="border-white/10 bg-[#1a253a] h-12">
                <SelectValue placeholder="Seleccionar Región" />
              </SelectTrigger>
              <SelectContent className="bg-[#111a2e] border-white/10 text-white">
                <SelectItem value="CO">Colombia (COP)</SelectItem>
                <SelectItem value="PE">Perú (PEN)</SelectItem>
                <SelectItem value="DO">Rep. Dominicana (DOP)</SelectItem>
                <SelectItem value="MX">México (MXN)</SelectItem>
                <SelectItem value="USDT">Crypto (USDT)</SelectItem>
              </SelectContent>
            </Select>
            <Input
              type="password"
              placeholder="Contraseña"
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
              className="border-white/10 bg-[#1a253a] h-12"
            />
            <Input
              placeholder="Código de Referido (Opcional)"
              value={formData.referral}
              onChange={(e) => setFormData({...formData, referral: e.target.value})}
              className="border-white/10 bg-[#1a253a] h-12"
            />
            <Button
              className="w-full h-12 bg-[#00c853] hover:bg-[#00a846] text-white font-bold text-lg rounded-xl shadow-[0_4px_15px_rgba(0,200,83,0.3)]"
              onClick={() => registerMutation.mutate()}
              disabled={registerMutation.isPending}
            >
              {registerMutation.isPending ? "Registrando..." : "Registrarse"}
            </Button>
            
            <div className="text-center pt-2">
              <Button 
                variant="link" 
                className="text-[#00c853]"
                onClick={() => setLocation("/login")}
              >
                ¿Ya tienes cuenta? Entrar
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
