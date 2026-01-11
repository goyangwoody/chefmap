"""
merge_seasons.py

시즌 1과 시즌 2 데이터를 합쳐서 하나의 통합 JSON 파일을 생성합니다.
ID 충돌을 방지하기 위해 시즌 번호를 ID에 prefix로 추가합니다.

입력:
- data-scripts/out/chefs-data.json (시즌 1)
- data-scripts/out/chefs-data-s2.json (시즌 2)

출력:
- client/public/data/all-seasons.json

실행 예:
python data-scripts/merge_seasons.py
"""

import json
from pathlib import Path
from typing import Any, Dict, List


def add_season_prefix(data: Dict[str, Any], season: int) -> Dict[str, Any]:
    """
    모든 ID에 시즌 prefix 추가하고, 시즌 정보를 데이터에 추가
    """
    prefix = f"s{season}-"
    
    # 셰프 ID 변환
    chef_id_map = {}  # 이전 ID -> 새 ID 매핑
    new_chefs = []
    for chef in data.get("chefs", []):
        old_id = chef["id"]
        new_id = prefix + old_id
        chef_id_map[old_id] = new_id
        
        new_chef = {
            **chef,
            "id": new_id,
            "season": season,
        }
        new_chefs.append(new_chef)
    
    # 레스토랑 ID 변환
    rest_id_map = {}
    new_restaurants = []
    for rest in data.get("restaurants", []):
        old_id = rest["id"]
        new_id = prefix + old_id
        rest_id_map[old_id] = new_id
        
        new_rest = {
            **rest,
            "id": new_id,
            "season": season,
        }
        new_restaurants.append(new_rest)
    
    # Appearances ID 변환 (chefId, restaurantId 참조도 변경)
    new_appearances = []
    for i, app in enumerate(data.get("appearances", [])):
        new_app = {
            **app,
            "id": i + 1,  # 나중에 전체 재정렬
            "chefId": chef_id_map.get(app["chefId"], app["chefId"]),
            "restaurantId": rest_id_map.get(app["restaurantId"], app["restaurantId"]),
            "season": season,
        }
        new_appearances.append(new_app)
    
    return {
        "chefs": new_chefs,
        "restaurants": new_restaurants,
        "appearances": new_appearances,
    }


def merge_seasons(season1_data: Dict, season2_data: Dict) -> Dict[str, Any]:
    """
    두 시즌 데이터를 합칩니다.
    """
    # 시즌 prefix 추가
    s1 = add_season_prefix(season1_data, 1)
    s2 = add_season_prefix(season2_data, 2)
    
    # 합치기
    merged = {
        "chefs": s1["chefs"] + s2["chefs"],
        "restaurants": s1["restaurants"] + s2["restaurants"],
        "appearances": [],
    }
    
    # Appearances ID 재정렬
    all_appearances = s1["appearances"] + s2["appearances"]
    for i, app in enumerate(all_appearances):
        app["id"] = i + 1
        merged["appearances"].append(app)
    
    return merged


def main():
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    # 입력 파일 경로 - season1.json 사용 (순위 정보 포함)
    s1_path = project_root / "client" / "public" / "data" / "season1.json"
    s2_path = script_dir / "out" / "chefs-data-s2.json"
    
    # 출력 파일 경로
    output_path = project_root / "client" / "public" / "data" / "all-seasons.json"
    
    # 파일 존재 확인
    if not s1_path.exists():
        print(f"❌ 시즌 1 파일을 찾을 수 없습니다: {s1_path}")
        return
    if not s2_path.exists():
        print(f"❌ 시즌 2 파일을 찾을 수 없습니다: {s2_path}")
        return
    
    # 데이터 로드
    print(f"📖 시즌 1 로드 중: {s1_path}")
    with open(s1_path, 'r', encoding='utf-8') as f:
        s1_data = json.load(f)
    
    print(f"📖 시즌 2 로드 중: {s2_path}")
    with open(s2_path, 'r', encoding='utf-8') as f:
        s2_data = json.load(f)
    
    print(f"\n시즌 1: 셰프 {len(s1_data.get('chefs', []))}명, 레스토랑 {len(s1_data.get('restaurants', []))}개")
    print(f"시즌 2: 셰프 {len(s2_data.get('chefs', []))}명, 레스토랑 {len(s2_data.get('restaurants', []))}개")
    
    # 합치기
    print("\n🔄 데이터 합치는 중...")
    merged = merge_seasons(s1_data, s2_data)
    
    print(f"\n📊 통합 결과:")
    print(f"  - 총 셰프: {len(merged['chefs'])}명")
    print(f"  - 총 레스토랑: {len(merged['restaurants'])}개")
    print(f"  - 총 출연: {len(merged['appearances'])}개")
    
    # 저장
    print(f"\n💾 저장 중: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 완료!")
    print(f"\n📋 다음 단계:")
    print(f"  1. use-data.ts에서 '/data/all-seasons.json' 로드하도록 변경")
    print(f"  2. 필터에 시즌 선택 옵션 추가")


if __name__ == "__main__":
    main()
