import { useEffect, useState } from 'react';
import { Map, MapMarker, CustomOverlayMap } from 'react-kakao-maps-sdk';
import { Loader2, MapPin } from 'lucide-react';
import { useCulinaryData, EnrichedRestaurant } from '@/hooks/use-data';

interface KakaoMapWrapperProps {
  onMarkerClick: (restaurant: EnrichedRestaurant) => void;
}

const DEFAULT_CENTER = { lat: 37.5665, lng: 126.9780 }; // Seoul City Hall

export function KakaoMapWrapper({ onMarkerClick }: KakaoMapWrapperProps) {
  const { filteredRestaurants, isLoading: isDataLoading } = useCulinaryData();
  const [level, setLevel] = useState(8);
  const [mapLoaded, setMapLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 카카오 맵 스크립트 동적 로드
  useEffect(() => {
    // 환경 변수에서 API 키 가져오기
    const apiKey = import.meta.env.VITE_KAKAO_MAP_API_KEY;
    
    if (!apiKey) {
      setError('API 키가 .env 파일에 없습니다');
      return;
    }

    // 이미 로드되었는지 확인
    if (window.kakao && window.kakao.maps) {
      console.log('Kakao Maps already loaded');
      setMapLoaded(true);
      return;
    }

    // 카카오맵 스크립트 동적 로드
    const script = document.createElement('script');
    script.src = `https://dapi.kakao.com/v2/maps/sdk.js?appkey=${apiKey}&libraries=services,clusterer&autoload=false`;
    script.async = true;
    
    console.log('Loading Kakao Maps script from:', script.src);
    
    script.onload = () => {
      console.log('Kakao Maps script loaded, initializing...');
      if (window.kakao && window.kakao.maps) {
        window.kakao.maps.load(() => {
          console.log('Kakao Maps initialized successfully');
          setMapLoaded(true);
        });
      } else {
        console.error('Kakao object not found after script load');
        setError('카카오맵 객체를 찾을 수 없습니다');
      }
    };
    
    script.onerror = (e) => {
      console.error('Failed to load Kakao Maps script:', e);
      console.error('Script URL:', script.src);
      setError('카카오맵 스크립트 로드 실패 - 네트워크 연결을 확인하세요');
    };

    document.head.appendChild(script);
    
    return () => {
      // Cleanup: 스크립트 제거는 하지 않음 (재사용을 위해)
    };
  }, []);

  if (error) {
    return (
      <div className="w-full h-full flex flex-col items-center justify-center bg-red-50 text-center p-6">
        <MapPin className="w-12 h-12 text-red-500 mb-4" />
        <h3 className="text-lg font-bold text-red-800">지도 로드 실패</h3>
        <p className="text-sm text-red-600 mt-2">{error}</p>
        <p className="text-xs text-gray-600 mt-4">
          콘솔(F12)에서 자세한 에러를 확인하세요
        </p>
      </div>
    );
  }

  if (!mapLoaded || isDataLoading) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-2">
          <Loader2 className="w-8 h-8 animate-spin text-primary" />
          <span className="text-sm font-medium text-muted-foreground">Loading Map...</span>
        </div>
      </div>
    );
  }

  // 줌 레벨에 따른 라벨 형식 결정
  // level 1-6: 가장 가까움 (업장명 + 셰프명)
  // level 7-10: 중간 (업장명만)
  // level 11+: 멀리 (마커만)
  const getLabelMode = (): 'full' | 'short' | 'marker-only' => {
    if (level <= 6) return 'full';
    if (level <= 10) return 'short';
    return 'marker-only';
  };

  const labelMode = getLabelMode();
  const showLabels = labelMode !== 'marker-only';

  // 마커 크기도 줌 레벨에 따라 조절
  const getMarkerSize = () => {
    if (level <= 4) return { width: 20, height: 28 };
    if (level <= 7) return { width: 22, height: 32 };
    return { width: 24, height: 35 };
  };

  const markerSize = getMarkerSize();

  return (
    <Map
      center={DEFAULT_CENTER}
      style={{ width: "100%", height: "100%" }}
      level={level}
      onZoomChanged={(map) => setLevel(map.getLevel())}
    >
      {filteredRestaurants.map((restaurant) => {
        const mainChef = restaurant.appearances[0]?.chef;
        const team = mainChef?.team;
        
        return (
          <div key={restaurant.id}>
            {/* 심플 마커 - 라벨이 없을 때 */}
            {!showLabels && (
              <CustomOverlayMap
                position={{ lat: restaurant.lat, lng: restaurant.lng }}
                yAnchor={1}
              >
                <div 
                  className="cursor-pointer hover:scale-110 transition-transform"
                  onClick={() => onMarkerClick(restaurant)}
                >
                  {/* 심플 원형 마커 */}
                  <div className={`
                    w-6 h-6 rounded-full 
                    flex items-center justify-center
                    shadow-lg border-2 border-white
                    ${team === 'BLACK' ? 'bg-black' : 'bg-white border-gray-400'}
                  `}>
                    <span className={`text-[10px] font-bold ${team === 'BLACK' ? 'text-white' : 'text-black'}`}>
                      {team === 'BLACK' ? '흑' : '백'}
                    </span>
                  </div>
                  {/* 포인터 */}
                  <div className="flex justify-center -mt-0.5">
                    <div className={`
                      w-0 h-0 
                      border-l-[4px] border-l-transparent
                      border-r-[4px] border-r-transparent
                      border-t-[6px] ${team === 'BLACK' ? 'border-t-black' : 'border-t-white'}
                    `} />
                  </div>
                </div>
              </CustomOverlayMap>
            )}

            {/* 라벨 마커 - 줌 레벨에 따라 표시 */}
            {showLabels && (
              <CustomOverlayMap
                position={{ lat: restaurant.lat, lng: restaurant.lng }}
                yAnchor={1}
              >
                <div 
                  className="cursor-pointer hover:scale-105 transition-transform"
                  onClick={() => onMarkerClick(restaurant)}
                >
                  {/* 라벨 카드 */}
                  <div className={`
                    flex items-center gap-1 px-1.5 py-1
                    bg-white dark:bg-gray-900 
                    border-2 ${team === 'BLACK' ? 'border-black' : 'border-gray-300'}
                    shadow-lg rounded-lg
                    ${labelMode === 'full' ? 'max-w-[200px]' : 'max-w-[140px]'}
                  `}>
                    {/* 팀 배지 */}
                    <span className={`
                      shrink-0 px-1 py-0.5 rounded text-[10px] font-bold
                      ${team === 'BLACK' 
                        ? 'bg-black text-white' 
                        : 'bg-white text-black border border-gray-400'}
                    `}>
                      {team === 'BLACK' ? '흑' : '백'}
                    </span>
                    
                    {/* 텍스트 영역 */}
                    <div className="min-w-0 flex-1">
                      {labelMode === 'full' ? (
                        // 풀 라벨: 셰프명 + 업장명
                        <>
                          {mainChef && (
                            <div className="text-[10px] text-gray-500 truncate">
                              {mainChef.nameKo}
                            </div>
                          )}
                          <div className="text-xs font-bold text-gray-900 dark:text-white truncate">
                            {restaurant.nameKo}
                          </div>
                        </>
                      ) : (
                        // 축약 라벨: 업장명만
                        <div className="text-[11px] font-bold text-gray-900 dark:text-white truncate">
                          {restaurant.nameKo}
                        </div>
                      )}
                    </div>
                  </div>
                  
                  {/* 포인터 (삼각형) */}
                  <div className="flex justify-center">
                    <div className={`
                      w-0 h-0 
                      border-l-[6px] border-l-transparent
                      border-r-[6px] border-r-transparent
                      border-t-[8px] ${team === 'BLACK' ? 'border-t-black' : 'border-t-gray-300'}
                    `} />
                  </div>
                </div>
              </CustomOverlayMap>
            )}
          </div>
        );
      })}
    </Map>
  );
}

