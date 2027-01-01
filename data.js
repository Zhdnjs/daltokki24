/* 밸런스, 상품, 날씨, 시설 데이터.
   index.html보다 먼저 일반 스크립트로 읽히며, 여기의 const는 게임 모듈에서 그대로 쓸 수 있다. */
/* ───────── 1. 밸런스 설정: 게임 난이도는 여기서 조절 ───────── */
const CFG = {
  startCash: 500000, openHour: 22, lastEntryHour: 29.4, closeHour: 30, // 24를 넘으면 다음 날 새벽 (30 = 오전 6시)
  minutesPerSecond: 1.34,       // 현실 1초 = 게임 1.34분 (하룻밤 약 6분)
  customerEvery: 9,             // 평점 3점 기준 손님 간격(초)
  maxCustomers: 7, patience: 60, boxUnits: 6, maxBoxes: 24, deliveryMinutes: 60,
  messPatience: 6, minPatience: 20, // 치우지 않은 오염 하나마다 줄어드는 대기 시간(초)과 그 하한
  upkeepPerNight: 10000, hourlyWage: 10320, nightRate: 1.5, shiftHours: 8, // 2026년 최저시급, 야간 할증
  aidBelow: 80000, aidTo: 150000, // 발주 예산이 바닥나면 본사가 채워 주는 금액
  priceUnit: 100,               // 게임에 나오는 금액의 최소 단위(원)
  noIdFine: 100000, noIdChance: .25, bagPrice: 100, walkSpeed: 3.3,
  repSale: .05, repKill: .12, repMiss: .015, // 계산 한 번, 괴물 처치로 오르고 품절로 내리는 평점
  slowFrameMs: 30, minPixelRatio: .75,  // 한 프레임이 이보다 오래 걸리면 해상도를 여기까지 낮춘다
  fryBatch: 8, hotCapacity: 16, frySeconds: 12, fryCost: {chicken: 1100, sausage: 700, potato: 900},
};
/* 괴물로 변하는 손님과 샷건. 거리는 m, 시간은 현실 초 */
const HORROR = {
  turn: {
    safe: 3, base: .1, step: .035, max: .35,   // 처음 몇 명은 안전하고, 안 변한 손님마다 확률이 오른다
    byHour: [[22, .7], [24, 1], [27, 1.35], [30, 1.6]], // 시각별 배율
    stage: {enter: 25, browse: 45, pay: 30},  // 변하는 시점의 비중
    tell: 2.4, grow: 1.3, climb: 1.5, fakeTell: .18, // 전조, 몸이 커지는 시간, 계산대를 넘는 시간, 가짜 몸짓 확률
  },
  monster: {hp: 100, speed: 2.6, reach: .85, eatTime: 2, hpPerEat: 50, speedPerEat: .2, sizePerEat: .2, eatLimit: 3, awayLimit: 30},
  gun: {shells: 2, reload: 2.5, interval: .6, pellets: 8, aimed: 4, damage: 15, range: 12, spread: .06},
  fleeSpeed: 2.4, wrongFine: 30000, defeatLoss: .3, closedSeconds: 20, bodyTime: 3, slimeTime: 2,
  streak: {served: 5, bonus: .05, max: .5},   // 하룻밤 계산 인원 조건, 하루마다 오르는 일당 비율과 상한
};
/* 상품: id, 이름, 모양, 폭, 높이, 깊이, 정가, 원가, 색1, 색2, 인기, 태그, 유통시간(h) */
const RAW = {
  A1: [
    ['cup1','소고기 컵면','cup',.15,.09,.15,1200,700,'#d8341f','#ffd25a',9,'ramen hotfood'],
    ['cup2','불맛 볶음면','cup',.13,.12,.13,1500,900,'#1f1a1a','#ff4a26',9,'ramen hotfood young'],
    ['cup3','김치 컵면','cup',.16,.1,.16,1400,800,'#c2201c','#f5f0e0',7,'ramen hotfood'],
    ['cup4','짜장 컵면','cup',.13,.12,.13,1500,900,'#4b2b17','#f0b63c',5,'ramen hotfood'],
    ['rm1','얼큰 라면','bag',.15,.19,.05,1000,600,'#e03a22','#fff3d2',5,'home'],
    ['rm2','순한 라면','bag',.15,.19,.05,1000,600,'#f0a02c','#fff3d2',3,'home'],
    ['rice','즉석밥','cup',.14,.06,.14,2100,1400,'#ffffff','#2d7a3a',5,'home old'],
    ['soup','미역국밥','cup',.14,.13,.14,4200,2800,'#f3ead8','#256b57',3,'home old hotfood']],
  A2: [
    ['sn1','새우칩','bag',.18,.25,.08,1700,1100,'#f2572e','#ffe9b8',8,'snack'],
    ['sn2','감자칩','bag',.18,.25,.08,1900,1200,'#f4c321','#c2281c',8,'snack'],
    ['sn3','꿀버터 감자','bag',.18,.25,.08,2000,1300,'#ffe58a','#d98814',8,'snack young'],
    ['sn4','양파고리','bag',.18,.25,.08,1700,1100,'#8fb63a','#fff6d6',6,'snack'],
    ['sn5','옥수수콘','bag',.18,.25,.08,1700,1100,'#e9902a','#fff0c0',5,'snack'],
    ['sn6','카라멜 팝콘','bag',.18,.25,.08,2200,1400,'#a44a1c','#ffe1a0',4,'snack young'],
    ['pie','초코파이','box',.2,.13,.09,4800,3300,'#b3221d','#ffe9c2',4,'snack old'],
    ['stick','초코막대','box',.1,.17,.03,1800,1100,'#d5232c','#ffffff',6,'snack young']],
  B1: [
    ['jel1','포도젤리','bag',.13,.17,.04,1500,900,'#7a3a9a','#e5f0a0',7,'snack young'],
    ['jel2','곰젤리','bag',.13,.17,.04,1800,1100,'#35a04a','#ffe04a',5,'snack young'],
    ['gum','자일 껌','box',.07,.1,.07,1200,700,'#2fa7a0','#ffffff',5,'snack'],
    ['choco','밀크초콜릿','box',.16,.1,.02,1700,1000,'#5a2a18','#f4c66c',6,'snack'],
    ['br1','크림빵','bag',.16,.14,.07,1600,1000,'#ffe9c4','#e88aa0',7,'bread young'],
    ['br2','단팥빵','bag',.16,.14,.07,1500,900,'#c87b3a','#fff2d6',6,'bread old'],
    ['br3','소보로빵','bag',.16,.14,.07,1500,900,'#e0a14e','#7a3f16',5,'bread old'],
    ['nut','견과믹스','bag',.12,.16,.04,2200,1400,'#5d7a35','#f4e3b2',3,'snack old']],
  B2: [
    ['wet','물티슈','box',.2,.08,.11,1500,800,'#ffffff','#3f9fd6',4,'goods'],
    ['tooth','칫솔세트','box',.08,.21,.03,3500,1900,'#2f86c9','#ffffff',2,'goods'],
    ['tissue','여행휴지','box',.13,.1,.09,1200,600,'#f7c8d2','#ffffff',3,'goods'],
    ['umb','비닐우산','box',.07,.28,.07,6000,3400,'#dfe9ee','#2a2f3a',1,'goods umbrella'],
    ['batt','건전지','box',.09,.13,.02,3900,2300,'#1f1f24','#e8a52a',2,'goods'],
    ['mask','마스크','box',.12,.17,.02,1500,700,'#f5f7f8','#6a8fa8',3,'goods'],
    ['pack','손난로','bag',.11,.15,.03,1000,500,'#f05a28','#ffffff',2,'goods warm'],
    ['trash','종량제봉투 20L','box',.18,.05,.14,500,400,'#f2f3ee','#38945a',3,'goods old']],
  C: [
    ['water','생수','bottle',.07,.24,.07,1100,400,'#bfe3f2','#2a7fc9',10,'drink cool'],
    ['barley','보리차','bottle',.07,.24,.07,1700,900,'#a86a28','#f6e7b8',5,'drink cool old'],
    ['cola','콜라','bottle',.07,.24,.07,2300,1400,'#2c120d','#d6202a',9,'drink cool'],
    ['cider','사이다','bottle',.07,.24,.07,2200,1300,'#d9f0dc','#1f9a4d',7,'drink cool'],
    ['ion','이온음료','bottle',.07,.24,.07,2000,1200,'#dcefff','#2458b8',6,'drink cool'],
    ['energy','에너지드링크','can',.06,.15,.06,1700,1000,'#17203a','#b6f02c',6,'drink young'],
    ['cofcan','캔커피','can',.06,.13,.06,1400,800,'#6a4326','#f0dcb0',7,'drink morning'],
    ['ameri','아메리카노','pouch',.11,.17,.06,1300,600,'#231a16','#c79a5b',9,'drink morning cool'],
    ['banana','바나나우유','bottle',.08,.13,.08,1800,1100,'#fbe27a','#2f8f4a',9,'drink milk'],
    ['straw','딸기우유','carton',.07,.14,.07,1700,1000,'#f6a3b4','#c32748',5,'drink milk young'],
    ['milk','흰우유','carton',.07,.14,.07,1200,800,'#ffffff','#2b62b5',5,'drink milk'],
    ['yog','요구르트','bottle',.06,.11,.06,1300,800,'#f1c79a','#d8432c',4,'drink old'],
    ['beer1','캔맥주','can',.066,.17,.066,2800,1800,'#e9b62c','#ffffff',8,'alcohol night'],
    ['beer2','흑맥주','can',.066,.17,.066,3200,2000,'#241c18','#d9a441',4,'alcohol night'],
    ['soju','소주','bottle',.065,.22,.065,1900,1200,'#4fa86a','#e9f7ea',8,'alcohol night'],
    ['mak','막걸리','bottle',.08,.25,.08,1800,1100,'#f2ede0','#4b8a5a',3,'alcohol night old']],
  F: [
    ['tri1','참치마요','tri',.12,.11,.06,1300,800,'#f3c93a','#23456b',11,'meal fresh morning young',68],
    ['tri2','전주비빔','tri',.12,.11,.06,1300,800,'#e0452b','#fff0d0',9,'meal fresh morning',68],
    ['roll','원조김밥','box',.2,.06,.07,2900,1900,'#26332a','#f4d35a',6,'meal fresh morning old',68],
    ['sand','햄에그샌드','tri',.14,.13,.07,2900,1900,'#fff0cf','#e58a96',7,'meal fresh morning',78],
    ['burg','불고기버거','box',.12,.08,.12,3200,2100,'#e6a552','#a02c1c',6,'meal fresh young',78],
    ['do1','제육도시락','tray',.22,.05,.17,4900,3300,'#d6472a','#ffffff',9,'meal fresh lunch',68],
    ['do2','불고기도시락','tray',.22,.05,.17,5200,3500,'#7a4a2a','#ffffff',7,'meal fresh lunch',68],
    ['salad','닭가슴살 샐러드','tray',.18,.06,.15,4300,2900,'#7fb84a','#f6efe0',4,'meal fresh lunch',78],
    ['egg','구운계란','box',.13,.07,.06,2200,1400,'#c98f5c','#ffffff',5,'meal fresh',96],
    ['pud','우유푸딩','cup',.09,.08,.09,2600,1700,'#fff6dc','#b3661f',4,'meal fresh young',72]],
  I: [
    ['ice1','멜론바','flat',.1,.03,.2,1200,600,'#8fd07a','#ffffff',6,'ice'],
    ['ice2','초코콘','flat',.1,.03,.2,2200,1400,'#6a3520','#ffd98a',6,'ice young'],
    ['ice3','쭈쭈바','flat',.1,.03,.2,1500,800,'#5fb4e6','#e8463a',4,'ice young']],
  T: [['tobacco','담배','box',.055,.088,.022,4500,4000,'#e9e6df','#7b7f88',7,'tobacco']],
  H: [
    ['chicken','닭다리 튀김','stick',.08,.17,.06,2900,1100,'#d08a35','#fff',6,'hot'],
    ['sausage','소시지바','stick',.05,.18,.05,2300,700,'#b5442c','#fff',5,'hot young'],
    ['potato','군고구마','stick',.08,.13,.07,2000,900,'#8a3d55','#fff',4,'hot warm']],
};
/* 포장 디자인: [음식 렌더(assets/food), 문구, 용량] */
const ART = {
  cup1:['ramen','얼큰하고 깊은 국물','86 g'],cup2:['noodle_fire','화끈하게 비벼 먹는','105 g'],cup3:['ramen','잘 익은 김치 듬뿍','112 g'],cup4:['noodle_black','춘장으로 볶은 진한 맛','108 g'],
  rm1:['ramen','매운맛','120 g'],rm2:['ramen_mild','순한맛','118 g'],rice:['rice','갓 지은 밥맛','210 g'],soup:['soup','소고기 미역국','166 g'],
  sn1:['shrimp','바삭한 새우 풍미','90 g'],sn2:['chips','얇게 썬 생감자','66 g'],sn3:['honey','달콤 고소한 꿀버터','60 g'],sn4:['rings','양파를 통째로','84 g'],sn5:['corn','고소한 옥수수','72 g'],sn6:['popcorn','달콤 바삭','75 g'],pie:['pie','폭신한 마시멜로','12개입'],stick:['stick','한 손에 톡','54 g'],
  jel1:['grapes','과즙 가득 쫀득','66 g'],jel2:['bears','다섯 가지 과일맛','100 g'],gum:['','상쾌한 민트','97 g'],choco:['choco','부드러운 밀크','70 g'],br1:['br1','우유 크림 가득','80 g'],br2:['br2','국산 팥앙금','85 g'],br3:['br3','바삭한 소보로','80 g'],nut:['nuts','하루 한 봉','25 g'],
  wet:['','순하고 도톰한','70매'],tooth:['','미세모 칫솔과 치약','여행용'],tissue:['','부드러운 3겹','60매'],umb:['','튼튼한 8살대','60 cm'],batt:['','오래가는 알카라인','AA 4입'],mask:['','숨쉬기 편한 4중 필터','대형'],pack:['','12시간 따뜻하게','1매'],trash:['','일반 쓰레기용','10매'],
  water:['','깊은 산 맑은 물','500 ml'],barley:['','구수하게 우린','500 ml'],cola:['','짜릿한 탄산','500 ml'],cider:['','청량한 레몬라임','500 ml'],ion:['','빠른 수분 보충','500 ml'],energy:['','타우린 1000 mg','250 ml'],cofcan:['beans','부드러운 라떼','200 ml'],ameri:['beans','진한 원두 그대로','230 ml'],
  banana:['banana','바나나 듬뿍','240 ml'],straw:['strawberry','상큼한 딸기','200 ml'],milk:['','신선한 1등급 원유','200 ml'],yog:['','살아 있는 유산균','150 ml'],beer1:['','시원한 라거','500 ml'],beer2:['','볶은 보리 스타우트','500 ml'],soju:['','깨끗한 맛','360 ml'],mak:['','우리 쌀로 빚은','750 ml'],
  tri1:['','고소한 참치','110 g'],tri2:['','매콤 비빔밥','110 g'],roll:['kimbap','일곱 가지 속재료','230 g'],sand:['sand','','165 g'],burg:['burger','','180 g'],do1:['do1','','430 g'],do2:['do2','','430 g'],salad:['salad','','210 g'],egg:['eggs','참나무로 구운','3구'],pud:['pudding','진한 우유 푸딩','100 g'],
  ice1:['melon','사르르 멜론','80 ml'],ice2:['cone','바삭 초코콘','150 ml'],ice3:['tube_ice','쭉 짜 먹는','130 ml'],
};
const GROUP = {A1:'라면·즉석식',A2:'과자',B1:'간식·빵',B2:'생활용품',C:'음료·주류',F:'신선식품',I:'아이스크림',T:'담배',H:'즉석조리'};
const ITEMS = [], BY = {};
for (const g in RAW) RAW[g].forEach(r => {
  const [id,name,shape,w,h,d,price,cost,c1,c2,pop,tags,life] = r;
  ITEMS.push(BY[id] = {id,name,shape,w,h,d,price,cost,c1,c2,pop,tags:tags.split(' '),life,g});
});
const WEATHER = {
  sun:{n:'맑음',m:{}},
  rain:{n:'비',m:{umbrella:14,ice:.3,alcohol:1.3,ramen:1.4}},
  cold:{n:'한파·눈',m:{warm:6,ramen:1.6,hot:1.8,ice:.2,cool:.6}},
  heat:{n:'폭염',m:{ice:3.2,cool:2,warm:.05,ramen:.6}},
};
/* 시각별 손님 수 배율 */
const TRAFFIC = [[22,1.2],[24,1],[27,.85],[29,1],[30,1.1]];
