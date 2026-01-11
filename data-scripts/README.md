# 데이터 입출력 스크립트

레스토랑 데이터를 파싱하고 데이터베이스에 저장/업데이트하는 파이썬 스크립트

## 설치

```bash
pip install -r requirements.txt
```

## 사용법

```bash
# HTML 파싱
python data-scripts/parse.py

# 순위/탈락 정보 추가
python data-scripts/add_ranking.py

# 초기 데이터 입력
python data-scripts/seed.py

# 데이터 업데이트
python data-scripts/update.py
```

## 폴더 구조

- `parse.py` - HTML 파싱
- `add_ranking.py` - 순위/탈락 단계 정보 추가
- `seed.py` - DB 초기 데이터 삽입
- `update.py` - DB 데이터 업데이트
- `raw/` - 원본 HTML 파일 저장
