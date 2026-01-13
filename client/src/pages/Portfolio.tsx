import Layout from "@/components/layout";
import { useAssets, useDeleteAsset } from "@/hooks/use-assets";
import { AddAssetDialog } from "@/components/AddAssetDialog";
import { RecordTransactionDialog } from "@/components/RecordTransactionDialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import { MoreHorizontal, Trash2, Edit2 } from "lucide-react";
import { useToast } from "@/hooks/use-toast";

export default function Portfolio() {
  const { data: assets, isLoading } = useAssets();
  const deleteAsset = useDeleteAsset();
  const { toast } = useToast();

  if (isLoading) {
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
            <h1 className="text-3xl font-display font-bold text-white">Portfolio Holdings</h1>
            <p className="text-muted-foreground mt-1">Manage your assets and track performance.</p>
          </div>
          <div className="flex gap-3">
            <RecordTransactionDialog />
            <AddAssetDialog />
          </div>
        </div>

        <div className="bg-card border border-border rounded-2xl overflow-hidden shadow-xl">
          <Table>
            <TableHeader>
              <TableRow className="bg-secondary/50 hover:bg-secondary/50 border-b border-border">
                <TableHead className="text-muted-foreground font-medium">Asset</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Price</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Balance</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Value</TableHead>
                <TableHead className="text-right text-muted-foreground font-medium">Return</TableHead>
                <TableHead className="w-[50px]"></TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {assets?.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center py-12 text-muted-foreground">
                    No assets found. Click "Add Asset" to get started.
                  </TableCell>
                </TableRow>
              ) : (
                assets?.map((asset) => {
                  const currentValue = asset.quantity * asset.currentPrice;
                  const totalCost = asset.quantity * asset.avgPrice;
                  const gain = currentValue - totalCost;
                  const gainPercent = totalCost > 0 ? (gain / totalCost) * 100 : 0;

                  return (
                    <TableRow key={asset.id} className="border-b border-border hover:bg-secondary/30 transition-colors">
                      <TableCell>
                        <div className="flex flex-col">
                          <span className="font-bold text-white text-base">{asset.symbol}</span>
                          <span className="text-xs text-muted-foreground">{asset.name}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex flex-col">
                          <span className="font-medium text-white">${asset.currentPrice.toFixed(2)}</span>
                          <span className="text-xs text-muted-foreground">Avg: ${asset.avgPrice.toFixed(2)}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-right text-white font-mono">
                        {asset.quantity.toFixed(4)}
                      </TableCell>
                      <TableCell className="text-right font-bold text-white">
                        ${currentValue.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className={`flex flex-col items-end ${gain >= 0 ? 'text-emerald-400' : 'text-red-400'}`}>
                          <span className="font-bold">
                            {gain >= 0 ? '+' : ''}${gain.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                          </span>
                          <span className="text-xs bg-card/50 px-1 rounded">
                            {gain >= 0 ? '+' : ''}{gainPercent.toFixed(2)}%
                          </span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button variant="ghost" size="icon" className="h-8 w-8 text-muted-foreground hover:text-white">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" className="bg-card border-border">
                            <DropdownMenuItem className="text-muted-foreground focus:text-white focus:bg-secondary cursor-pointer">
                              <Edit2 className="mr-2 h-4 w-4" /> Edit
                            </DropdownMenuItem>
                            <DropdownMenuItem 
                              className="text-red-400 focus:text-red-300 focus:bg-red-500/10 cursor-pointer"
                              onClick={() => deleteAsset.mutate(asset.id)}
                            >
                              <Trash2 className="mr-2 h-4 w-4" /> Delete
                            </DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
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
