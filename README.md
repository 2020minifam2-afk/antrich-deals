# ANTRICH 특가

> 오늘의 쿠팡 특가·골드박스 모아보기 — Threads [@antrichforyou](https://www.threads.com/@antrichforyou) 에서 운영하는 무료 쿠팡 특가 큐레이션 페이지(GitHub Pages).

매일 아침·점심·저녁 쿠팡 파트너스 Open API로 골드박스와 카테고리별 인기 상품을 수집해
`data/deals.json`을 갱신하고, 정적 페이지가 이를 카드형 레이아웃으로 보여 줍니다.

## 주요 기능

- **쇼츠 추천 템** 섹션(히어로 바로 아래): 유튜브 쇼츠 「오늘의 해결템」(`@haegyeoltem365`)에서 소개한 제품을 `쇼츠 #1` 번호 배지와 함께 표시
- **오늘 진짜 싼 TOP 5** 섹션(히어로 아래): 오늘 골드박스에서 이전 특가·오픈마켓 최저가와 교차 검증한 5개 상품을 순위 배지, 와우/일반 가격, 단위당 가격, 비교 근거, 출처 라벨과 함께 표시
- 모바일 우선 반응형 카드 그리드 (2열 → 3열 → 4열 → 5열)
- 카테고리 필터 탭: 전체 / 골드박스 / 식품·생필품 / 가전·디지털 / 뷰티·패션 / 생활·취미
- 상품명 검색(공백으로 여러 단어 검색 가능), 정렬(추천순 · 가격 낮은순 · 가격 높은순)
- 상품 카드: 이미지, 카테고리, 상품명, 가격(원), 골드박스·로켓배송·무료배송 배지(API가 확인해 준 값만), `쿠팡에서 보기` 링크
- 상단 헤더: 브랜드명, 최종 업데이트 시각(KST), Threads 바로가기
- 하단 필수 대가성 문구:
  `이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.`
- SEO: `<title>`, `<meta name="description">`, Open Graph / Twitter 카드, JSON-LD, `robots.txt`, `sitemap.xml`

> 참고: 쿠팡 파트너스 API는 정가·할인율을 제공하지 않습니다. 추측·허위 할인율을 표시하지 않기 위해
> 할인율 배지와 할인율 정렬은 넣지 않았고, 대신 가격순 정렬과 수집 순위(추천순)를 제공합니다.

## 파일 구조

```
.
├── index.html                  # 페이지 본문 (SEO 메타 태그 포함)
├── styles.css                  # 모바일 우선 스타일
├── app.js                      # deals.json 로드·필터·검색·정렬·렌더링
├── data/deals.json             # 수집된 상품 데이터 (자동 생성)
├── data/top5.json              # 오늘 진짜 싼 TOP 5 (수동 교차 검증, 자동 갱신에서 보존)
├── data/shorts.json            # 쇼츠 추천 템 (유튜브 「오늘의 해결템」 소개 제품)
├── assets/                     # OG 이미지, 파비콘
├── scripts/fetch_deals.py      # 쿠팡 파트너스 Open API 수집 스크립트
├── .github/workflows/update-deals.yml  # 하루 3회 자동 갱신 워크플로
├── robots.txt
├── sitemap.xml
└── .nojekyll                   # GitHub Pages에서 Jekyll 처리 비활성화
```

## 쇼츠 추천 템 (`data/shorts.json`)

- 유튜브 쇼츠 채널 「오늘의 해결템」(`@haegyeoltem365`)에서 소개한 제품을 쇼츠 번호(`쇼츠 #1`, `쇼츠 #2` …) 그대로 보여 주는 섹션입니다. `app.js`는 `data/shorts.json`을 불러와 히어로 바로 아래에 그리고, 파일이 없거나 비어 있으면 섹션을 숨깁니다.
- `items`는 배열 순서가 곧 노출 순서입니다(최신·추천 먼저).
- 각 항목 구성: `number`(쇼츠 번호), `badge`, `name`, `option`, `category`, `image`, `url`(공식 파트너스 링크, `subid=haegyeoltem`), `price`, `rating`, `reviews`, `reviewsCheckedLabel`, `highlights`, `verifiedAtLabel`, (선택) `shortsUrl`(유튜브 쇼츠 영상 URL — 있으면 「쇼츠 영상 보기」 버튼 표시)
- 가격은 쿠팡 파트너스 API로 확인한 값만, 리뷰 수·평점은 확인 시점을 함께 표기합니다. `data/top5.json`·`data/deals.json`과 별도 파일이라 자동 갱신과 서로 덮어쓰지 않습니다.

## 오늘 진짜 싼 TOP 5 (`data/top5.json`)

- `data/top5.json`은 `deals.json`과 별도 파일로 두어, 하루 3회 `deals.json`이 자동 갱신되어도 검증된 TOP 5 근거가 덮어쓰이지 않습니다.
- 각 항목 구성: `rank`, `productId`, `name`, `option`, `category`, `image`, `url`(공식 파트너스 링크), `price`(와우회원가), `regularPrice`(일반회원가), `unitPrice`, `compare`/`compareSub`(교차 검증 비교 문구), `evidence`(출처 라벨·URL), `verifiedAtLabel`
- 원칙: 쿠팡 API에 없는 정가·할인율을 지어내지 않고, 당일 실제로 확인된 가격·비교 근거만 적습니다. `deals.json`이 갱신되면 TOP 5의 가격·품절 여부는 쿠팡에서 다시 확인해 `top5.json`을 수동으로 갱신합니다.
- `app.js`는 `data/top5.json`을 별도로 불러와 섹션을 그리고, 파일이 없거나 비어 있으면 섹션을 숨깁니다.

## 로컬 미리보기

```bash
cd antrich-deals
python3 -m http.server 8000
# 브라우저에서 http://localhost:8000 열기
```

`data/deals.json`은 정적 파일이라 `file://`로 열면 브라우저 보안 정책 때문에 불러오지 못합니다.
반드시 로컬 HTTP 서버로 열어 주세요.

## 데이터 수집

```bash
# GitHub Actions / 일반 환경
COUPANG_ACCESS_KEY=... COUPANG_SECRET_KEY=... python3 scripts/fetch_deals.py

# Pickle 워크스페이스(로컬): Access Key는 vault 로그인(api-gateway.coupang.com),
# Secret Key는 vault 명명 비밀값 COUPANG_PARTNERS_SECRET_KEY 환경변수에서 읽습니다.
python3 scripts/fetch_deals.py
```

- 수집 대상: 골드박스 전체 + 베스트 카테고리 13개(가전디지털·식품·로켓프레시·생활용품·주방용품·뷰티·패션잡화·패션의류·출산/유아·문구/사무용품·자동차용품·반려/애완용품·도서/음반)
- 링크: API가 반환한 공식 파트너스 딥링크(`https://link.coupang.com/re/AFFSDP?...&lptag=AF0836049...`)를 그대로 저장합니다. `COUPANG_SUB_ID`(기본값 `antrichweb`)가 붙어 사이트 유입을 실적 리포트에서 구분할 수 있습니다.
- 저장 항목: 상품 ID·이름·가격·이미지 URL·파트너스 링크·카테고리·그룹·골드박스/로켓배송/무료배송 여부·순위·출처·업데이트 시각. **자격증명은 저장하지 않습니다.**

## GitHub Pages 배포

1. 공개(public) 저장소를 만듭니다 (이름 예: `antrich-deals`). GitHub Pages 무료 플랜은 공개 저장소에서만 동작합니다.
2. 저장소 **Settings → Pages → Build and deployment**에서 Source를 **Deploy from a branch**, Branch를 **main / (root)** 로 설정하고 Save.
3. 잠시 후 `https://<사용자명>.github.io/antrich-deals/` 에서 열립니다. (`.nojekyll` 파일이 있어 정적 파일이 그대로 배포됩니다.)

## 자동 업데이트 (GitHub Actions)

`.github/workflows/update-deals.yml`이 아래 스케줄에 자동 실행되어 `data/deals.json`을 갱신·커밋합니다.

- 매일 **KST 07:30 / 12:30 / 18:30** (UTC cron `30 22 * * *`, `30 3 * * *`, `30 9 * * *`)
- 저장소 **Actions** 탭에서 **Update deals → Run workflow** 로 수동 실행도 가능합니다.
- GitHub Actions의 cron은 UTC 기준이며 부하에 따라 수십 분 지연될 수 있습니다.

### 필요한 저장소 Secrets

저장소 **Settings → Secrets and variables → Actions → New repository secret** 에 아래 두 값을 등록하세요.
값은 저장소 파일·커밋·워크플로 내용에 절대 적지 않습니다.

| Secret 이름 | 값 |
|---|---|
| `COUPANG_ACCESS_KEY` | 쿠팡 파트너스 Open API **Access Key** |
| `COUPANG_SECRET_KEY` | 쿠팡 파트너스 Open API **Secret Key** |

`COUPANG_SUB_ID`는 워크플로 안에 `antrichweb`으로 지정되어 있습니다(바꾸려면 Secrets 대신 `workflow`의 env 값 수정 또는 Repository variable 추가).

## 보안 수칙

- Access Key / Secret Key 등 어떤 자격증명도 코드, 커밋, Actions 파일, 로그, `data/deals.json`에 남기지 않습니다.
- 키가 유출 의심되면 쿠팡 파트너스 콘솔에서 즉시 재발급하고 저장소 Secrets를 갱신하세요.

---

이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.
