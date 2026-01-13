import { Switch, Route, Redirect } from "wouter";
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/not-found";
import { useQuery } from "@tanstack/react-query";

// Mocking some pages for now to ensure it loads
const Login = () => <div className="p-8">Login Page (WIP)</div>;
const Dashboard = () => <div className="p-8">Dashboard Page (WIP)</div>;

function Router() {
  const { data: user, isLoading } = useQuery({ 
    queryKey: ["/api/me"],
    retry: false
  });

  if (isLoading) return <div className="flex h-screen items-center justify-center">Loading...</div>;

  return (
    <Switch>
      <Route path="/login" component={Login} />
      <Route path="/">
        {!user ? <Redirect to="/login" /> : <Dashboard />}
      </Route>
      <Route component={NotFound} />
    </Switch>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Toaster />
        <Router />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
