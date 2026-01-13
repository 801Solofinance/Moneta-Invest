import { pgTable, text, serial, integer, timestamp, doublePrecision, boolean } from "drizzle-orm/pg-core";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";
import { relations } from "drizzle-orm";

export const users = pgTable("users", {
  id: serial("id").primaryKey(),
  username: text("username").notNull().unique(),
  password: text("password").notNull(),
  phone: text("phone"),
  name: text("name").notNull(),
  region: text("region").notNull().default("CO"),
  balance: doublePrecision("balance").notNull().default(0),
  bonusLocked: doublePrecision("bonus_locked").notNull().default(100.0),
  vipLevel: integer("vip_level").notNull().default(0),
  referralCode: text("referral_code").unique(),
  referredBy: integer("referred_by"), // ID of the user who referred this user
  isAdmin: boolean("is_admin").notNull().default(false),
  invested: doublePrecision("invested").notNull().default(0),
  totalEarned: doublePrecision("total_earned").notNull().default(0),
});

export const transactions = pgTable("transactions", {
  id: serial("id").primaryKey(),
  userId: integer("user_id").notNull(),
  username: text("username"),
  type: text("type").notNull(), // 'DEPOSIT', 'WITHDRAW', 'ROI', 'COMMISSION'
  amount: doublePrecision("amount").notNull(),
  method: text("method"), 
  proof: text("proof"),
  status: text("status").notNull().default("PENDING"), // 'PENDING', 'APPROVED', 'REJECTED'
  date: timestamp("date").notNull().defaultNow(),
});

export const investments = pgTable("investments", {
  id: serial("id").primaryKey(),
  userId: integer("user_id").notNull(),
  amount: doublePrecision("amount").notNull(),
  roi: doublePrecision("roi").notNull(), // e.g., 4.5 for 4.5%
  status: text("status").notNull().default("ACTIVE"), // 'ACTIVE', 'COMPLETED'
  daysRemaining: integer("days_remaining").notNull().default(100),
  lastRoiDate: timestamp("last_roi_date").defaultNow(),
  date: timestamp("date").notNull().defaultNow(),
});

export const usersRelations = relations(users, ({ many, one }) => ({
  investments: many(investments),
  transactions: many(transactions),
  referrer: one(users, {
    fields: [users.referredBy],
    references: [users.id],
    relationName: "referrals"
  }),
  referrals: many(users, { relationName: "referrals" }),
}));

export const transactionsRelations = relations(transactions, ({ one }) => ({
  user: one(users, {
    fields: [transactions.userId],
    references: [users.id],
  }),
}));

export const investmentsRelations = relations(investments, ({ one }) => ({
  user: one(users, {
    fields: [investments.userId],
    references: [users.id],
  }),
}));

export const insertUserSchema = createInsertSchema(users).omit({ id: true });
export const insertTransactionSchema = createInsertSchema(transactions).omit({ id: true, date: true });
export const insertInvestmentSchema = createInsertSchema(investments).omit({ id: true, date: true, lastRoiDate: true });

export type User = typeof users.$inferSelect;
export type InsertUser = z.infer<typeof insertUserSchema>;
export type Transaction = typeof transactions.$inferSelect;
export type InsertTransaction = z.infer<typeof insertTransactionSchema>;
export type Investment = typeof investments.$inferSelect;
export type InsertInvestment = z.infer<typeof insertInvestmentSchema>;
