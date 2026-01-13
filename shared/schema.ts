import { pgTable, text, serial, integer, timestamp, doublePrecision } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";
import { relations } from "drizzle-orm";

export const assets = pgTable("assets", {
  id: serial("id").primaryKey(),
  symbol: text("symbol").notNull(),
  name: text("name").notNull(),
  quantity: doublePrecision("quantity").notNull().default(0),
  avgPrice: doublePrecision("avg_price").notNull().default(0),
  currentPrice: doublePrecision("current_price").notNull().default(0), // Manually updated for MVP
  updatedAt: timestamp("updated_at").defaultNow(),
});

export const transactions = pgTable("transactions", {
  id: serial("id").primaryKey(),
  assetId: integer("asset_id").notNull(),
  type: text("type").notNull(), // 'buy' or 'sell'
  quantity: doublePrecision("quantity").notNull(),
  price: doublePrecision("price").notNull(),
  date: timestamp("date").notNull().defaultNow(),
});

export const assetsRelations = relations(assets, ({ many }) => ({
  transactions: many(transactions),
}));

export const transactionsRelations = relations(transactions, ({ one }) => ({
  asset: one(assets, {
    fields: [transactions.assetId],
    references: [assets.id],
  }),
}));

export const insertAssetSchema = createInsertSchema(assets).omit({ id: true, updatedAt: true });
export const insertTransactionSchema = createInsertSchema(transactions).omit({ id: true });

export type Asset = typeof assets.$inferSelect;
export type InsertAsset = z.infer<typeof insertAssetSchema>;
export type Transaction = typeof transactions.$inferSelect;
export type InsertTransaction = z.infer<typeof insertTransactionSchema>;

// API Types
export type PortfolioSummary = {
  totalValue: number;
  totalCost: number;
  totalGain: number;
  totalGainPercent: number;
};
