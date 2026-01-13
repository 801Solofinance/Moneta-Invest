import { Switch, Route, Redirect } from "wouter";
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/not-found";
import { useQuery } from "@tanstack/react-query";
import Login from "@/pages/Login";
import Register from "@/pages/Register";
import Dashboard from "@/pages/Dashboard";
import Admin from "@/pages/Admin";
import Deposit from "@/pages/Deposit";
import Withdraw from "@/pages/Withdraw";

function Router() {
  const { data: user, isLoading } = useQuery<any>({ 
    queryKey: ["/api/me"],
    retry: false
  });

  if (isLoading) return (
    <div className="flex h-screen items-center justify-center bg-[#080f1e]">
      <div className="w-12 h-12 border-4 border-[#00c853] border-t-transparent rounded-full animate-spin"></div>
    </div>
  );

  return (
    <Switch>
      <Route path="/login" component={Login} />
      <Route path="/register" component={Register} />
      <Route path="/admin">
        {() => user?.isAdmin ? <Admin /> : <Redirect to="/" />}
      </Route>
      <Route path="/deposit">
        {() => !user ? <Redirect to="/login" /> : <Deposit />}
      </Route>
      <Route path="/withdraw">
        {() => !user ? <Redirect to="/login" /> : <Withdraw />}
      </Route>
      <Route path="/">
        {() => !user ? <Redirect to="/login" /> : <Dashboard />}
      </Route>
      <Route component={NotFound} />
    </Switch>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Router />
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
