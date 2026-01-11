import { useState } from "react";
import { KakaoMapWrapper } from "@/components/KakaoMapWrapper";
import { BottomNav } from "@/components/BottomNav";
import { EnrichedRestaurant, useAppState, useCulinaryData } from "@/hooks/use-data";
import { RestaurantCard } from "@/components/RestaurantCard";
import { Search, ChevronUp } from "lucide-react";

// 순위 필터 옵션
const RANKING_FILTERS = [
  { id: 'ALL', label: '전체 순위' },
  { id: 'WINNER', label: '🏆 우승' },
  { id: 'RUNNER_UP', label: '🥈 준우승' },
  { id: 'SEMIFINAL_ELIM', label: '5R 진출' },
  { id: 'R4_ELIM', label: '4R 진출' },
  { id: 'R3_ELIM', label: '3R 진출' },
  { id: 'R2_ELIM', label: '2R 진출' },
  { id: 'R1_ELIM', label: '1R 진출' },
] as const;

export default function MapPage() {
  const [selectedRestaurant, setSelectedRestaurant] = useState<EnrichedRestaurant | null>(null);
  const { filteredRestaurants } = useCulinaryData();
  const { selectedTeam, setSelectedTeam, selectedSeason, setSelectedSeason, searchQuery, setSearchQuery, selectedRanking, setSelectedRanking } = useAppState();
  const [isSearching, setIsSearching] = useState(false);
  const [isFilterExpanded, setIsFilterExpanded] = useState(false);

  const handleMarkerClick = (restaurant: EnrichedRestaurant) => {
    setSelectedRestaurant(restaurant);
  };

  // 검색 결과
  const searchResults = isSearching && searchQuery 
    ? filteredRestaurants.filter(r => 
        r.nameKo.toLowerCase().includes(searchQuery.toLowerCase()) ||
        r.address.toLowerCase().includes(searchQuery.toLowerCase()) ||
        r.appearances.some(a => a.chef.nameKo.toLowerCase().includes(searchQuery.toLowerCase()))
      )
    : [];

  return (
    <div className="relative w-full h-[100dvh] bg-background overflow-hidden">
      {/* Top Bar - Thin Header */}
      <div className="absolute top-0 left-0 right-0 z-50 pointer-events-auto">
        {/* 헤더 */}
        <div className="bg-white/95 dark:bg-black/95 backdrop-blur-md border-b border-border shadow-sm">
          <div className="flex items-center justify-between px-4 h-14">
            {/* Branding */}
            {!isSearching && (
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold">흑백요리사 지도</h1>
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 font-medium">비공식</span>
              </div>
            )}
            
            {/* Search */}
            {isSearching ? (
              <div className="flex items-center gap-2 flex-1">
                <div className="flex-1 flex items-center h-9 px-3 bg-gray-100 dark:bg-gray-800 rounded-lg">
                  <Search className="w-4 h-4 text-muted-foreground mr-2" />
                  <input
                    type="text"
                    placeholder="셰프 또는 업장 검색"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="flex-1 bg-transparent outline-none text-sm pointer-events-auto"
                    autoFocus
                  />
                  {searchQuery && (
                    <button 
                      onClick={() => setSearchQuery('')}
                      className="text-gray-400 hover:text-gray-600"
                    >
                      ✕
                    </button>
                  )}
                </div>
                <button
                  onClick={() => {
                    setIsSearching(false);
                    setSearchQuery('');
                  }}
                  className="text-sm font-medium text-primary whitespace-nowrap"
                >
                  취소
                </button>
              </div>
            ) : (
              <button 
                onClick={() => setIsSearching(true)}
                className="flex-1 max-w-xs mx-3"
              >
                <div className="flex items-center h-9 px-3 bg-gray-100 dark:bg-gray-800 rounded-lg">
                  <Search className="w-4 h-4 text-muted-foreground mr-2" />
                  <span className="text-xs text-muted-foreground">셰프 또는 업장 검색</span>
                </div>
              </button>
            )}
          </div>
          
          {/* Active Filter Chips - 조건부 노출 */}
          {selectedTeam !== 'ALL' && !isSearching && (
            <div className="px-4 pb-2 flex items-center gap-2">
              <div className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-bold ${
                selectedTeam === 'BLACK' ? 'bg-black text-white' : 'bg-white text-black border border-gray-300'
              }`}>
                {selectedTeam === 'BLACK' ? '흑' : '백'}수저
              </div>
              <button 
                onClick={() => setSelectedTeam('ALL')}
                className="text-xs text-gray-500 hover:text-gray-700"
              >
                ✕ 초기화
              </button>
            </div>
          )}
        </div>

        {/* 검색 결과 드롭다운 */}
        {isSearching && searchQuery && (
          <div className="bg-white/95 dark:bg-black/95 backdrop-blur-md border-b border-border shadow-lg max-h-[60vh] overflow-y-auto">
            {searchResults.length === 0 ? (
              // 결과 없음
              <div className="p-4 text-center text-muted-foreground text-sm">
                '{searchQuery}'에 대한 결과가 없습니다
              </div>
            ) : (
              // 검색 결과 리스트
              <div className="divide-y divide-border">
                {searchResults.map((restaurant) => {
                  const mainChef = restaurant.appearances[0]?.chef;
                  return (
                    <button
                      key={restaurant.id}
                      onClick={() => {
                        setSelectedRestaurant(restaurant);
                        setIsSearching(false);
                        setSearchQuery('');
                      }}
                      className="w-full p-3 text-left hover:bg-accent/5 transition-colors"
                    >
                      <div className="flex items-start gap-3">
                        {/* 팀 배지 */}
                        {mainChef && (
                          <div className={`mt-0.5 px-2 py-0.5 rounded text-[10px] font-bold ${
                            mainChef.team === 'BLACK' 
                              ? 'bg-black text-white' 
                              : 'bg-white text-black border border-gray-300'
                          }`}>
                            {mainChef.team === 'BLACK' ? '흑' : '백'}
                          </div>
                        )}
                        <div className="flex-1 min-w-0">
                          {/* 셰프명 */}
                          {mainChef && (
                            <div className="text-sm font-bold text-foreground mb-0.5">
                              {mainChef.nameKo}
                            </div>
                          )}
                          {/* 업장명 */}
                          <div className="text-sm text-muted-foreground mb-0.5">
                            {restaurant.nameKo}
                          </div>
                          {/* 주소 */}
                          <div className="text-xs text-muted-foreground truncate">
                            {restaurant.address}
                          </div>
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Map - pointer-events 활성화 */}
      <div className="w-full h-full pointer-events-auto">
        <KakaoMapWrapper onMarkerClick={handleMarkerClick} />
      </div>

      {/* Bottom Sheet - 필터 패널 */}
      {!selectedRestaurant ? (
        <div 
          className={`fixed bottom-[60px] left-0 right-0 z-40 bg-background rounded-t-2xl shadow-2xl border-t border-border transition-all duration-300 ${
            isFilterExpanded ? 'max-h-[50vh]' : ''
          }`}
        >
          {/* Handle - 클릭하면 확장/축소 */}
          <button 
            onClick={() => setIsFilterExpanded(!isFilterExpanded)}
            className="w-full flex flex-col items-center pt-3 pb-2"
          >
            <ChevronUp className={`w-4 h-4 text-gray-400 transition-transform ${isFilterExpanded ? 'rotate-180' : ''}`} />
          </button>
          
          <div className="px-4 pb-4 space-y-3">
            {/* 기본 필터 - 항상 표시 */}
            <div className="flex gap-2 justify-center flex-wrap">
              {/* 시즌 필터 */}
              <button
                onClick={() => setSelectedSeason(selectedSeason === 1 ? 'ALL' : 1)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all ${
                  selectedSeason === 1 
                    ? 'bg-gray-700 dark:bg-gray-300 text-white dark:text-gray-900' 
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200'
                }`}
              >
                시즌1
              </button>
              <button
                onClick={() => setSelectedSeason(selectedSeason === 2 ? 'ALL' : 2)}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all ${
                  selectedSeason === 2 
                    ? 'bg-gray-700 dark:bg-gray-300 text-white dark:text-gray-900' 
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200'
                }`}
              >
                시즌2
              </button>
              
              {/* 팀 필터 */}
              <button
                onClick={() => setSelectedTeam(selectedTeam === 'BLACK' ? 'ALL' : 'BLACK')}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all ${
                  selectedTeam === 'BLACK' 
                    ? 'bg-black text-white' 
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200'
                }`}
              >
                흑수저
              </button>
              <button
                onClick={() => setSelectedTeam(selectedTeam === 'WHITE' ? 'ALL' : 'WHITE')}
                className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all border ${
                  selectedTeam === 'WHITE'
                    ? 'bg-white text-black border-gray-300'
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 border-transparent hover:border-gray-300'
                }`}
              >
                백수저
              </button>
              
              {/* 초기화 버튼 */}
              {(selectedTeam !== 'ALL' || selectedSeason !== 'ALL' || !selectedRanking.includes('ALL')) && (
                <button
                  onClick={() => {
                    setSelectedTeam('ALL');
                    setSelectedSeason('ALL');
                    setSelectedRanking(['ALL']);
                  }}
                  className="px-3 py-1.5 rounded-full text-xs font-medium bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400 hover:bg-gray-200"
                >
                  초기화
                </button>
              )}
            </div>
            
            {/* 확장 필터 - 순위별 */}
            {isFilterExpanded && (
              <div className="pt-2 border-t border-border space-y-2">
                <div className="text-xs font-medium text-muted-foreground text-center">순위별 필터</div>
                <div className="flex gap-2 justify-center flex-wrap">
                  {RANKING_FILTERS.map((filter) => (
                    <button
                      key={filter.id}
                      onClick={() => {
                        if (filter.id === 'ALL') {
                          setSelectedRanking(['ALL']);
                        } else {
                          const newRanking = selectedRanking.includes('ALL') ? [] : [...selectedRanking];
                          if (newRanking.includes(filter.id)) {
                            const filtered = newRanking.filter(r => r !== filter.id);
                            setSelectedRanking(filtered.length === 0 ? ['ALL'] : filtered);
                          } else {
                            setSelectedRanking([...newRanking, filter.id]);
                          }
                        }
                      }}
                      className={`px-3 py-1.5 rounded-full text-xs font-bold transition-all ${
                        (filter.id === 'ALL' && selectedRanking.includes('ALL')) || 
                        (filter.id !== 'ALL' && selectedRanking.includes(filter.id))
                          ? 'bg-amber-500 text-white'
                          : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200'
                      }`}
                    >
                      {filter.label}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        // 선택된 레스토랑 카드
        <div className="fixed bottom-[60px] left-0 right-0 z-40 bg-background shadow-2xl border-t border-border">
          <div className="px-3 pb-2 pt-1 relative">
            {/* Close button */}
            <button
              onClick={() => setSelectedRestaurant(null)}
              className="absolute top-1 right-2 w-8 h-8 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center hover:bg-gray-200 z-10"
            >
              ✕
            </button>
            
            <RestaurantCard restaurant={selectedRestaurant} variant="full" showLinks={true} />
          </div>
        </div>
      )}

      <BottomNav />
    </div>
  );
}
