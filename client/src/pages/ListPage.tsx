import { useCulinaryData, useAppState } from "@/hooks/use-data";
import { BottomNav } from "@/components/BottomNav";
import { RestaurantCard } from "@/components/RestaurantCard";
import { Search, Loader2 } from "lucide-react";

export default function ListPage() {
  const { filteredRestaurants, isLoading } = useCulinaryData();
  const { searchQuery, setSearchQuery, selectedTeam, setSelectedTeam, selectedSeason, setSelectedSeason } = useAppState();

  return (
    <div className="min-h-screen bg-background pb-24">
      {/* Header */}
      <div className="sticky top-0 z-10 bg-background/80 backdrop-blur-md border-b border-border">
        <div className="p-4 max-w-md mx-auto space-y-3">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <input 
              type="text"
              placeholder="셰프, 식당, 주소 검색..."
              className="w-full bg-secondary/50 border-none rounded-xl py-3 pl-10 pr-4 text-sm focus:ring-2 focus:ring-primary/20 transition-all outline-none"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <div className="flex flex-wrap gap-2">
            {/* 시즌 필터 */}
            {[
              { id: 'ALL' as const, label: '전체' },
              { id: 1 as const, label: '시즌1' },
              { id: 2 as const, label: '시즌2' }
            ].map((filter) => (
              <button
                key={filter.id}
                onClick={() => setSelectedSeason(filter.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all border ${
                  selectedSeason === filter.id
                    ? "bg-foreground text-background border-foreground"
                    : "bg-background text-muted-foreground border-border hover:border-foreground/50"
                }`}
              >
                {filter.label}
              </button>
            ))}
            
            <div className="w-px bg-border mx-0.5 self-stretch" />
            
            {/* 팀 필터 */}
            {[
              { id: 'ALL' as const, label: '전체' },
              { id: 'BLACK' as const, label: '흑수저' },
              { id: 'WHITE' as const, label: '백수저' }
            ].map((filter) => (
              <button
                key={filter.id}
                onClick={() => setSelectedTeam(filter.id)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all border ${
                  selectedTeam === filter.id
                    ? "bg-foreground text-background border-foreground"
                    : "bg-background text-muted-foreground border-border hover:border-foreground/50"
                }`}
              >
                {filter.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* List */}
      <div className="max-w-md mx-auto p-4 space-y-4">
        {isLoading ? (
          <div className="flex justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : filteredRestaurants.length === 0 ? (
          <div className="text-center py-20 text-muted-foreground">
            <p>No results found matching your criteria.</p>
          </div>
        ) : (
          filteredRestaurants.map((restaurant) => (
            <RestaurantCard key={restaurant.id} restaurant={restaurant} showLinks={true} />
          ))
        )}
      </div>

      <BottomNav />
    </div>
  );
}
