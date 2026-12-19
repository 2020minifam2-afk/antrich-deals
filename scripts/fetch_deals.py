#!/usr/bin/env python3
"""ANTRICH 특가 — 쿠팡 파트너스 Open API 데이터 수집 스크립트

GitHub Actions(또는 로컬)에서 실행해 `data/deals.json`을 갱신합니다.

자격증명 처리
- GitHub Actions: 저장소 Secrets의 환경변수 `COUPANG_ACCESS_KEY`, `COUPANG_SECRET_KEY`를 사용합니다.
- 로컬(Pickle 워크스페이스): `COUPANG_ACCESS_KEY`가 없으면 기존 `vault api-gateway.coupang.com`
  로그인에서 Access Key를 읽고, `COUPANG_SECRET_KEY`가 없으면 `COUPANG_PARTNERS_SECRET_KEY`
  (vault 명명 비밀값) 환경변수를 사용합니다. 어떤 자격증명 값도 출력/저장하지 않습니다.

사용법
    COUPANG_ACCESS_KEY=... COUPANG_SECRET_KEY=... python3 scripts/fetch_deals.py
    python3 scripts/fetch_deals.py --output data/deals.json
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import hmac
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DOMAIN = "https://api-gateway.coupang.com"
GOLDBOX_PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/goldbox"
BEST_CATEGORY_PATH = "/v2/providers/affiliate_open_api/apis/openapi/v1/products/bestcategories"

# 수집할 베스트 카테고리 (2026-12-20 기준 활성 카테고리 ID 확인)
BEST_CATEGORIES = [
    {"id": 1016, "limit": 30},  # 가전디지털
    {"id": 1001, "limit": 30},  # 식품
    {"id": 1012, "limit": 20},  # 로켓프레시
    {"id": 1017, "limit": 30},  # 생활용품
    {"id": 1013, "limit": 20},  # 주방용품
    {"id": 1010, "limit": 30},  # 뷰티
    {"id": 1002, "limit": 20},  # 패션잡화
    {"id": 1003, "limit": 20},  # 패션의류
    {"id": 1011, "limit": 15},  # 출산/유아
    {"id": 1015, "limit": 15},  # 문구/사무용품
    {"id": 1018, "limit": 15},  # 자동차용품
    {"id": 1022, "limit": 15},  # 반려/애완용품
    {"id": 1019, "limit": 10},  # 도서/음반
]

# API 원본 카테고리명 -> 사이트 필터 그룹
GROUP_MAP = {
    "식품": "food-living",
    "로켓프레시": "food-living",
    "생활용품": "food-living",
    "주방용품": "food-living",
    "가구/홈인테리어": "food-living",
    "가전디지털": "tech",
    "뷰티": "beauty-fashion",
    "패션잡화": "beauty-fashion",
    "패션의류": "beauty-fashion",
    "출산/유아": "life-hobby",
    "문구/사무용품": "life-hobby",
    "자동차용품": "life-hobby",
    "반려/애완용품": "life-hobby",
    "스포츠/레저용품": "life-hobby",
    "국내투어": "life-hobby",
    "도서/음반": "life-hobby",
}

GROUPS = [
    {"id": "all", "label": "전체"},
    {"id": "goldbox", "label": "골드박스"},
    {"id": "food-living", "label": "식품·생필품"},
    {"id": "tech", "label": "가전·디지털"},
    {"id": "beauty-fashion", "label": "뷰티·패션"},
    {"id": "life-hobby", "label": "생활·취미"},
]

DISCLAIMER = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
SUB_ID = os.environ.get("COUPANG_SUB_ID", "antrichweb").strip()
KST = datetime.timezone(datetime.timedelta(hours=9))


def get_access_key() -> str:
    key = os.environ.get("COUPANG_ACCESS_KEY", "").strip()
    if key:
        return key
    # 로컬(Pickle 워크스페이스) 기존 vault 연동 방식 그대로 사용
    res = subprocess.run(
        ["vault", "api-gateway.coupang.com"],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(res.stdout)
    if isinstance(data, dict):
        if isinstance(data.get("data"), dict) and "username" in data["data"]:
            return data["data"]["username"]
        if "username" in data:
            return data["username"]
    raise RuntimeError("Access Key를 찾을 수 없습니다 (COUPANG_ACCESS_KEY 또는 vault 로그인).")


def get_secret_key() -> str:
    key = os.environ.get("COUPANG_SECRET_KEY", "").strip()
    if key:
        return key
    # 로컬: vault 명명 비밀값 COUPANG_PARTNERS_SECRET_KEY 환경변수
    key = os.environ.get("COUPANG_PARTNERS_SECRET_KEY", "").strip()
    if key:
        return key
    raise RuntimeError("Secret Key가 없습니다 (COUPANG_SECRET_KEY 또는 COUPANG_PARTNERS_SECRET_KEY).")


def sign(method: str, path: str, query: str, access_key: str, secret_key: str) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    signed_date = now.strftime("%y%m%dT%H%M%SZ")
    message = f"{signed_date}{method}{path}{query}"
    signature = hmac.new(secret_key.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()
    return (
        f"CEA algorithm=HmacSHA256, access-key={access_key}, "
        f"signed-date={signed_date}, signature={signature}"
    )


def call_api(method: str, path: str, query: str, access_key: str, secret_key: str) -> dict:
    url = f"{DOMAIN}{path}" + (f"?{query}" if query else "")
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": sign(method, path, query, access_key, secret_key),
            "Content-Type": "application/json;charset=UTF-8",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        return {"rCode": f"HTTP_{e.code}", "rMessage": str(e.reason), "body": body}


def call_with_retry(method: str, path: str, query: str, access: str, secret: str) -> dict:
    res = call_api(method, path, query, access, secret)
    if str(res.get("rCode")) != "0":
        time.sleep(2.0)
        res = call_api(method, path, query, access, secret)
    return res


def price_int(value) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return 0


def normalize(raw: dict, *, is_goldbox: bool, group: str, rank: int, source: str) -> dict:
    category = str(raw.get("categoryName") or "").strip()
    return {
        "id": str(raw.get("productId") or ""),
        "name": str(raw.get("productName") or "").strip(),
        "price": price_int(raw.get("productPrice")),
        "image": str(raw.get("productImage") or ""),
        "url": str(raw.get("productUrl") or ""),
        "category": category,
        "group": group,
        "isGoldbox": is_goldbox,
        "isRocket": bool(raw.get("isRocket")),
        "isFreeShipping": bool(raw.get("isFreeShipping")),
        "rank": rank,
        "source": source,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="ANTRICH 특가 데이터 수집")
    parser.add_argument("--output", default="data/deals.json")
    parser.add_argument("--no-goldbox", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    access = get_access_key()
    secret = get_secret_key()

    items: list[dict] = []
    seen: set[str] = set()
    errors: list[str] = []

    # 1) 골드박스 (오늘의 특가)
    goldbox_query = urllib.parse.urlencode({"subId": SUB_ID}) if SUB_ID else ""
    goldbox_res = call_with_retry("GET", GOLDBOX_PATH, goldbox_query, access, secret)
    goldbox_items = goldbox_res.get("data") if isinstance(goldbox_res.get("data"), list) else []
    if str(goldbox_res.get("rCode")) != "0":
        errors.append(f"goldbox: rCode={goldbox_res.get('rCode')} {goldbox_res.get('rMessage', '')}"[:200])
    if not args.no_goldbox:
        for idx, raw in enumerate(goldbox_items, start=1):
            pid = str(raw.get("productId") or "")
            if not pid or pid in seen:
                continue
            category = str(raw.get("categoryName") or "").strip()
            group = GROUP_MAP.get(category, "life-hobby")
            seen.add(pid)
            items.append(normalize(raw, is_goldbox=True, group=group, rank=idx, source="goldbox"))
    time.sleep(0.3)

    # 2) 카테고리별 베스트
    for cat in BEST_CATEGORIES:
        cid, limit = cat["id"], cat["limit"]
        query = urllib.parse.urlencode({"limit": str(limit), **({"subId": SUB_ID} if SUB_ID else {})})
        path = f"{BEST_CATEGORY_PATH}/{cid}"
        res = call_with_retry("GET", path, query, access, secret)
        if str(res.get("rCode")) != "0":
            errors.append(f"best/{cid}: rCode={res.get('rCode')} {str(res.get('rMessage', ''))[:120]}")
            time.sleep(0.3)
            continue
        rows = res.get("data") if isinstance(res.get("data"), list) else []
        for idx, raw in enumerate(rows, start=1):
            pid = str(raw.get("productId") or "")
            if not pid or pid in seen:
                continue
            category = str(raw.get("categoryName") or "").strip()
            group = GROUP_MAP.get(category, "life-hobby")
            seen.add(pid)
            items.append(normalize(raw, is_goldbox=False, group=group, rank=idx, source=f"best:{cid}"))
        time.sleep(0.3)

    # 데이터 최소 조건 필터
    items = [it for it in items if it["id"] and it["name"] and it["price"] > 0 and it["url"]]

    now_kst = datetime.datetime.now(KST)
    by_group: dict[str, int] = {}
    for it in items:
        by_group[it["group"]] = by_group.get(it["group"], 0) + 1

    payload = {
        "site": "ANTRICH 특가",
        "subtitle": "오늘의 쿠팡 특가·골드박스 모아보기",
        "threadsUrl": "https://www.threads.com/@antrichforyou",
        "disclaimer": DISCLAIMER,
        "updatedAt": now_kst.isoformat(timespec="seconds"),
        "updatedAtLabel": now_kst.strftime("%Y-%m-%d %H:%M (KST)"),
        "subId": SUB_ID or None,
        "groups": GROUPS,
        "counts": {
            "total": len(items),
            "goldbox": sum(1 for it in items if it["isGoldbox"]),
            "byGroup": by_group,
        },
        "errors": errors,
        "items": items,
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # sitemap.xml의 lastmod를 오늘 날짜(KST)로 갱신
    sitemap_path = out_path.parent.parent / "sitemap.xml"
    if sitemap_path.exists():
        import re
        xml = sitemap_path.read_text(encoding="utf-8")
        xml_new = re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{now_kst.strftime('%Y-%m-%d')}</lastmod>", xml)
        if xml_new != xml:
            sitemap_path.write_text(xml_new, encoding="utf-8")

    if not args.quiet:
        print(json.dumps({
            "output": str(out_path),
            "updatedAt": payload["updatedAt"],
            "total": payload["counts"]["total"],
            "goldbox": payload["counts"]["goldbox"],
            "byGroup": by_group,
            "errors": errors,
        }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
