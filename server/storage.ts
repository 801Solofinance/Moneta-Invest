import { 
  assets, transactions, 
  type Asset, type InsertAsset, type Transaction, type InsertTransaction, 
  type PortfolioSummary 
} from "@shared/schema";
import { db } from "./db";
import { eq, sum, sql } from "drizzle-orm";

export interface IStorage {
  getAssets(): Promise<Asset[]>;
  getAsset(id: number): Promise<Asset | undefined>;
  createAsset(asset: InsertAsset): Promise<Asset>;
  updateAsset(id: number, asset: Partial<InsertAsset>): Promise<Asset>;
  deleteAsset(id: number): Promise<void>;
  
  getTransactions(): Promise<Transaction[]>;
  createTransaction(transaction: InsertTransaction): Promise<Transaction>;
  
  getPortfolioSummary(): Promise<PortfolioSummary>;
}

export class DatabaseStorage implements IStorage {
  async getAssets(): Promise<Asset[]> {
    return await db.select().from(assets).orderBy(assets.symbol);
  }

  async getAsset(id: number): Promise<Asset | undefined> {
    const [asset] = await db.select().from(assets).where(eq(assets.id, id));
    return asset;
  }

  async createAsset(insertAsset: InsertAsset): Promise<Asset> {
    const [asset] = await db.insert(assets).values(insertAsset).returning();
    return asset;
  }

  async updateAsset(id: number, update: Partial<InsertAsset>): Promise<Asset> {
    const [updated] = await db.update(assets)
      .set({ ...update, updatedAt: new Date() })
      .where(eq(assets.id, id))
      .returning();
    return updated;
  }

  async deleteAsset(id: number): Promise<void> {
    await db.delete(assets).where(eq(assets.id, id));
  }

  async getTransactions(): Promise<Transaction[]> {
    return await db.select().from(transactions).orderBy(sql`${transactions.date} DESC`);
  }

  async createTransaction(insertTransaction: InsertTransaction): Promise<Transaction> {
    const [transaction] = await db.insert(transactions).values(insertTransaction).returning();
    
    // Logic to update asset quantity/avgPrice could go here or be manual for MVP.
    // For MVP, we will assume the user manually updates the Asset or we implement a simple trigger.
    // Let's keep it simple: Just record transaction. User manually updates Asset quantity for now 
    // OR we can be smart. Let's be smart: Update the asset quantity.
    
    const asset = await this.getAsset(insertTransaction.assetId);
    if (asset) {
      let newQuantity = asset.quantity;
      if (insertTransaction.type === 'buy') {
        newQuantity += insertTransaction.quantity;
        // Simple avg price update (weighted average)
        // total cost = (oldQ * oldAvg) + (newQ * newPrice)
        // newAvg = total cost / (oldQ + newQ)
        const oldCost = asset.quantity * asset.avgPrice;
        const newCost = insertTransaction.quantity * insertTransaction.price;
        const newAvg = (oldCost + newCost) / newQuantity;
        
        await this.updateAsset(asset.id, { 
          quantity: newQuantity,
          avgPrice: newAvg
        });
      } else if (insertTransaction.type === 'sell') {
        newQuantity -= insertTransaction.quantity;
        // Selling doesn't change avg price per share, just quantity
        await this.updateAsset(asset.id, {
          quantity: newQuantity
        });
      }
    }

    return transaction;
  }

  async getPortfolioSummary(): Promise<PortfolioSummary> {
    const allAssets = await this.getAssets();
    
    let totalValue = 0;
    let totalCost = 0;
    
    for (const asset of allAssets) {
      totalValue += asset.quantity * asset.currentPrice;
      totalCost += asset.quantity * asset.avgPrice;
    }
    
    const totalGain = totalValue - totalCost;
    const totalGainPercent = totalCost > 0 ? (totalGain / totalCost) * 100 : 0;
    
    return {
      totalValue,
      totalCost,
      totalGain,
      totalGainPercent
    };
  }
}

export const storage = new DatabaseStorage();
