# 달토끼24 편의점 시뮬레이션

Three.js로 만든 1인칭 한국 편의점 게임입니다. 동네 편의점 점주가 되어 손님을 계산하고, 상품을 채우고, 자리를 치우고, 밤 12시에 하루를 정산합니다.

A first-person Korean convenience store simulator built with Three.js. No build step.

**[브라우저에서 바로 플레이하기](https://zhdnjs.github.io/daltokki24/)**

![저녁 무렵의 매장](docs/title.jpg)

| 계산대 | 매장 통로 |
| --- | --- |
| ![계산 화면](docs/checkout.jpg) | ![과자와 간식 진열대](docs/aisle.jpg) |

## 할 수 있는 일

- **계산**: 상품을 스캔하고 카드나 현금으로 결제합니다. 현금이면 거스름돈을 직접 셉니다.
- **신분증 확인**: 술과 담배는 출생 연도를 보고 팔지 거절할지 정합니다. 미성년자에게 팔면 과태료를 냅니다.
- **발주와 진열**: 태블릿으로 주문하면 트럭이 박스를 내려놓고, 박스를 들어 진열대에 채웁니다.
- **유통기한**: 삼각김밥과 도시락은 시간이 지나면 폐기해야 합니다.
- **가격과 행사**: 상품마다 판매가와 1+1, 2+1 행사를 정하면 수요가 달라집니다.
- **날씨**: 비가 오면 우산이, 추우면 손난로와 컵라면이, 더우면 아이스크림이 잘 팔립니다.
- **매장 투자**: 계산·진열 알바생을 채용하고 군고구마 기계와 야외 파라솔을 놓습니다.

진행 상황은 브라우저의 localStorage에 저장됩니다.

## 조작

| 키 | 동작 |
| --- | --- |
| W A S D / 방향키 | 이동 (Shift로 빠르게) |
| 마우스 | 둘러보기 (화면을 한 번 클릭) |
| E 또는 클릭 | 들기, 채우기, 계산, 청소 |
| Q | 박스 내려놓기 |
| Space | 계산대에서 스캔·결제 |
| Tab | 점주 태블릿 (게임 일시정지). 메뉴가 열리면 커서가 화면 중앙에서 시작합니다 |
| C / F / M | CCTV / 배속 / 소리 |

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
| `data.js` | 밸런스(`CFG`), 상품 목록(`RAW`), 날씨, 시설. 난이도나 상품은 여기만 고치면 됩니다. |
| `index.html` | 화면 구조와 게임 모듈. 매장, 거리, 상품 모양, 길찾기, 손님, 계산, 직원, 메인 루프가 번호 붙은 구역으로 나뉩니다. |
| `style.css` | HUD, 계산대, 태블릿, 정산표 스타일 |
| `assets/` | 실사 재질, Blender 상품 모델(`products.glb`), 봉지 구김 맵, 포장용 음식 렌더, 손님·직원 인물(`people/`) |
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

# 손님과 직원. rocketbox/에는 Microsoft Rocketbox의 인물 FBX, 텍스처 TGA, 동작 FBX를 한데 모아 둡니다
blender -b --factory-startup -P tools/blender/build_people.py -- rocketbox/ assets/people
python tools/prepare_people.py rocketbox/ assets/people
```

## 기여

버그 제보와 풀 리퀘스트를 환영합니다. 새 상품은 실제 상표 대신 일반 명칭이나 지어낸 이름을 써 주세요. 달토끼24와 등장하는 가게, 인물, 신분증은 모두 가상입니다.

## 라이선스

코드와 직접 만든 모델·음식 렌더는 [MIT](LICENSE)입니다. 인물은 [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)를 줄이고 색을 바꾼 것으로, [Microsoft의 MIT 라이선스](assets/people/LICENSE.md)를 따릅니다. 매장·거리 재질과 HDRI는 [Poly Haven](https://polyhaven.com)의 CC0 에셋이며 목록은 [assets/CREDITS.md](assets/CREDITS.md)에 있습니다. [Three.js](https://github.com/mrdoob/three.js)는 MIT, Do Hyeon과 IBM Plex Sans KR 글꼴은 SIL OFL 1.1이며 저장소에 포함하지 않고 CDN에서 불러옵니다.
