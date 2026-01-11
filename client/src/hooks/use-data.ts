import { create } from 'zustand';
import { useQuery } from '@tanstack/react-query';
import { Chef, Restaurant, Appearance, InitialDataResponse } from '@shared/schema';

interface AppState {
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  selectedTeam: 'ALL' | 'BLACK' | 'WHITE';
  setSelectedTeam: (team: 'ALL' | 'BLACK' | 'WHITE') => void;
  selectedSeason: 'ALL' | 1 | 2;
  setSelectedSeason: (season: 'ALL' | 1 | 2) => void;
  selectedRanking: string[];
  setSelectedRanking: (ranking: string[]) => void;
}

export const useAppState = create<AppState>((set) => ({
  searchQuery: '',
  setSearchQuery: (query) => set({ searchQuery: query }),
  selectedTeam: 'ALL',
  setSelectedTeam: (team) => set({ selectedTeam: team }),
  selectedSeason: 'ALL',
  setSelectedSeason: (season) => set({ selectedSeason: season }),
  selectedRanking: ['ALL'],
  setSelectedRanking: (ranking) => set({ selectedRanking: ranking }),
}));

export interface EnrichedRestaurant extends Restaurant {
  appearances: (Appearance & { chef: Chef })[];
}

export function useCulinaryData() {
  const { searchQuery, selectedTeam, selectedSeason, selectedRanking } = useAppState();

  // 정적 JSON 파일에서 직접 로드 (백엔드 불필요)
  const query = useQuery({
    queryKey: ['culinary-data'],
    queryFn: async (): Promise<InitialDataResponse> => {
      const res = await fetch('/data/all-seasons.json');
      if (!res.ok) throw new Error("Failed to fetch data");
      return res.json();
    },
  });

  const chefs = query.data?.chefs || [];
  const restaurants = query.data?.restaurants || [];
  const appearances = query.data?.appearances || [];

  // Data Join: Enrich restaurants with chef data
  const enrichedRestaurants: EnrichedRestaurant[] = restaurants.map(restaurant => {
    const restaurantAppearances = appearances
      .filter(a => a.restaurantId === restaurant.id)
      .map(app => {
        const chef = chefs.find(c => c.id === app.chefId);
        return { ...app, chef: chef! }; // Non-null assertion for simplicity given mocked data integrity
      })
      .filter(item => !!item.chef); // Safety filter

    return {
      ...restaurant,
      appearances: restaurantAppearances,
    };
  });

  // Filter Logic
  const filteredRestaurants = enrichedRestaurants.filter(r => {
    const matchesSearch = 
      r.nameKo.toLowerCase().includes(searchQuery.toLowerCase()) || 
      r.address.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.appearances.some(a => a.chef.nameKo.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesTeam = selectedTeam === 'ALL' || r.appearances.some(a => a.chef.team === selectedTeam);
    
    const matchesSeason = selectedSeason === 'ALL' || r.appearances.some(a => a.season === selectedSeason);
    
    const matchesRanking = selectedRanking.includes('ALL') || r.appearances.some(a => selectedRanking.includes(a.chef.meta?.ranking?.stageCode || ''));

    return matchesSearch && matchesTeam && matchesSeason && matchesRanking;
  });

  return {
    ...query,
    chefs,
    restaurants: enrichedRestaurants,
    filteredRestaurants,
  };
}
