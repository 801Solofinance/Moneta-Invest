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
    secret: process.env.SESSION_SECRET || "moneta-secret-dev"
  }));

  const REGIONS: Record<string, any> = {
    "CO": { name: "Colombia", currency: "COP", flag: "🇨🇴", min_invest: 50000 },
    "MX": { name: "Mexico", currency: "MXN", flag: "🇲🇽", min_invest: 200 },
    "PE": { name: "Peru", currency: "PEN", flag: "🇵🇪", min_invest: 50 },
    "DO": { name: "Dominican Rep.", "currency": "DOP", flag: "🇩🇴", min_invest: 1000 },
  };

  app.post("/api/login", async (req, res) => {
    const { username, password } = req.body;
    const user = await storage.getUserByUsername(username);
    if (!user || user.password !== password) {
      return res.status(401).json({ message: "Invalid credentials" });
    }
    (req.session as any).userId = user.id;
    res.json(user);
  });

  app.get("/api/me", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Not logged in" });
    const user = await storage.getUserByUsername((await db_getUserById(userId)).username); 
    // Simplified for fast mode: direct fetch
    const [fullUser] = await db_getUserById(userId);
    res.json(fullUser);
  });

  app.get("/api/dashboard", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Not logged in" });
    
    const [user] = await db_getUserById(userId);
    const investments = await storage.getInvestments(userId);
    const region = REGIONS[user.region];

    res.json({ user, investments, region });
  });

  app.post("/api/invest", async (req, res) => {
    const userId = (req.session as any).userId;
    if (!userId) return res.status(401).json({ message: "Not logged in" });

    const { amount, roi } = req.body;
    const [user] = await db_getUserById(userId);
    const region = REGIONS[user.region];

    if (amount < region.min_invest) return res.status(400).json({ message: "Below minimum" });
    if (amount > user.balance) return res.status(400).json({ message: "Insufficient funds" });

    await storage.updateUserBalance(userId, user.balance - amount);
    const inv = await storage.createInvestment({ userId, amount, roi });
    res.json(inv);
  });

  app.post("/api/logout", (req, res) => {
    req.session.destroy(() => res.json({ success: true }));
  });

  // Helper for internal use in this file
  async function db_getUserById(id: number) {
    const { db } = await import("./db");
    const { users } = await import("@shared/schema");
    const { eq } = await import("drizzle-orm");
    return await db.select().from(users).where(eq(users.id, id));
  }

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
      balance: 1500000.0
    });
  }
}
