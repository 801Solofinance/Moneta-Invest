import { users, transactions, investments, type User, type InsertUser, type Transaction, type InsertTransaction, type Investment, type InsertInvestment } from "@shared/schema";
import { db } from "./db";
import { eq, and, sql } from "drizzle-orm";

export interface IStorage {
  getUserByUsername(username: string): Promise<User | undefined>;
  getUserById(id: number): Promise<User | undefined>;
  getUserByReferralCode(code: string): Promise<User | undefined>;
  createUser(user: InsertUser): Promise<User>;
  updateUserBalance(id: number, newBalance: number, earnedIncrement?: number): Promise<void>;
  
  getTransactions(userId?: number): Promise<Transaction[]>;
  getTransaction(id: number): Promise<Transaction | undefined>;
  createTransaction(transaction: InsertTransaction): Promise<Transaction>;
  updateTransactionStatus(id: number, status: string): Promise<Transaction>;
  
  getInvestments(userId: number): Promise<Investment[]>;
  getActiveInvestments(): Promise<Investment[]>;
  createInvestment(investment: InsertInvestment): Promise<Investment>;
  updateInvestment(id: number, update: Partial<Investment>): Promise<void>;
}

export class DatabaseStorage implements IStorage {
  async getUserByUsername(username: string): Promise<User | undefined> {
    const [user] = await db.select().from(users).where(eq(users.username, username));
    return user;
  }

  async getUserById(id: number): Promise<User | undefined> {
    const [user] = await db.select().from(users).where(eq(users.id, id));
    return user;
  }

  async getUserByReferralCode(code: string): Promise<User | undefined> {
    const [user] = await db.select().from(users).where(eq(users.referralCode, code));
    return user;
  }

  async createUser(insertUser: InsertUser): Promise<User> {
    const [user] = await db.insert(users).values(insertUser).returning();
    return user;
  }

  async updateUserBalance(id: number, newBalance: number, earnedIncrement: number = 0): Promise<void> {
    await db.update(users)
      .set({ 
        balance: newBalance,
        totalEarned: sql`${users.totalEarned} + ${earnedIncrement}`
      })
      .where(eq(users.id, id));
  }

  async getTransactions(userId?: number): Promise<Transaction[]> {
    if (userId) {
      return await db.select().from(transactions).where(eq(transactions.userId, userId)).orderBy(sql`${transactions.date} DESC`);
    }
    return await db.select().from(transactions).orderBy(sql`${transactions.date} DESC`);
  }

  async getTransaction(id: number): Promise<Transaction | undefined> {
    const [tx] = await db.select().from(transactions).where(eq(transactions.id, id));
    return tx;
  }

  async createTransaction(insertTransaction: InsertTransaction): Promise<Transaction> {
    const [transaction] = await db.insert(transactions).values(insertTransaction).returning();
    return transaction;
  }

  async updateTransactionStatus(id: number, status: string): Promise<Transaction> {
    const [updated] = await db.update(transactions)
      .set({ status })
      .where(eq(transactions.id, id))
      .returning();
    return updated;
  }

  async getInvestments(userId: number): Promise<Investment[]> {
    return await db.select().from(investments).where(eq(investments.userId, userId));
  }

  async getActiveInvestments(): Promise<Investment[]> {
    return await db.select().from(investments).where(eq(investments.status, "ACTIVE"));
  }

  async createInvestment(insertInvestment: InsertInvestment): Promise<Investment> {
    const [investment] = await db.insert(investments).values(insertInvestment).returning();
    // Update user invested total
    await db.update(users)
      .set({ invested: sql`${users.invested} + ${insertInvestment.amount}` })
      .where(eq(users.id, insertInvestment.userId));
    return investment;
  }

  async updateInvestment(id: number, update: Partial<Investment>): Promise<void> {
    await db.update(investments).set(update).where(eq(investments.id, id));
  }
}

export const storage = new DatabaseStorage();
