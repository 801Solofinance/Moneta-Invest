import type { Express } from "express";
import type { Server } from "http";
import { storage } from "./storage";
import { z } from "zod";
import session from "express-session";
import MemoryStore from "memorystore";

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
    "CO": { name: "Colombia", currency: "COP", symbol: "$", show_bank: true, 
           bank_info: { bank_name: "Bancolombia", holder: "Jose Jimenez", account: "00100007120", type: "Ahorro" }},
    "PE": { name: "Peru", currency: "PEN", symbol: "S/.", show_bank: true, 
           bank_info: { bank_name: "Plin", holder: "CASTILLO BLAYDER", account: "953401571", type: "Movil" }},
    "DO": { name: "Dominican Rep.", currency: "DOP", symbol: "RD$", show_bank: false, bank_info: null },
    "MX": { name: "Mexico", currency: "MXN", symbol: "$", show_bank: false, bank_info: null }
  };

  const CRYPTO_WALLET = {
    network: "USDT (BEP20)",
    address: "0xa1b498b062bc8fe0fdb6b6633519e7970e5f7eb8"
  };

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
      const { username, password, name, phone, region } = req.body;
      const existing = await storage.getUserByUsername(username);
      if (existing) return res.status(400).json({ message: "User exists" });
      
      const user = await storage.createUser({
        username, password, name, phone, region,
        balance: 0, bonusLocked: 100, vipLevel: 0,
        referralCode: `REF${Math.floor(Math.random() * 90000) + 10000}`,
        isAdmin: false, invested: 0, totalEarned: 0
      });
      res.status(201).json(user);
    } catch (e) {
      res.status(400).json({ message: "Registration failed" });
    }
  });

  app.get("/api/me", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Unauthorized" });
    const user = await storage.getUserById(userId);
    if (!user) return res.status(404).json({ message: "User not found" });
    res.json(user);
  });

  app.get("/api/dashboard", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Unauthorized" });
    
    const user = await storage.getUserById(userId);
    if (!user) return res.status(404).json({ message: "User not found" });
    
    const transactions = await storage.getTransactions(userId);
    const region = REGIONAL_CONFIG[user.region] || REGIONAL_CONFIG["CO"];
    
    res.json({ user, transactions: transactions.slice(-5), region, crypto: CRYPTO_WALLET });
  });

  app.post("/api/deposit", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Unauthorized" });
    
    const user = await storage.getUserById(userId);
    const { amount, method, proof } = req.body;
    
    const tx = await storage.createTransaction({
      userId,
      username: user?.username,
      type: "DEPOSIT",
      amount,
      method,
      proof,
      status: "PENDING"
    });
    res.status(201).json(tx);
  });

  app.get("/api/admin/pending", async (req, res) => {
    if (!(req.session as any).isAdmin) return res.status(403).json({ message: "Forbidden" });
    const txs = await storage.getTransactions();
    res.json(txs.filter(t => t.status === "PENDING"));
  });

  app.post("/api/admin/action/:id/:action", async (req, res) => {
    if (!(req.session as any).isAdmin) return res.status(403).json({ message: "Forbidden" });
    
    const id = parseInt(req.params.id);
    const action = req.params.action;
    const tx = await storage.getTransaction(id);
    if (!tx) return res.status(404).json({ message: "Tx not found" });
    
    const status = action === "approve" ? "APPROVED" : "REJECTED";
    const updated = await storage.updateTransactionStatus(id, status);
    
    if (status === "APPROVED" && tx.type === "DEPOSIT") {
      const user = await storage.getUserById(tx.userId);
      if (user) {
        await storage.updateUserBalance(tx.userId, user.balance + tx.amount);
      }
    }
    
    res.json(updated);
  });

  app.post("/api/logout", (req, res) => {
    req.session.destroy(() => res.json({ success: true }));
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
      referralCode: "MASTER",
      invested: 0,
      totalEarned: 0
    });
  }
}
