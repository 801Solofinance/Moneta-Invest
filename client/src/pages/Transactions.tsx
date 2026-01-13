import Layout from "@/components/layout";
import { useTransactions } from "@/hooks/use-transactions";
import { useAssets } from "@/hooks/use-assets";
import { RecordTransactionDialog } from "@/components/RecordTransactionDialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { format } from "date-fns";

export default function Transactions() {
  const { data: transactions, isLoading: loadingTx } = useTransactions();
  const { data: assets } = useAssets();

  // Helper to get asset symbol
  const getAssetSymbol = (id: number) => {
    return assets?.find(a => a.id === id)?.symbol || 'Unknown';
  };

  if (loadingTx) {
    return (
      <Layout>
        <div className="animate-pulse space-y-6">
          <div className="h-8 w-48 bg-card rounded" />
          <div className="h-64 bg-card rounded-2xl" />
        </div>
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-display font-bold text-white">Transactions</h1>
            <p className="text-muted-foreground mt-1">History of your trading activity.</p>
          </div>
          <RecordTransactionDialog />
        </div>

        <div className="bg-card border border-border rounded-2xl overflow-hidden shadow-xl">
          <Table>
            <TableHeader>
              <TableRow className="bg-secondary/50 hover:bg-secondary/50 border-b border-border">
                <TableHead className="text-muted-foreground font-medium">Date</TableHead>
                <TableHead className="text-muted-foreground font-medium">Type</TableHead>
                <TableHead className="text-muted-foreground font-medium">Asset</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Quantity</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Price</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Total</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {transactions?.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center py-12 text-muted-foreground">
                    No transactions found. Record one to see it here.
                  </TableCell>
                </TableRow>
              ) : (
                transactions?.map((tx) => {
                  const total = tx.quantity * tx.price;
                  return (
                    <TableRow key={tx.id} className="border-b border-border hover:bg-secondary/30 transition-colors">
                      <TableCell className="text-white">
                        {format(new Date(tx.date), "MMM d, yyyy")}
                      </TableCell>
                      <TableCell>
                        <span className={`px-2 py-1 rounded text-xs font-bold uppercase ${
                          tx.type === 'buy' 
                            ? 'bg-emerald-500/10 text-emerald-400' 
                            : 'bg-red-500/10 text-red-400'
                        }`}>
                          {tx.type}
                        </span>
                      </TableCell>
                      <TableCell className="font-medium text-white">
                        {getAssetSymbol(tx.assetId)}
                      </TableCell>
                      <TableCell className="text-right text-muted-foreground font-mono">
                        {tx.quantity}
                      </TableCell>
                      <TableCell className="text-right text-muted-foreground">
                        ${tx.price.toFixed(2)}
                      </TableCell>
                      <TableCell className="text-right font-bold text-white">
                        ${total.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </div>
      </div>
    </Layout>
  );
}
