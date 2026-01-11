"""
add_ranking.py

기존 season1.json에 시즌 성적(우승/준우승/라운드 탈락)을 추가한다.
- chef 매칭은 nameKo / realName / description 기반 fuzzy 매칭으로 수행한다.

입력:
- client/public/data/season1.json

출력:
- client/public/data/season1.json (제자리 업데이트)

실행 예:
python data-scripts/add_ranking.py
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


# =========================
# 1) 이미지(제공된 순위표)에서 읽은 데이터: Season 1
# =========================
# - 각 stage에 대해 "이름/별칭"을 모두 넣고, 나중에 chef 매칭 시 동일 인물은 union 처리한다.
# - 4R/3R 같이 본명 태그가 일부 누락된 구간은 별칭만이라도 포함했다.

SEASON_2_BUCKETS = [
    {
        "stage_code": "FINALIST",          # 6R 파이널 진출
        "round": 6,
        "label_ko": "6R 파이널 진출자",
        "rank_min": None,
        "rank_max": None,
        "names": ["최강록"],
    },
    {
        "stage_code": "SEMIFINALIST",      # 5R 세미 파이널 진출
        "round": 5,
        "label_ko": "5R 세미 파이널 진출자",
        "rank_min": None,
        "rank_max": None,
        "names": ["후덕죽", "요리괴물"],
    },
    {
        "stage_code": "SEMIFINAL_ELIM",    # 5R 세미 파이널 탈락
        "round": 5,
        "label_ko": "5R 세미 파이널 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": ["선재스님", "임성근", "정호영", "술 빚는 윤주모"],
    },
    {
        "stage_code": "R4_2R_ELIM",        # 4-2R 1:1 사생전 탈락
        "round": 4,
        "label_ko": "4-2R 1대1 사생전 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": ["김성윤", "김희은", "샘 킴", "손종원", "천상현"],
    },
    {
        "stage_code": "R4_1R_ELIM",        # 4-1R 2인 1조 흑백 연합전 탈락
        "round": 4,
        "label_ko": "4-1R 2인 1조 흑백 연합전 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": ["박효남", "최유강"],
    },
    {
        "stage_code": "R3_ELIM",           # 3R All or Nothing 탈락
        "round": 3,
        "label_ko": "3R 흑백 팀전 All or Nothing 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": ["뉴욕에 간 돼지곰탕", "바베큐연구소장", "서울 엄마", "안녕 봉주르", "중식 마녀", "빼딱한 천재", "칼마카세"],
    },
    {
        "stage_code": "R2_ELIM",           # 2R 1vs1 흑백 대전 탈락
        "round": 2,
        "label_ko": "2R 1 VS 1 흑백 대전 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": [
            "김건", "레이번 김", "송훈", "심성천", "이금희", "이준", "제니 월든",
            "무쇠팔", "반찬술사", "부채도사", "쓰리스타 킬러", "아기 맹수", "유행왕", "키친 보스", "천성연분", "프렌치 파파", "4평 외톨이",
        ],
    },
    {
        "stage_code": "R1_ELIM",           # 1R 흑수저/히든 백수저 결정전 탈락
        "round": 1,
        "label_ko": "1R 흑수저 / 히든 백수저 결정전 탈락자",
        "rank_min": None,
        "rank_max": None,
        "names": [
            "김도윤",
            "그때 명셰프", "김치다이닝", "남해 힘스터", "내장백서", "뉴욕 기사식당", "달발로 16억", "디어 그랜마", "떡볶이 명인", "라오스홀릭", "마담 샐러드", "마스터 갓포",
            "망원시장 히어로", "메이드 인 코리아", "못 먹을텐데", "미스터 사이공", "반도둑 포차", "버거 챔피언", "번아웃 요리사", "불타는 호텔맨", "빠다걸", "사시미 검객",
            "삼대가 중식", "샤퀴테리 요정", "서촌 황태자", "선넘은 짜장", "수타킹", "앵그리 코리안", "어나더미트볼", "연마대왕", "영블러드", "오른팔 셰프", "요리과학자",
            "요리하는 방송작가", "을지로 윤차장", "인생 소시지", "장어박사", "전설의 한식뷔페", "줄서는 돈가스", "중식 폭주족", "지랄 쓰부", "채소 프린스", "철판대장",
            "최연소 대사관셰프", "최저시급", "축구 국대 요리사", "투스타 라면", "튀김의 기술", "트로피 콜렉터", "파리 4.9", "파스타스타", "파주부진", "평가절하", "평냉신성",
            "평양 큰형님", "황금손", "후레쉬 치즈맨", "휴게소 총칼셰프", "2등의 손맛", "5500원 영양사", "5성급 김치대가", "8국마스터",
        ],
    },
]


# =========================
# 2) Matching Utilities
# =========================
_KEEP_KO_EN_NUM = re.compile(r"[^0-9A-Za-z가-힣]+")


def normalize_name(s: str) -> str:
    """
    - 공백/특수문자 제거
    - 한/영/숫자만 유지
    - 예: "권성준 (나폴리 맛피아)" -> "권성준나폴리맛피아"
    """
    if s is None:
        return ""
    s = str(s).strip()
    s = _KEEP_KO_EN_NUM.sub("", s)
    return s


PAREN_SPLIT_RE = re.compile(r"[()（）]")


def split_parenthetical_tokens(s: str) -> List[str]:
    """
    괄호 포함 문자열을 토큰으로 분리해 매칭 확률을 올린다.
    예: "권성준 (나폴리 맛피아)" -> ["권성준", "나폴리 맛피아"]
    """
    if not s:
        return []
    parts = [p.strip() for p in PAREN_SPLIT_RE.split(s) if p.strip()]
    # 단순 분리 외에도 원문 자체도 포함
    uniq = []
    seen = set()
    for p in parts + [s]:
        if p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


def build_variant_index(chefs: List[Dict[str, Any]]) -> Dict[str, List[int]]:
    """
    normalized_name -> [chef_idx...]
    season1.json 구조에 맞춰 nameKo, realName, description 사용
    """
    index: Dict[str, List[int]] = {}

    for i, c in enumerate(chefs):
        variants: Set[str] = set()

        # 1) nameKo (주 이름)
        name_ko = c.get("nameKo") or ""
        for t in split_parenthetical_tokens(name_ko):
            variants.add(t)

        # 2) realName (본명)
        real_name = c.get("realName") or ""
        if real_name:
            for t in split_parenthetical_tokens(real_name):
                variants.add(t)

        # 3) description (설명)
        desc = c.get("description") or ""
        for t in split_parenthetical_tokens(desc):
            if len(t) <= 30:
                variants.add(t)

        # 4) meta 안의 별칭이나 추가 정보가 있다면
        meta = c.get("meta") or {}
        if isinstance(meta, dict):
            for k, v in meta.items():
                if not v:
                    continue
                for t in split_parenthetical_tokens(str(v)):
                    if len(t) <= 30:
                        variants.add(t)

        # register
        for v in variants:
            key = normalize_name(v)
            if not key:
                continue
            index.setdefault(key, []).append(i)

    return index


def resolve_name_to_chefs(name: str, idx: Dict[str, List[int]], chefs: List[Dict[str, Any]]) -> List[int]:
    """
    이름(별칭/본명)을 chef index로 매핑.
    - 1차: normalize exact
    - 2차: 괄호 토큰 분리 후 각각 시도
    """
    candidates: List[int] = []

    key = normalize_name(name)
    if key in idx:
        candidates.extend(idx[key])

    if not candidates:
        for t in split_parenthetical_tokens(name):
            k2 = normalize_name(t)
            if k2 in idx:
                candidates.extend(idx[k2])

    # dedup
    out = []
    seen = set()
    for c in candidates:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


# =========================
# 3) Apply Results
# =========================
def upsert_season_result(chef: Dict[str, Any], season: int, payload: Dict[str, Any]) -> None:
    """
    chef['meta']['ranking']에 순위 정보를 추가
    - season1.json 구조에 맞춰 meta.ranking 사용
    """
    if "meta" not in chef or chef["meta"] is None:
        chef["meta"] = {}
    
    chef["meta"]["ranking"] = {
        "season": season,
        "stageCode": payload["stage_code"],
        "round": payload["round"],
        "labelKo": payload["label_ko"],
        "rankMin": payload.get("rank_min"),
        "rankMax": payload.get("rank_max"),
        "sourceRef": payload["source_ref"],
    }


def apply_buckets(
    chefs: List[Dict[str, Any]],
    season: int,
    buckets: List[Dict[str, Any]],
    source_ref: str = "namu_wiki_result_image",
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    returns:
      summary, unmatched_records
    """
    idx = build_variant_index(chefs)

    unmatched: List[Dict[str, Any]] = []
    touched_chefs: Set[int] = set()

    # stage별로 실제로 몇 명이 매칭됐는지 통계
    stage_stats: Dict[str, int] = {}

    for b in buckets:
        stage_code = b["stage_code"]
        round_no = b["round"]
        label_ko = b["label_ko"]
        rank_min = b.get("rank_min")
        rank_max = b.get("rank_max")
        names = b.get("names") or []

        matched_set: Set[int] = set()
        missing_names: List[str] = []

        for nm in names:
            hits = resolve_name_to_chefs(nm, idx, chefs)
            if not hits:
                missing_names.append(nm)
                continue
            for h in hits:
                matched_set.add(h)

        # apply to matched chefs
        for chef_idx in sorted(matched_set):
            payload = {
                "season": season,
                "stage_code": stage_code,
                "round": round_no,
                "label_ko": label_ko,
                "rank_min": rank_min,
                "rank_max": rank_max,
                "source_ref": source_ref,
            }
            upsert_season_result(chefs[chef_idx], season, payload)
            touched_chefs.add(chef_idx)

        stage_stats[stage_code] = len(matched_set)

        if missing_names:
            unmatched.append(
                {
                    "season": season,
                    "stage_code": stage_code,
                    "label_ko": label_ko,
                    "missing_names": missing_names,
                }
            )

    summary = {
        "season": season,
        "total_chefs": len(chefs),
        "chefs_updated": len(touched_chefs),
        "stage_match_counts": stage_stats,
        "unmatched_stage_count": len([u for u in unmatched if u.get("missing_names")]),
    }
    return summary, unmatched


# =========================
# 4) CLI / IO
# =========================
def main():
    # 프로젝트 루트 경로
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    json_path = project_root / "client" / "public" / "data" / "all-seasons.json"
    
    if not json_path.exists():
        print(f"❌ 파일을 찾을 수 없습니다: {json_path}")
        return

    print(f"📖 데이터 로드 중: {json_path}")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    chefs = data.get("chefs", [])
    if not chefs:
        print("❌ chefs 데이터가 비어있습니다.")
        return

    print(f"총 {len(chefs)}명의 셰프 데이터 발견\n")

    # 순위 정보 적용
    season = 2
    summary, unmatched = apply_buckets(
        chefs=chefs,
        season=season,
        buckets=SEASON_2_BUCKETS,
        source_ref="namu_wiki_result_image",
    )

    # 업데이트된 데이터를 다시 저장
    print(f"\n💾 저장 중: {json_path}")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ 완료!")
    print(f"\n📊 요약:")
    print(f"  - 총 셰프 수: {summary['total_chefs']}")
    print(f"  - 업데이트된 셰프: {summary['chefs_updated']}")
    print(f"  - 단계별 매칭 수: {summary['stage_match_counts']}")
    
    if unmatched:
        print(f"\n⚠ 매칭되지 않은 이름 ({len(unmatched)}개 단계):")
        for u in unmatched:
            if u.get('missing_names'):
                print(f"  [{u['stage_code']}] {', '.join(u['missing_names'][:5])}")
                if len(u['missing_names']) > 5:
                    print(f"    ... 외 {len(u['missing_names']) - 5}명")
    
    print("\n📋 사용 예시:")
    print("  - meta.ranking.stageCode로 필터링: 'WINNER', 'RUNNER_UP', 'SEMIFINAL_ELIM' 등")
    print("  - meta.ranking.round로 정렬: 1-6")
    print("  - meta.ranking.labelKo로 표시: 각 단계의 한글 설명")


if __name__ == "__main__":
    main()