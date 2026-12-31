// data.js의 상품 치수를 Blender 스크립트가 읽을 JSON으로 내보낸다.  node tools/export_items.mjs items.json
import fs from 'node:fs';import vm from 'node:vm';
const src=fs.readFileSync(new URL('../data.js',import.meta.url),'utf8');
const out=vm.runInNewContext(src+`;Object.values(RAW).flat().map(([id,name,shape,w,h,d])=>({id,name,shape,w,h,d}))`,{});
fs.writeFileSync(process.argv[2],JSON.stringify(out));
