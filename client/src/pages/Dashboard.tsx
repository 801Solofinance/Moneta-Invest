import Layout from "@/components/layout";
import { usePortfolioSummary } from "@/hooks/use-portfolio";
import { PortfolioChart } from "@/components/PortfolioChart";
import { AllocationChart } from "@/components/AllocationChart";
import { TrendingUp, TrendingDown, DollarSign, Wallet } from "lucide-react";
import { AddAssetDialog } from "@/components/AddAssetDialog";

function StatCard({ title, value, subtext, icon: Icon, trend }: any) {
  return (
    <div className="glass-card p-6 rounded-2xl relative overflow-hidden group hover:-translate-y-1 transition-transform duration-300">
      <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:opacity-20 transition-opacity">
        <Icon className="w-24 h-24" />
      </div>
      <div className="relative z-10">
        <p className="text-sm font-medium text-muted-foreground mb-1">{title}</p>
        <h3 className="text-2xl font-bold font-display text-white">{value}</h3>
        <div className="flex items-center gap-2 mt-2">
          {trend && (
            <span className={`text-xs font-bold px-1.5 py-0.5 rounded ${trend > 0 ? 'bg-emerald-500/10 text-emerald-400' : 'bg-red-500/10 text-red-400'}`}>
              {trend > 0 ? '+' : ''}{trend}%
            </span>
          )}
          <span className="text-xs text-muted-foreground">{subtext}</span>
        </div>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { data: summary, isLoading } = usePortfolioSummary();

  if (isLoading) {
    return (
      <Layout>
        <div className="animate-pulse space-y-8">
          <div className="h-8 w-48 bg-card rounded" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="h-32 bg-card rounded-2xl" />
            <div className="h-32 bg-card rounded-2xl" />
            <div className="h-32 bg-card rounded-2xl" />
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="h-80 lg:col-span-2 bg-card rounded-2xl" />
            <div className="h-80 bg-card rounded-2xl" />
          </div>
        </div>
      </Layout>
    );
  }

  const totalValue = summary?.totalValue || 0;
  const totalCost = summary?.totalCost || 0;
  const totalGain = summary?.totalGain || 0;
  const gainPercent = summary?.totalGainPercent || 0;

  return (
    <Layout>
      <div className="space-y-8">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-display font-bold text-white">Dashboard</h1>
            <p className="text-muted-foreground mt-1">Welcome back, here's your portfolio overview.</p>
          </div>
          <AddAssetDialog />
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <StatCard 
            title="Total Balance" 
            value={`$${totalValue.toLocaleString(undefined, { minimumFractionDigits: 2 })}`}
            trend={gainPercent.toFixed(2)}
            subtext="all time return"
            icon={Wallet}
          />
          <StatCard 
            title="Total Gain/Loss" 
            value={`$${Math.abs(totalGain).toLocaleString(undefined, { minimumFractionDigits: 2 })}`}
            trend={null}
            subtext={totalGain >= 0 ? "Profit" : "Loss"}
            icon={totalGain >= 0 ? TrendingUp : TrendingDown}
          />
          <StatCard 
            title="Total Invested" 
            value={`$${totalCost.toLocaleString(undefined, { minimumFractionDigits: 2 })}`}
            subtext="capital deployed"
            icon={DollarSign}
          />
        </div>

        {/* Charts Section */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <PortfolioChart />
          </div>
          <div>
            <AllocationChart />
          </div>
        </div>
      </div>
    </Layout>
  );
}
