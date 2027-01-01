# 달토끼24 야간 알바

Three.js로 만든 1인칭 한국 편의점 호러 게임입니다. 밤 10시부터 아침 6시까지 혼자 가게를 지킵니다. 계산하고 진열하다가, 손님이 괴물로 변하면 계산대 뒤 샷건으로 막습니다.

A first-person Korean convenience store night shift horror game built with Three.js. No build step.

**[브라우저에서 바로 플레이하기](https://zhdnjs.github.io/daltokki24/)**

> 괴물과 총기 표현, 어두워지는 조명이 나옵니다. 피는 나오지 않고 검은 점액으로 표현합니다.

![밤의 매장](docs/title.jpg)

| 변신한 손님 | 계산대 |
| --- | --- |
| ![샷건으로 괴물을 겨눈 화면](docs/monster.jpg) | ![계산 화면](docs/checkout.jpg) |

## 하룻밤

- **근무**: 상품을 스캔하고 카드나 현금을 받습니다. 술과 담배는 신분증을 확인합니다.
- **발주와 진열**: 태블릿에서 "추천대로 발주"를 누르면 부족한 상품이 1시간 뒤 도착합니다. 박스를 들어 진열대에 채웁니다.
- **변신**: 뼈 꺾이는 소리가 나면 2.4초 뒤 괴물이 됩니다. 몸짓만 수상하고 소리가 없는 손님은 평범한 사람입니다.
- **괴물**: 가까운 손님부터 쫓아가 먹고, 먹을수록 커지고 빨라집니다. 손님이 없으면 플레이어를 쫓습니다.
- **샷건**: 2발을 쏘면 2.5초 동안 재장전합니다. 들고 있으면 계산, 진열, 청소를 할 수 없고, 조준점이 가리키는 사람만 맞습니다. 평범한 손님을 쏘면 벌금을 냅니다.
- **패배**: 손님 3명이 먹히거나, 붙잡히거나, 괴물을 두고 30초 넘게 나가 있으면 오늘 매출의 30%를 잃고 20초 동안 문을 닫습니다.
- **퇴근**: 아침 6시에 일당을 받습니다. 무사히 버틴 밤이 이어지면 일당이 늘어납니다.

진행 상황은 각자 브라우저의 localStorage에만 저장됩니다.

## 조작

| 키 | 동작 |
| --- | --- |
| W A S D / 방향키 | 이동 (Shift로 빠르게) |
| 마우스 | 둘러보기 (화면을 한 번 클릭) |
| E 또는 클릭 | 들기, 채우기, 계산. 시체와 점액은 길게 눌러 치우기 |
| 클릭 또는 Space | 샷건 발사 (들고 있을 때) |
| R | 재장전 |
| Q | 박스 내려놓기 |
| Space | 계산대에서 스캔·결제 |
| Tab | 발주 (게임 일시정지). 메뉴가 열리면 커서가 화면 중앙에서 시작합니다 |
| C / M | CCTV / 소리 |

휴대폰에서는 화면 왼쪽 아래 조이스틱으로 움직이고, 화면을 끌어 둘러봅니다.

## 실행

빌드나 설치가 필요 없습니다. 저장소를 받은 뒤 정적 서버로 엽니다. Three.js와 글꼴을 CDN에서 받으므로 인터넷 연결이 필요합니다.

```sh
git clone https://github.com/Zhdnjs/daltokki24.git
cd daltokki24
python -m http.server 8000
```

그다음 http://localhost:8000 을 엽니다.

## 코드 구조

| 파일 | 내용 |
| --- | --- |
| `data.js` | 가게 밸런스(`CFG`), 괴물과 샷건(`HORROR`), 상품 목록(`RAW`), 날씨. 난이도나 상품은 여기만 고치면 됩니다. |
| `index.html` | 화면 구조와 게임 모듈. 매장, 거리, 상품 모양, 길찾기, 손님, 계산, 괴물과 샷건, 메인 루프가 번호 붙은 구역으로 나뉩니다. |
| `style.css` | HUD, 계산대, 발주, 정산표 스타일 |
| `assets/` | 실사 재질, Blender 상품 모델(`products.glb`), 봉지 구김 맵, 포장용 음식 렌더, 손님 인물(`people/`), 괴물과 샷건(`night/`) |
| `tools/` | 위 에셋을 다시 만드는 스크립트 |

상품을 바꾸려면 `RAW`의 해당 줄을 고칩니다. 가격표와 발주 목록은 그 값으로 자동 생성됩니다. 포장의 문구와 음식 사진은 `ART`에서 고르고, 새 상품을 넣거나 치수를 바꿨다면 아래처럼 모델을 다시 만듭니다. 진열 칸 수가 정해져 있어 `A1`~`B2`는 8개, `C`는 16개, `F`는 10개, `I`는 3개까지 들어갑니다.

브라우저 콘솔의 `store`로 게임 상태를 볼 수 있습니다. 예: `store.sim(1)`, `store.G`.

## 에셋 다시 만들기

Blender 5.3과 Python(`pip install pillow numpy`)이 필요합니다. 게임만 할 때는 필요 없습니다.

```sh
# 상품 모델 65종과 봉지 구김 맵 (과자봉지는 천 시뮬레이션으로 부풀립니다)
node tools/export_items.mjs items.json
blender -b --factory-startup -P tools/blender/build_products.py -- items.json assets/products

# 포장용 음식 사진. 이름을 붙이면 그것만 렌더링합니다 (예: ramen chips)
blender -b --factory-startup -P tools/blender/render_food.py -- render/
python tools/prepare_food.py render/ assets/food

# 괴물 머리·가시·발톱과 샷건
blender -b --factory-startup -P tools/blender/build_night.py -- assets/night

# 손님. rocketbox/에는 Microsoft Rocketbox의 인물 FBX, 텍스처 TGA, 동작 FBX를 한데 모아 둡니다
blender -b --factory-startup -P tools/blender/build_people.py -- rocketbox/ assets/people
python tools/prepare_people.py rocketbox/ assets/people
```

## 기여

버그 제보와 풀 리퀘스트를 환영합니다. 새 상품은 실제 상표 대신 일반 명칭이나 지어낸 이름을 써 주세요. 달토끼24와 등장하는 가게, 인물, 신분증은 모두 가상입니다.

## 라이선스

코드와 직접 만든 모델·음식 렌더는 [MIT](LICENSE)입니다. 인물은 [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)를 줄이고 색을 바꾼 것으로, [Microsoft의 MIT 라이선스](assets/people/LICENSE.md)를 따릅니다. 매장·거리 재질과 HDRI는 [Poly Haven](https://polyhaven.com)의 CC0 에셋이며 목록은 [assets/CREDITS.md](assets/CREDITS.md)에 있습니다. [Three.js](https://github.com/mrdoob/three.js)는 MIT, Do Hyeon과 IBM Plex Sans KR 글꼴은 SIL OFL 1.1이며 저장소에 포함하지 않고 CDN에서 불러옵니다.
