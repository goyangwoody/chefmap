import { EnrichedRestaurant } from "@/hooks/use-data";
import { MapPin, ExternalLink, UtensilsCrossed } from "lucide-react";

interface RestaurantCardProps {
  restaurant: EnrichedRestaurant;
  variant?: "compact" | "full";
  showLinks?: boolean;
}

// 네이버 지도 검색 URL (식당 이름만)
function getNaverMapSearchUrl(name: string) {
  return `https://map.naver.com/v5/search/${encodeURIComponent(name)}`;
}

export function RestaurantCard({ restaurant, variant = "full", showLinks = false }: RestaurantCardProps) {
  const mainChef = restaurant.appearances[0]?.chef;
  const seasonSet = new Set(restaurant.appearances.map(a => a.season).filter((s): s is number => s !== null));
  const seasons = Array.from(seasonSet).sort();

  // 네이버 지도: 직접 링크 있으면 사용, 없으면 식당명 검색
  const naverLink = restaurant.links?.naver || getNaverMapSearchUrl(restaurant.nameKo);
  
  // 캐치테이블: other 필드에 catchtable 링크가 있으면 사용
  const catchTableLink = restaurant.links?.other?.includes('catchtable') 
    ? restaurant.links.other 
    : null;

  return (
    <div className="bg-card rounded-xl border border-border/50 shadow-sm">
      <div className="p-4">
        {/* 상단: 시즌 태그 + 팀 배지 + 셰프명 */}
        <div className="flex items-center gap-2 mb-2 flex-wrap">
          {/* 시즌 태그 - 검정 배경 */}
          {seasons.map(season => (
            <span key={season} className="px-2 py-0.5 rounded-md bg-zinc-800 text-white text-xs font-bold">
              시즌 {season}
            </span>
          ))}
          
          {/* 팀 배지 */}
          {mainChef && (
            <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
              mainChef.team === 'BLACK' 
                ? 'bg-black text-white' 
                : 'bg-white text-black border border-gray-300'
            }`}>
              {mainChef.team === 'BLACK' ? '흑' : '백'}수저
            </span>
          )}
          
          {/* 셰프 이름 (흑수저는 본명 표시) */}
          {mainChef && (
            <span className="text-sm font-bold text-foreground">
              {mainChef.nameKo}
              {mainChef.team === 'BLACK' && mainChef.realName && (
                <span className="text-xs font-medium text-muted-foreground ml-1">
                  ({mainChef.realName})
                </span>
              )}
            </span>
          )}
          
          {/* 순위 배지 */}
          {mainChef?.meta?.ranking && (
            <span className="text-xs px-2 py-0.5 rounded-md bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400 font-medium">
              {mainChef.meta.ranking.stageCode === 'WINNER' && '🏆 우승'}
              {mainChef.meta.ranking.stageCode === 'RUNNER_UP' && '🥈 준우승'}
              {mainChef.meta.ranking.stageCode === 'SEMIFINAL_ELIM' && '5R 진출'}
              {mainChef.meta.ranking.stageCode === 'R4_ELIM' && '4R 진출'}
              {mainChef.meta.ranking.stageCode === 'R3_ELIM' && '3R 진출'}
              {mainChef.meta.ranking.stageCode === 'R2_ELIM' && '2R 진출'}
              {mainChef.meta.ranking.stageCode === 'R1_ELIM' && '1R 진출'}
            </span>
          )}
        </div>
        
        {/* 백수저: 셰프 설명 (타이틀) */}
        {mainChef?.team === 'WHITE' && mainChef.description && (
          <p className="text-xs text-amber-600 dark:text-amber-500 font-medium mb-2">
            {mainChef.description}
          </p>
        )}
        
        {/* 업장명 */}
        <h3 className="font-bold text-lg leading-tight mb-1">
          {restaurant.nameKo}
        </h3>
        
        {/* 주소 */}
        <div className="flex items-center text-sm text-muted-foreground">
          <MapPin className="w-3.5 h-3.5 mr-1 shrink-0" />
          <span className="truncate">{restaurant.address}</span>
        </div>
        
        {/* 외부 링크 버튼 */}
        {showLinks && (
          <div className="mt-4 flex gap-2">
            {/* 네이버 지도 - 항상 표시 */}
            <a
              href={naverLink}
              target="_blank"
              rel="noopener noreferrer"
              onClick={(e) => e.stopPropagation()}
              className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg bg-[#03C75A] text-white text-sm font-bold hover:opacity-90 transition-opacity"
            >
              <span>네이버 지도</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </a>
            
            {/* 캐치테이블 - 링크 있을 때만 표시 */}
            {catchTableLink && (
              <a
                href={catchTableLink}
                target="_blank"
                rel="noopener noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="flex-1 flex items-center justify-center gap-1.5 py-2.5 rounded-lg bg-[#FF4F5A] text-white text-sm font-bold hover:opacity-90 transition-opacity"
              >
                <UtensilsCrossed className="w-3.5 h-3.5" />
                <span>캐치테이블</span>
              </a>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
