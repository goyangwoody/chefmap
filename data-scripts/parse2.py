"""
parse_namu_participants.py

NamuWiki(나무위키)에서 저장한 '흑백요리사: 요리 계급 전쟁 (시즌 N) / 참가자' HTML 파일을
기존 season1.json과 동일한 포맷(JSON)으로 파싱합니다.

- 핵심 요구 반영:
  - 표(table)에서 '운영' 행의 텍스트 링크뿐 아니라, 아이콘(예: 캐치테이블 아이콘) 안에 숨겨진 href도 모두 수집
  - '링크' 행의 아이콘 링크(인스타/유튜브 등)도 수집
  - 시즌2처럼 '본명'이 없는 케이스도 처리 (None)
  - 백/흑(백수저/흑수저)은 상위 헤더를 역추적하여 판정 (fallback: section_id 2.*=백, 3.*=흑)

출력 형식 (season1.json과 호환):
  {
    "chefs": [...],
    "restaurants": [...],
    "appearances": [...]
  }

사용 예:
  python parse2.py --html "./raw/흑백요리사_ 요리 계급 전쟁(시즌 2)_참가자 - 나무위키.html" --season 2 --out season2.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Optional, Tuple
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup, Tag  # pip install beautifulsoup4


# =========================
# Load .env for API Key
# =========================
env_path = Path(__file__).resolve().parent.parent / ".env"
if env_path.exists():
    with open(env_path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value


# =========================
# Geocoding
# =========================
KAKAO_API_KEY = os.getenv("KAKAO_API_KEY")

if not KAKAO_API_KEY:
    print("[WARNING] KAKAO_API_KEY가 설정되지 않았습니다. 좌표 변환을 건너뜁니다.")
else:
    print(f"[INFO] KAKAO_API_KEY 로드 완료: {KAKAO_API_KEY[:10]}...")


def geocode_address(address: str) -> Optional[Tuple[float, float]]:
    """카카오 API를 사용하여 주소를 좌표로 변환"""
    if not address or not KAKAO_API_KEY:
        return None
    
    url = "https://dapi.kakao.com/v2/local/search/address.json"
    headers = {"Authorization": f"KakaoAK {KAKAO_API_KEY}"}
    params = {"query": address}
    
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("documents"):
            doc = data["documents"][0]
            lng = float(doc["x"])
            lat = float(doc["y"])
            print(f"  ✓ {address[:40]}... → ({lat:.4f}, {lng:.4f})")
            return (lat, lng)
        else:
            print(f"  ✗ 좌표 변환 실패: {address[:50]}")
            return None
    except Exception as e:
        print(f"  ✗ Geocoding 오류: {e}")
        return None
    finally:
        time.sleep(0.1)  # API 호출 제한 방지


TABLE_CLASS_KEYWORD = "XrDIkehY"  # 나무위키 내 프로필 표 클래스에 공통으로 포함되는 키워드


def infer_link_type(url: str, icon_alt: Optional[str] = None) -> str:
    """도메인/아이콘 alt 기반으로 링크 타입을 추정."""
    netloc = urlparse(url).netloc.lower()
    alt = (icon_alt or "").lower()

    if "인스타" in alt or "instagram.com" in netloc:
        return "instagram"
    if "유튜브" in alt or "youtube.com" in netloc or "youtu.be" in netloc:
        return "youtube"
    if "캐치테이블" in alt or "catchtable" in netloc:
        return "catchtable"
    if "naver.me" in netloc or "map.naver.com" in netloc or netloc.endswith("naver.com"):
        return "naver_map"
    if "kakao" in netloc or "kko.to" in netloc:
        return "kakao_map"
    if "google" in netloc or "goo.gl" in netloc:
        return "google_maps"

    return "other"


def extract_links(container: Tag) -> list[dict[str, Any]]:
    """
    container(td 등) 안에서 a[href]를 모두 수집.
    - 텍스트가 비어 있어도(아이콘 링크) href가 있으면 수집
    - edit 링크 등 불필요한 링크는 제외
    """
    out: list[dict[str, Any]] = []

    for a in container.find_all("a", href=True):
        href = (a.get("href") or "").strip()
        if not href:
            continue

        # 상대경로/앵커는 대부분 아이콘/내부용이므로 제외
        if href.startswith("./") or href.startswith("#"):
            continue

        # http(s)만 보존
        if not (href.startswith("http://") or href.startswith("https://")):
            continue

        # 나무위키 편집 링크 제외
        if "namu.wiki/edit/" in href:
            continue

        text = a.get_text(" ", strip=True) or None

        img = a.find("img", alt=True)
        icon_alt = img.get("alt").strip() if img and img.get("alt") else None

        out.append(
            {
                "type": infer_link_type(href, icon_alt),
                "url": href,
                "text": text,         # 아이콘-only면 None
                "icon_alt": icon_alt, # 예: "캐치테이블 아이콘", "인스타그램 아이콘"
                "title": a.get("title"),
            }
        )

    # url 기준 중복 제거(등장 순서 유지)
    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for item in out:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        uniq.append(item)
    return uniq


def find_info_table(h3: Tag) -> Optional[Tag]:
    """h3 이후에 등장하는 첫 번째 프로필 표(table)를 찾는다."""
    for el in h3.next_elements:
        if isinstance(el, Tag) and el.name == "table":
            classes = " ".join(el.get("class", []))
            if TABLE_CLASS_KEYWORD in classes:
                return el
    return None


def parse_info_table(table: Tag) -> dict[str, list[Tag]]:
    """표의 (라벨->값 td 리스트) 형태로 파싱."""
    info: dict[str, list[Tag]] = {}
    for tr in table.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 2:
            continue
        label = tds[0].get_text(" ", strip=True)
        value_td = tds[1]
        info.setdefault(label, []).append(value_td)
    return info


def find_nearest_spoon(h3: Tag) -> Optional[str]:
    """
    h3 기준으로 이전(h2/h1) 헤더를 역추적해서 백/흑을 판정.
    fallback: section_id 2.* => 백, 3.* => 흑
    """
    for prev in h3.find_all_previous(["h2", "h1"]):
        t = prev.get_text(" ", strip=True)
        if "백수저" in t:
            return "백"
        if "흑수저" in t:
            return "흑"

    a = h3.find("a", id=True)
    if a:
        sid = a["id"].removeprefix("s-")
        if sid.startswith("2."):
            return "백"
        if sid.startswith("3."):
            return "흑"
    return None


def get_section_id(h3: Tag) -> Optional[str]:
    a = h3.find("a", id=True)
    return a["id"].removeprefix("s-") if a else None


def get_nickname_and_wiki(h3: Tag) -> tuple[str, Optional[str]]:
    """
    참가자 별칭(닉네임)과 해당 인물 나무위키 문서 링크를 추출.
    """
    span = h3.find("span", id=True)
    nickname: Optional[str] = None
    wiki_url: Optional[str] = None

    if span:
        nickname = span.get("id") or span.get_text(" ", strip=True) or None
        a = span.find("a", href=True)
        if a and (a.get("href") or "").startswith("https://namu.wiki/w/"):
            wiki_url = a["href"]

    if not nickname:
        # fallback: "3.1. XXX [편집]" 형태에서 숫자/편집 제거
        raw = re.sub(r"\[편집\]", "", h3.get_text(" ", strip=True)).strip()
        nickname = re.sub(r"^\d+(\.\d+)*\.\s*", "", raw).strip()

    return nickname, wiki_url


def derive_names_from_display(display: Optional[str]) -> Optional[list[str]]:
    """
    운영 display 문자열에서 업장명을 대략 추출(링크가 없는 케이스 대비).
    - 구분자: '/', '|', '•', '·' 등
    """
    if not display:
        return None
    parts = [p.strip() for p in re.split(r"[\/|•·]+", display) if p.strip()]
    out: list[str] = []
    for p in parts:
        if p not in out:
            out.append(p)
    return out or None


def parse_participant(h3: Tag, season: int) -> dict[str, Any]:
    sid = get_section_id(h3)
    spoon = find_nearest_spoon(h3)
    nickname, wiki_url = get_nickname_and_wiki(h3)

    table = find_info_table(h3)
    if not table:
        # 동일 파일 내 예외 구조 방지용
        return {
            "season": season,
            "section_id": sid,
            "spoon": spoon,
            "nickname": nickname,
            "namu_wiki_url": wiki_url,
            "real_name": None,
            "address": None,
            "operating": None,
            "links": None,
        }

    info = parse_info_table(table)

    real_name = None
    if info.get("본명"):
        real_name = info["본명"][0].get_text(" ", strip=True) or None

    address = None
    if info.get("주소"):
        texts: list[str] = []
        for td in info["주소"]:
            t = td.get_text(" ", strip=True)
            if t and t not in texts:
                texts.append(t)
        address = " / ".join(texts) if texts else None

    operating = None
    if info.get("운영"):
        displays: list[str] = []
        links: list[dict[str, Any]] = []
        for td in info["운영"]:
            displays.append(td.get_text(" ", strip=True))
            links.extend(extract_links(td))

        display = " / ".join([d for d in displays if d]) if displays else None

        names: list[str] = []
        # 링크에 텍스트가 있는 경우(예: naver map의 업장명) 우선
        for l in links:
            if l.get("text") and l["text"] not in names:
                names.append(l["text"])
        # 링크 텍스트가 없으면 display를 분해해서 names를 채움
        if not names:
            names = derive_names_from_display(display) or []

        operating = {
            "display": display,
            "names": names or None,
            "links": links,  # 여기 안에 "아이콘-only 링크"도 포함됨(핵심 요구)
            "primary_map_url": next(
                (l["url"] for l in links if l["type"] in ["naver_map", "kakao_map", "google_maps"]),
                None,
            ),
            "reservation_url": next((l["url"] for l in links if l["type"] == "catchtable"), None),
        }

    ext_links = None
    if info.get("링크"):
        links: list[dict[str, Any]] = []
        for td in info["링크"]:
            links.extend(extract_links(td))
        ext_links = links or None

    return {
        "season": season,
        "section_id": sid,
        "spoon": spoon,  # "백" or "흑" or None
        "nickname": nickname,
        "namu_wiki_url": wiki_url,
        "real_name": real_name,
        "address": address,
        "operating": operating,
        "links": ext_links,
    }


def iter_candidate_h3s(soup: BeautifulSoup) -> list[Tag]:
    """
    시즌1/2 모두에서 잘 동작하도록, 기본적으로:
    - class="vFM07+su"인 h3
    - id가 "s-2.xx" 또는 "s-3.xx" 형태인 것만 후보로 취급
    """
    h3s = soup.find_all("h3", class_="vFM07+su")
    out: list[Tag] = []
    for h3 in h3s:
        a = h3.find("a", id=True)
        if not a:
            continue
        if re.match(r"^s-(2|3)\.\d+$", a["id"]):
            out.append(h3)
    return out


def convert_to_compatible_format(records: list[dict], season: int) -> dict:
    """
    파싱된 레코드를 season1.json과 호환되는 형식으로 변환
    
    출력 형식:
    {
        "chefs": [...],
        "restaurants": [...],
        "appearances": [...]
    }
    """
    chefs = []
    restaurants = []
    appearances = []
    rest_counter = 1
    
    print("\n=== 주소 → 좌표 변환 중 ===")
    
    for record in records:
        # Chef ID 생성: section_id "2.1" -> "chef-s2-2-1" (시즌 포함)
        section_id = record.get("section_id") or ""
        chef_id = f"chef-s{season}-{section_id.replace('.', '-')}"
        
        # 팀 결정 (백수저 = WHITE, 흑수저 = BLACK)
        spoon = record.get("spoon")
        team = "WHITE" if spoon == "백" else "BLACK"
        
        # 셰프 정보 생성
        chef = {
            "id": chef_id,
            "nameKo": record.get("nickname"),
            "realName": record.get("real_name"),
            "team": team,
            "description": None,  # 기본값 (나중에 업데이트 가능)
            "tags": [],
            "imageUrl": None,
            "meta": {}
        }
        
        # 외부 링크 정보 저장 (인스타그램, 유튜브 등)
        ext_links = record.get("links") or []
        for link in ext_links:
            link_type = link.get("type")
            if link_type == "instagram":
                chef["meta"]["instagram"] = link.get("url")
            elif link_type == "youtube":
                chef["meta"]["youtube"] = link.get("url")
        
        # 나무위키 URL 저장
        if record.get("namu_wiki_url"):
            chef["meta"]["namuWikiUrl"] = record.get("namu_wiki_url")
        
        chefs.append(chef)
        
        # 레스토랑 정보 처리
        operating = record.get("operating")
        if operating:
            address = record.get("address")
            names = operating.get("names") or []
            links = operating.get("links") or []
            
            # 각 레스토랑에 대해 처리
            for name in names if names else [operating.get("display")]:
                if not name:
                    continue
                
                # 좌표 변환
                coords = geocode_address(address) if address else None
                lat, lng = coords if coords else (None, None)
                
                rest_id = f"rest-s{season}-{rest_counter}"
                rest_counter += 1
                
                # 링크 변환
                links_dict = {}
                for link in links:
                    link_type = link.get("type")
                    url = link.get("url")
                    if link_type == "naver_map":
                        links_dict["naver"] = url
                    elif link_type == "kakao_map":
                        links_dict["kakao"] = url
                    elif link_type == "catchtable":
                        links_dict["catchtable"] = url
                    elif link_type == "instagram":
                        links_dict["instagram"] = url
                
                restaurant = {
                    "id": rest_id,
                    "nameKo": name,
                    "address": address,
                    "lat": lat,
                    "lng": lng,
                    "region": None,
                    "links": links_dict,
                    "tags": []
                }
                restaurants.append(restaurant)
                
                # 출연 정보
                appearance = {
                    "id": len(appearances) + 1,
                    "chefId": chef_id,
                    "restaurantId": rest_id,
                    "season": season,
                    "episode": None,
                    "round": None,
                    "rank": None
                }
                appearances.append(appearance)
    
    return {
        "chefs": chefs,
        "restaurants": restaurants,
        "appearances": appearances
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True, help="나무위키에서 저장한 HTML 파일 경로")
    ap.add_argument("--season", required=True, type=int, help="시즌 번호 (예: 1, 2)")
    ap.add_argument("--out", required=True, help="출력 JSON 파일 경로")
    args = ap.parse_args()

    html_path = Path(args.html)
    if not html_path.exists():
        raise FileNotFoundError(f"HTML not found: {html_path}")

    html = html_path.read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")

    h3s = iter_candidate_h3s(soup)
    records = [parse_participant(h3, season=args.season) for h3 in h3s]
    
    # 기존 형식으로 변환
    data = convert_to_compatible_format(records, season=args.season)
    
    out_path = Path(args.out)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n[OK] 셰프: {len(data['chefs'])}명")
    print(f"[OK] 레스토랑: {len(data['restaurants'])}개")
    print(f"[OK] 출연 정보: {len(data['appearances'])}개")
    print(f"[OK] JSON 저장: {out_path}")


if __name__ == "__main__":
    main()
