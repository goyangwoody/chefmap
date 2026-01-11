import { BrowserRouter, Routes, Route } from "react-router-dom";
import { queryClient } from "./lib/queryClient";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/not-found";

// Pages
import MapPage from "@/pages/MapPage";
import ListPage from "@/pages/ListPage";
import RestaurantDetail from "@/pages/RestaurantDetail";
import ChefProfile from "@/pages/ChefProfile";

function Router() {
  return (
    <Routes>
      <Route path="/" element={<MapPage />} />
      <Route path="/explore" element={<ListPage />} />
      <Route path="/restaurant/:id" element={<RestaurantDetail />} />
      <Route path="/chef/:id" element={<ChefProfile />} />
      
      {/* Fallback to 404 */}
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

function App() {
  return (
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <TooltipProvider>
          <Toaster />
          <Router />
        </TooltipProvider>
      </QueryClientProvider>
    </BrowserRouter>
  );
}

export default App;
