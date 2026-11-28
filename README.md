# 교육채널 오름 소개 사이트 (테스트)

테스트 배포 주소: https://orumedu.github.io/brain-learning-consulting/ (공식 사이트 아님)

백주경 교육학 박사가 운영하는 교육채널 오름의 소개(랜딩) 페이지입니다. GitHub Pages로 배포합니다.

## 구조
- `content/content.json`: 문구, 메뉴, FAQ, 구조화 데이터 원본. 내용 수정은 이 파일만 고치면 됩니다.
- `scripts/build_site.py`: content.json으로 `index.html`, JSON-LD, `robots.txt`, `sitemap.xml`, `llms.txt`를 생성합니다.
- `templates/`: 스타일(style.css)과 메뉴·등장 모션(motion.js). 레이아웃은 벤치마킹 사이트(성수공방.com 편집형 그리드, 건대술집.com 숫자 타일·키워드 칩)의 구조만 참고했고 문구·사진·로고·색은 오름 자체입니다.
- `static/`: 파비콘, 공유 이미지(og.png), 자체 호스팅 폰트(Pretendard, SIL OFL 1.1) 등 그대로 복사하는 파일.
- `.github/workflows/pages.yml`: main 브랜치에 push하면 자동으로 빌드·배포합니다. 배포 주소는 Pages 설정에서 자동으로 받아와 canonical·sitemap 등에 넣습니다.

## 로컬 빌드
```bash
python3 scripts/build_site.py content/content.json --out dist --static static
python3 scripts/qa.py dist   # playwright 필요
```

## 최적화 요약
- SEO: title·description·canonical·OG/Twitter 카드, sitemap.xml, robots.txt, 파비콘, 404
- AEO: 상단 세 줄 요약, FAQ 8개와 FAQPage 스키마(같은 데이터에서 생성), speakable
- GEO/AIO: WebSite·EducationalOrganization·Person·WebPage·ItemList를 하나의 @graph로 연결하고 블로그(orumedu.com)와 같은 @id·sameAs 사용, llms.txt, AI 검색 크롤러 명시 허용

## 공개 전 확인 사항
- 문구는 백주경 박사님 검수 전 초안입니다.
- 프로필 사진은 사용 동의 확인 후 추가합니다(`content/img/`에 넣고 content.json의 person.image 지정).
- 자체 도메인을 연결하면 `static/CNAME` 파일을 추가하고 content.json의 site.url을 바꿉니다.
