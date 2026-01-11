
import { readFileSync } from "fs";
import { join } from "path";
import { 
  type Chef, type Restaurant, type Appearance,
  type InitialDataResponse
} from "@shared/schema";

export interface IStorage {
  getInitialData(): Promise<InitialDataResponse>;
}

export class MemStorage implements IStorage {
  private chefs: Chef[] = [];
  private restaurants: Restaurant[] = [];
  private appearances: Appearance[] = [];

  constructor() {
    this.loadData();
  }

  private loadData() {
    try {
      const dataPath = join(__dirname, "data", "season1.json");
      const jsonData = readFileSync(dataPath, "utf-8");
      const data: InitialDataResponse = JSON.parse(jsonData);
      
      this.chefs = data.chefs;
      this.restaurants = data.restaurants;
      this.appearances = data.appearances;
      
      console.log(`[Storage] Loaded ${this.chefs.length} chefs, ${this.restaurants.length} restaurants, ${this.appearances.length} appearances`);
    } catch (error) {
      console.error("[Storage] Failed to load data:", error);
      // Fallback to empty arrays if file doesn't exist
    }
  }

  async getInitialData(): Promise<InitialDataResponse> {
    return {
      chefs: this.chefs,
      restaurants: this.restaurants,
      appearances: this.appearances
    };
  }
}

export const storage = new MemStorage();
