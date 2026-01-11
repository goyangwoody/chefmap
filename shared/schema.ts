
import { pgTable, text, serial, integer, boolean, timestamp, jsonb, doublePrecision } from "drizzle-orm/pg-core";
import { relations } from "drizzle-orm";
import { createInsertSchema } from "drizzle-zod";
import { z } from "zod";

// === TABLE DEFINITIONS (Mocking spec structure) ===

// Chefs
export const chefs = pgTable("chefs", {
  id: text("id").primaryKey(), // Using text IDs as per spec (strings)
  nameKo: text("name_ko").notNull(),
  realName: text("real_name"), // 본명 (있는 경우)
  team: text("team").notNull(), // "BLACK" | "WHITE"
  description: text("description"), // 셰프 설명
  tags: text("tags").array(),
  imageUrl: text("image_url"),
  meta: jsonb("meta").$type<Record<string, any>>(), // 기타 메타정보
});

// Restaurants
export const restaurants = pgTable("restaurants", {
  id: text("id").primaryKey(),
  nameKo: text("name_ko").notNull(),
  address: text("address").notNull(),
  lat: doublePrecision("lat").notNull(),
  lng: doublePrecision("lng").notNull(),
  region: text("region"),
  // Storing links as JSONB
  links: jsonb("links").$type<{
    naver?: string;
    kakao?: string;
    instagram?: string;
    other?: string;
  }>(),
  tags: text("tags").array(),
});

// Appearances (Join table with extra metadata)
export const appearances = pgTable("appearances", {
  id: serial("id").primaryKey(),
  chefId: text("chef_id").notNull(),
  restaurantId: text("restaurant_id").notNull(),
  season: integer("season"),
  episode: integer("episode"),
  round: text("round"),
  rank: integer("rank"),
});

// === RELATIONS ===
export const chefsRelations = relations(chefs, ({ many }) => ({
  appearances: many(appearances),
}));

export const restaurantsRelations = relations(restaurants, ({ many }) => ({
  appearances: many(appearances),
}));

export const appearancesRelations = relations(appearances, ({ one }) => ({
  chef: one(chefs, {
    fields: [appearances.chefId],
    references: [chefs.id],
  }),
  restaurant: one(restaurants, {
    fields: [appearances.restaurantId],
    references: [restaurants.id],
  }),
}));

// === BASE SCHEMAS ===
export const insertChefSchema = createInsertSchema(chefs);
export const insertRestaurantSchema = createInsertSchema(restaurants);
export const insertAppearanceSchema = createInsertSchema(appearances);

// === EXPLICIT API CONTRACT TYPES ===

export type Chef = typeof chefs.$inferSelect;
export type Restaurant = typeof restaurants.$inferSelect;
export type Appearance = typeof appearances.$inferSelect;

// Initial Data Response
export interface InitialDataResponse {
  chefs: Chef[];
  restaurants: Restaurant[];
  appearances: Appearance[];
}
