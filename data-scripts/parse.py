import re
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

import pandas as pd
import requests
from bs4 import BeautifulSoup
from bs4.element import Tag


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


# =========================
# Constants / Utils
# =========================
SECTION_ID_RE = re.compile(r"^s-(\d+)\.(\d+)$")  # e.g. s-2.1, s-3.55


def load_soup(html_path: str) -> BeautifulSoup:
    p = Path(html_path)
    if not p.exists():
        raise FileNotFoundError(f"HTML file not found: {html_path}")
    html = p.read_text(encoding="utf-8", errors="ignore")
    return BeautifulSoup(html, "html.parser")


def infer_tier(section_id: str) -> Optional[str]:
    # This page uses: s-2.* => 백수저, s-3.* => 흑수저
    if section_id.startswith("s-2."):
        return "백수저"
    if section_id.startswith("s-3."):
        return "흑수저"
    return None


def _norm_href(href: str) -> str:
    href = (href or "").strip()
    # handle protocol-relative URLs like //...
    if href.startswith("//"):
        return "https:" + href
    return href


def extract_link_items(node: Tag) -> List[Dict[str, str]]:
    """
    Collect all <a href> under node.
    - label priority: anchor text > img alt > title > ""
    - de-duplicate by href
    """
    items: List[Dict[str, str]] = []

    for a in node.find_all("a", href=True):
        href = _norm_href(a.get("href"))
        if not href:
            continue

        label = a.get_text(" ", strip=True)
        if not label:
            img = a.find("img", alt=True)
            if img and img.get("alt"):
                label = img["alt"].strip()
        if not label and a.get("title"):
            label = str(a.get("title")).strip()

        items.append({"href": href, "label": label or ""})

    # de-duplicate by href
    seen = set()
    out: List[Dict[str, str]] = []
    for it in items:
        if it["href"] in seen:
            continue
        seen.add(it["href"])
        out.append(it)

    return out


def merge_link_items(a: List[Dict[str, str]], b: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Merge two link lists, de-dup by href; keep first label encountered."""
    out: List[Dict[str, str]] = []
    seen = set()
    for lst in (a or [], b or []):
        for it in lst:
            href = it.get("href")
            if not href or href in seen:
                continue
            seen.add(href)
            out.append({"href": href, "label": it.get("label", "")})
    return out


# =========================
# DOM Traversal Helpers
# =========================
def iter_tables_until_next_h3(h3: Tag) -> List[Tag]:
    tables: List[Tag] = []
    for el in h3.next_elements:
        if isinstance(el, Tag) and el.name == "h3" and el is not h3:
            break
        if isinstance(el, Tag) and el.name == "table":
            tables.append(el)
    return tables


def extract_description_before_first_table(h3: Tag, tables: List[Tag]) -> Optional[str]:
    desc_parts: List[str] = []
    first_table = tables[0] if tables else None

    for el in h3.next_elements:
        if isinstance(el, Tag) and el.name == "h3" and el is not h3:
            break
        if first_table is not None and el is first_table:
            break
        if isinstance(el, Tag) and el.name in ("p", "blockquote"):
            t = el.get_text(" ", strip=True)
            if t:
                desc_parts.append(t)

    desc = " ".join(desc_parts).strip()
    return desc or None


# =========================
# Table Parsing (UPDATED)
# =========================
def parse_first_table_as_meta_and_restaurants(table: Tag) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """
    UPDATED LOGIC:
    - '운영' row starts a restaurant block
    - Restaurant name comes from:
        (1) first <a> with text in 운영 cell, else
        (2) cell text before '|'
    - Restaurant links are collected from:
        운영 cell's <a href> (includes icon anchors)
      PLUS (if present) '링크' row's <a href>
    - Chef-level meta may appear before first '운영' (e.g., '본명')
    """
    chef_meta: Dict[str, Any] = {}
    restaurants: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for tr in table.find_all("tr"):
        cells = tr.find_all(["th", "td"])
        if len(cells) < 2:
            continue

        key = cells[0].get_text(" ", strip=True)
        val_cell = cells[1]

        # --- Start a restaurant block ---
        if key == "운영":
            if current:
                restaurants.append(current)

            # restaurant name: prefer anchor text, fallback to raw cell text before '|'
            name = None
            for a in val_cell.find_all("a"):
                t = a.get_text(" ", strip=True)
                if t:
                    name = t
                    break
            if not name:
                raw = val_cell.get_text(" ", strip=True)
                name = raw.split("|")[0].strip()

            current = {
                "restaurant_name": name,
                # 핵심: 운영 셀 안의 모든 링크(텍스트/아이콘) 수집
                "restaurant_links": extract_link_items(val_cell),
            }
            continue

        # --- Link row (if exists) : merge into current restaurant_links ---
        if key == "링크":
            link_items = extract_link_items(val_cell)
            if current is None:
                chef_meta["links"] = merge_link_items(chef_meta.get("links", []), link_items)
            else:
                current["restaurant_links"] = merge_link_items(current.get("restaurant_links", []), link_items)
            continue

        # --- Other fields ---
        val = val_cell.get_text(" ", strip=True)

        if current is None:
            # chef-level meta before first restaurant
            chef_meta[key] = val
        else:
            if key == "주소":
                current["address"] = val
            else:
                current[key] = val

    if current:
        restaurants.append(current)

    # drop invalid blocks
    restaurants = [r for r in restaurants if r.get("restaurant_name")]

    return chef_meta, restaurants


# =========================
# Page-Level Parsing
# =========================
def parse_chefs_from_namu_html(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """
    Returns:
      {
        chef_name, tier, section_id, description,
        chef_meta: {...},
        restaurants: [
          { restaurant_name, address?, restaurant_links: [{href,label},...], ... }
        ]
      }
    """
    results: List[Dict[str, Any]] = []

    for h3 in soup.find_all("h3"):
        a = h3.find("a", id=SECTION_ID_RE)
        name_span = h3.find("span", id=lambda x: x and not x.startswith("s-"))

        if not a or not name_span:
            continue

        section_id = a["id"].strip()
        chef_name = name_span["id"].strip()
        tier = infer_tier(section_id)

        tables = iter_tables_until_next_h3(h3)
        description = extract_description_before_first_table(h3, tables)

        chef_meta: Dict[str, Any] = {}
        restaurants: List[Dict[str, Any]] = []

        if tables:
            chef_meta, restaurants = parse_first_table_as_meta_and_restaurants(tables[0])

        results.append(
            {
                "chef_name": chef_name,
                "tier": tier,
                "section_id": section_id,
                "description": description,
                "chef_meta": chef_meta,
                "restaurants": restaurants,
            }
        )

    return results


# =========================
# Flatten + Export
# =========================
def flatten_to_dataframes(chefs: List[Dict[str, Any]]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    chef_rows: List[Dict[str, Any]] = []
    rest_rows: List[Dict[str, Any]] = []

    for c in chefs:
        chef_rows.append(
            {
                "chef_name": c["chef_name"],
                "tier": c["tier"],
                "section_id": c["section_id"],
                "description": c["description"],
                **{f"meta_{k}": v for k, v in (c.get("chef_meta") or {}).items() if k != "links"},
                # chef-level links (rare) -> join for csv
                "meta_links": " | ".join([x["href"] for x in (c.get("chef_meta", {}).get("links") or [])])
                if isinstance(c.get("chef_meta", {}).get("links"), list)
                else "",
            }
        )

        if c.get("restaurants"):
            for r in c["restaurants"]:
                links = r.get("restaurant_links") or []
                link_hrefs = " | ".join([x.get("href", "") for x in links if x.get("href")])

                row = {
                    "chef_name": c["chef_name"],
                    "tier": c["tier"],
                    "section_id": c["section_id"],
                    "restaurant_name": r.get("restaurant_name"),
                    "address": r.get("address"),
                    # CSV-friendly link list
                    "restaurant_links": link_hrefs,
                }

                # keep any extra fields
                for k, v in r.items():
                    if k in ("restaurant_name", "address", "restaurant_links"):
                        continue
                    if k == "restaurant_links":
                        continue
                    row[k] = v

                rest_rows.append(row)
        else:
            rest_rows.append(
                {
                    "chef_name": c["chef_name"],
                    "tier": c["tier"],
                    "section_id": c["section_id"],
                    "restaurant_name": None,
                    "address": None,
                    "restaurant_links": "",
                }
            )

    return pd.DataFrame(chef_rows), pd.DataFrame(rest_rows)


def main(html_path: str, out_dir: str = "./out") -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    soup = load_soup(html_path)
    parsed_chefs = parse_chefs_from_namu_html(soup)

    # === 서버 호환 JSON 생성 ===
    print("\n=== 주소 → 좌표 변환 중 ===")
    
    chefs = []
    restaurants = []
    appearances = []
    rest_counter = 1
    
    for c in parsed_chefs:
        chef_id = c["section_id"].replace("s-", "chef-").replace(".", "-")
        
        # 셰프 메타정보에서 본명 추출
        chef_meta = c.get("chef_meta", {})
        real_name = chef_meta.get("본명")
        
        chefs.append({
            "id": chef_id,
            "nameKo": c["chef_name"],
            "realName": real_name,  # 본명 (있는 경우)
            "team": "WHITE" if c["tier"] == "백수저" else "BLACK",
            "description": c.get("description"),  # 셰프 설명
            "tags": [],
            "imageUrl": None,
            "meta": chef_meta  # 기타 메타정보 (본명, SNS 등)
        })
        
        if c.get("restaurants"):
            for r in c["restaurants"]:
                # address 키 또는 주소 키 둘 다 체크
                address = r.get("address") or r.get("주소")
                restaurant_name = r.get("restaurant_name")
                
                if not address or not restaurant_name:
                    continue
                
                coords = geocode_address(address)
                if not coords:
                    continue
                
                lat, lng = coords
                rest_id = f"rest-{rest_counter}"
                rest_counter += 1
                
                # 링크 변환: [{href, label}] → {naver: ..., kakao: ...}
                raw_links = r.get("restaurant_links", [])
                links_dict = {}
                for link_item in raw_links:
                    href = link_item.get("href", "")
                    if "map.naver" in href or "naver.me" in href:
                        links_dict["naver"] = href
                    elif "map.kakao" in href or "kakao" in href:
                        links_dict["kakao"] = href
                    elif "instagram" in href:
                        links_dict["instagram"] = href
                    elif href:
                        if "other" not in links_dict:
                            links_dict["other"] = href
                
                restaurants.append({
                    "id": rest_id,
                    "nameKo": restaurant_name,
                    "address": address,
                    "lat": lat,
                    "lng": lng,
                    "region": None,
                    "links": links_dict,
                    "tags": []
                })
                
                appearances.append({
                    "id": len(appearances) + 1,
                    "chefId": chef_id,
                    "restaurantId": rest_id,
                    "season": 1,
                    "episode": None,
                    "round": None,
                    "rank": None
                })
    
    data = {
        "chefs": chefs,
        "restaurants": restaurants,
        "appearances": appearances
    }
    
    json_path = out / "chefs-data-s2.json"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Quick diagnostics
    link_counts = []
    for c in parsed_chefs:
        for r in c.get("restaurants", []):
            link_counts.append(len(r.get("restaurant_links") or []))

    print(f"\n[OK] chefs: {len(chefs)}")
    print(f"[OK] restaurants: {len(restaurants)}")
    print(f"[OK] appearances: {len(appearances)}")
    print(f"[OK] JSON saved: {json_path}")
    if link_counts:
        print(f"[OK] restaurants with >=1 link: {sum(1 for n in link_counts if n >= 1)} / {len(link_counts)}")
        print(f"[INFO] avg links per restaurant: {sum(link_counts)/len(link_counts):.2f}")


if __name__ == "__main__":
    main("./raw/흑백요리사_ 요리 계급 전쟁(시즌 2)_참가자 - 나무위키.html", "./out")
