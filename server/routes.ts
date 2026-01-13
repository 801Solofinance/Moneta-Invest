import type { Express } from "express";
import type { Server } from "http";
import { storage } from "./storage";
import { z } from "zod";
import session from "express-session";
import MemoryStore from "memorystore";
import { insertUserSchema, insertInvestmentSchema } from "@shared/schema";

const SessionStore = MemoryStore(session);

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  
  app.use(session({
    cookie: { maxAge: 86400000 },
    store: new SessionStore({ checkPeriod: 86400000 }),
    resave: false,
    saveUninitialized: false,
    secret: process.env.SESSION_SECRET || "moneta-master-key"
  }));

  const REGIONAL_CONFIG: Record<string, any> = {
    "CO": { name: "Colombia", currency: "COP", symbol: "$", min_recharge: 40000, min_withdraw: 10000, 
           bank_info: { bank_name: "Nequi", holder: "Jose Jimenez", account: "00100007120", type: "Movil" }},
    "PE": { name: "Peru", currency: "PEN", symbol: "S/.", min_recharge: 40, min_withdraw: 10.5,
           bank_info: { bank_name: "Plin", holder: "CASTILLO BLAYDER", account: "953401571", type: "Movil" }},
    "DO": { name: "Dominican Rep.", currency: "DOP", symbol: "RD$", min_recharge: 1000, min_withdraw: 300 },
    "MX": { name: "Mexico", currency: "MXN", symbol: "$", min_recharge: 200, min_withdraw: 100 },
    "USDT": { name: "Crypto", currency: "USDT", symbol: "₮", min_recharge: 10, min_withdraw: 3 }
  };

  const CRYPTO_WALLET = {
    network: "USDT (BEP20)",
    address: "0xa1b498b062bc8fe0fdb6b6633519e7970e5f7eb8"
  };

  // Auth
  app.post("/api/login", async (req, res) => {
    const { username, password } = req.body;
    const user = await storage.getUserByUsername(username);
    if (!user || user.password !== password) {
      return res.status(401).json({ message: "Invalid credentials" });
    }
    (req.session as any).userId = user.id;
    (req.session as any).isAdmin = user.isAdmin;
    res.json(user);
  });

  app.post("/api/register", async (req, res) => {
    try {
      const data = insertUserSchema.parse(req.body);
      const existing = await storage.getUserByUsername(data.username);
      if (existing) return res.status(400).json({ message: "User exists" });
      
      let referredBy = null;
      if (req.body.referral) {
        const referrer = await storage.getUserByReferralCode(req.body.referral);
        if (referrer) referredBy = referrer.id;
      }

      const user = await storage.createUser({
        ...data,
        referredBy,
        balance: 0, bonusLocked: 100, vipLevel: 0,
        referralCode: `REF${Math.floor(Math.random() * 90000) + 10000}`,
        isAdmin: false, invested: 0, totalEarned: 0
      });
      (req.session as any).userId = user.id;
      res.status(201).json(user);
    } catch (e) {
      res.status(400).json({ message: "Registration failed" });
    }
  });

  app.get("/api/me", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Unauthorized" });
    const user = await storage.getUserById(userId);
    res.json(user);
  });

  app.get("/api/dashboard", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Unauthorized" });
    const user = await storage.getUserById(userId);
    const transactions = await storage.getTransactions(userId);
    const region = REGIONAL_CONFIG[user!.region] || REGIONAL_CONFIG["CO"];
    res.json({ user, transactions: transactions.slice(0, 5), region, crypto: CRYPTO_WALLET });
  });

  app.post("/api/deposit", async (req, res) => {
    const userId = (req.session as any).userId;
    const { amount, method, proof } = req.body;
    const user = await storage.getUserById(userId!);
    
    const tx = await storage.createTransaction({
      userId: userId!,
      username: user?.username,
      type: "DEPOSIT",
      amount,
      method,
      proof,
      status: "PENDING"
    });

    // Simple Referral Logic: if this is their first approved recharge, we could give bonus.
    // But usually commission is on approval.
    res.status(201).json(tx);
  });

  app.post("/api/withdraw", async (req, res) => {
    const userId = (req.session as any).userId;
    const { amount, method } = req.body;
    const user = await storage.getUserById(userId!);
    const region = REGIONAL_CONFIG[user!.region];

    // Time Check: Monday to Saturday, 10 AM - 5 PM (UTC-5)
    const now = new Date();
    const colombiaTime = new Date(now.toLocaleString("en-US", {timeZone: "America/Bogota"}));
    const day = colombiaTime.getDay(); // 0-6 (0 is Sunday)
    const hour = colombiaTime.getHours();

    if (day === 0) return res.status(400).json({ message: "No withdrawals on Sundays" });
    if (hour < 10 || hour >= 17) return res.status(400).json({ message: "Withdrawals only between 10 AM and 5 PM" });
    if (amount < region.min_withdraw) return res.status(400).json({ message: `Min withdrawal is ${region.symbol}${region.min_withdraw}` });
    if (amount > user!.balance) return res.status(400).json({ message: "Insufficient balance" });

    // Deduct immediately for withdrawal request
    await storage.updateUserBalance(userId!, user!.balance - amount);
    const tx = await storage.createTransaction({
      userId: userId!,
      username: user?.username,
      type: "WITHDRAW",
      amount,
      method,
      status: "PENDING"
    });
    res.json(tx);
  });

  app.post("/api/invest", async (req, res) => {
    const userId = (req.session as any).userId;
    const { amount, roi } = req.body; // roi is 4.5 or 2.5
    const user = await storage.getUserById(userId!);

    if (amount > user!.balance) return res.status(400).json({ message: "Insufficient balance" });
    
    await storage.updateUserBalance(userId!, user!.balance - amount);
    const inv = await storage.createInvestment({
      userId: userId!,
      amount,
      roi,
      status: "ACTIVE",
      daysRemaining: 100
    });
    res.json(inv);
  });

  // Admin Actions
  app.get("/api/admin/transactions", async (req, res) => {
    if (!(req.session as any).isAdmin) return res.status(403).json({ message: "Forbidden" });
    const txs = await storage.getTransactions();
    res.json(txs);
  });

  app.post("/api/admin/approve/:id", async (req, res) => {
    if (!(req.session as any).isAdmin) return res.status(403).json({ message: "Forbidden" });
    const txId = parseInt(req.params.id);
    const tx = await storage.getTransaction(txId);
    if (!tx || tx.status !== "PENDING") return res.status(404).json({ message: "Invalid transaction" });

    await storage.updateTransactionStatus(txId, "APPROVED");
    const user = await storage.getUserById(tx.userId);
    
    if (tx.type === "DEPOSIT") {
      await storage.updateUserBalance(tx.userId, user!.balance + tx.amount);
      
      // Referral commission (10% on recharge for simplicity)
      if (user?.referredBy) {
        const referrer = await storage.getUserById(user.referredBy);
        if (referrer) {
          const comm = tx.amount * 0.1;
          await storage.updateUserBalance(referrer.id, referrer.balance + comm, comm);
          await storage.createTransaction({
            userId: referrer.id,
            username: referrer.username,
            type: "COMMISSION",
            amount: comm,
            status: "APPROVED"
          });
        }
      }
    }
    res.json({ success: true });
  });

  // Automated ROI Task (Mock Trigger)
  app.post("/api/cron/roi", async (req, res) => {
    // In real app, this is a cron job. Here we can trigger it manually for testing.
    const activeInvs = await storage.getActiveInvestments();
    for (const inv of activeInvs) {
      const dailyEarn = inv.amount * (inv.roi / 100);
      const user = await storage.getUserById(inv.userId);
      if (user) {
        await storage.updateUserBalance(user.id, user.balance + dailyEarn, dailyEarn);
        await storage.createTransaction({
          userId: user.id,
          username: user.username,
          type: "ROI",
          amount: dailyEarn,
          status: "APPROVED"
        });
        const nextDays = inv.daysRemaining - 1;
        await storage.updateInvestment(inv.id, { 
          daysRemaining: nextDays,
          status: nextDays <= 0 ? "COMPLETED" : "ACTIVE",
          lastRoiDate: new Date()
        });
      }
    }
    res.json({ success: true });
  });

  await seedDatabase();
  return httpServer;
}

async function seedDatabase() {
  const admin = await storage.getUserByUsername("admin");
  if (!admin) {
    await storage.createUser({
      username: "admin",
      password: "123",
      name: "Charles Martineli",
      region: "CO",
      balance: 1500000.0,
      isAdmin: true,
      phone: "555-0123",
      bonusLocked: 0,
      vipLevel: 5,
      referralCode: "MASTER"
    });
  }
}
