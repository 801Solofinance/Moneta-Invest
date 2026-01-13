import type { Express } from "express";
import type { Server } from "http";
import { storage } from "./storage";
import { api } from "@shared/routes";
import { z } from "zod";

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  
  // --- Assets ---
  app.get(api.assets.list.path, async (req, res) => {
    const assets = await storage.getAssets();
    res.json(assets);
  });

  app.get(api.assets.get.path, async (req, res) => {
    const id = parseInt(req.params.id);
    if (isNaN(id)) return res.status(400).json({ message: "Invalid ID" });
    const asset = await storage.getAsset(id);
    if (!asset) return res.status(404).json({ message: "Asset not found" });
    res.json(asset);
  });

  app.post(api.assets.create.path, async (req, res) => {
    try {
      const input = api.assets.create.input.parse(req.body);
      const asset = await storage.createAsset(input);
      res.status(201).json(asset);
    } catch (e) {
      if (e instanceof z.ZodError) {
        res.status(400).json({ message: e.errors[0].message });
      } else {
        res.status(500).json({ message: "Internal Server Error" });
      }
    }
  });

  app.put(api.assets.update.path, async (req, res) => {
    try {
      const id = parseInt(req.params.id);
      const input = api.assets.update.input.parse(req.body);
      const updated = await storage.updateAsset(id, input);
      res.json(updated);
    } catch (e) {
      res.status(400).json({ message: "Update failed" });
    }
  });

  app.delete(api.assets.delete.path, async (req, res) => {
    const id = parseInt(req.params.id);
    await storage.deleteAsset(id);
    res.status(204).send();
  });

  // --- Transactions ---
  app.get(api.transactions.list.path, async (req, res) => {
    const txs = await storage.getTransactions();
    res.json(txs);
  });

  app.post(api.transactions.create.path, async (req, res) => {
    try {
      const input = api.transactions.create.input.parse(req.body);
      const tx = await storage.createTransaction(input);
      res.status(201).json(tx);
    } catch (e) {
      res.status(400).json({ message: "Invalid transaction data" });
    }
  });

  // --- Portfolio ---
  app.get(api.portfolio.summary.path, async (req, res) => {
    const summary = await storage.getPortfolioSummary();
    res.json(summary);
  });

  // --- Seed Data ---
  await seedDatabase();

  return httpServer;
}

async function seedDatabase() {
  const assets = await storage.getAssets();
  if (assets.length === 0) {
    console.log("Seeding database...");
    const aapl = await storage.createAsset({
      symbol: "AAPL",
      name: "Apple Inc.",
      quantity: 10,
      avgPrice: 150.00,
      currentPrice: 175.50
    });
    
    const tsla = await storage.createAsset({
      symbol: "TSLA",
      name: "Tesla, Inc.",
      quantity: 5,
      avgPrice: 200.00,
      currentPrice: 195.20
    });

    const btc = await storage.createAsset({
      symbol: "BTC",
      name: "Bitcoin",
      quantity: 0.1,
      avgPrice: 40000.00,
      currentPrice: 42500.00
    });

    // Create initial buy transactions for these
    await storage.createTransaction({
      assetId: aapl.id,
      type: "buy",
      quantity: 10,
      price: 150.00,
      date: new Date("2023-01-15")
    });

    await storage.createTransaction({
      assetId: tsla.id,
      type: "buy",
      quantity: 5,
      price: 200.00,
      date: new Date("2023-03-10")
    });

    await storage.createTransaction({
      assetId: btc.id,
      type: "buy",
      quantity: 0.1,
      price: 40000.00,
      date: new Date("2023-06-20")
    });
    console.log("Database seeded!");
  }
}
