"""
sync_season1_ranking.py

season1.json의 순위 정보(meta.ranking)를 all-seasons.json의 시즌1 셰프에게 동기화합니다.
기존 all-seasons.json의 다른 데이터는 유지하고, 순위 정보만 업데이트합니다.

실행 예:
python data-scripts/sync_season1_ranking.py
"""

import json
from pathlib import Path


def main():
    project_root = Path(__file__).parent.parent
    
    # 파일 경로
    season1_path = project_root / "client" / "public" / "data" / "season1.json"
    all_seasons_path = project_root / "client" / "public" / "data" / "all-seasons.json"
    
    # 파일 존재 확인
    if not season1_path.exists():
        print(f"❌ season1.json 파일을 찾을 수 없습니다: {season1_path}")
        return
    if not all_seasons_path.exists():
        print(f"❌ all-seasons.json 파일을 찾을 수 없습니다: {all_seasons_path}")
        return
    
    # 데이터 로드
    print(f"📖 season1.json 로드 중...")
    with open(season1_path, 'r', encoding='utf-8') as f:
        season1_data = json.load(f)
    
    print(f"📖 all-seasons.json 로드 중...")
    with open(all_seasons_path, 'r', encoding='utf-8') as f:
        all_seasons_data = json.load(f)
    
    # season1.json에서 셰프 이름 -> ranking 매핑 생성
    s1_ranking_map = {}
    for chef in season1_data.get("chefs", []):
        name = chef.get("nameKo")
        ranking = chef.get("meta", {}).get("ranking")
        if name and ranking:
            s1_ranking_map[name] = ranking
    
    print(f"\n📊 season1.json에서 순위 정보 {len(s1_ranking_map)}개 발견")
    
    # all-seasons.json의 시즌1 셰프에게 순위 정보 동기화
    updated_count = 0
    for chef in all_seasons_data.get("chefs", []):
        # 시즌1 셰프만 (ID가 s1-으로 시작하거나 season이 1인 경우)
        is_season1 = chef.get("id", "").startswith("s1-") or chef.get("season") == 1
        
        if is_season1:
            name = chef.get("nameKo")
            if name in s1_ranking_map:
                # 기존 meta 유지하면서 ranking만 업데이트
                if "meta" not in chef:
                    chef["meta"] = {}
                chef["meta"]["ranking"] = s1_ranking_map[name]
                updated_count += 1
    
    print(f"✅ {updated_count}명의 시즌1 셰프 순위 정보 업데이트됨")
    
    # 저장
    print(f"\n💾 all-seasons.json 저장 중...")
    with open(all_seasons_path, 'w', encoding='utf-8') as f:
        json.dump(all_seasons_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 완료!")


if __name__ == "__main__":
    main()
