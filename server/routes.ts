
import type { Express } from "express";
import { createServer, type Server } from "http";
import { storage } from "./storage";
import { api } from "@shared/routes";

export async function registerRoutes(
  httpServer: Server,
  app: Express
): Promise<Server> {
  
  app.get(api.initialData.get.path, async (req, res) => {
    const data = await storage.getInitialData();
    res.json(data);
  });

  return httpServer;
}
