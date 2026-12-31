"""Rocketbox 인물 텍스처의 머리·눈 색을 바꾸고 WebP로 줄인다.  python tools/prepare_people.py <원본 폴더> assets/people"""
import sys, os, numpy as np
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
ID = dict(male_adult_17='m022', female_adult_12='f012', business_male_01='m005', business_male_06='m025', business_female_04='f020', business_female_02='f015', male_adult_03='m004', male_adult_10='m024', male_adult_06='m011', male_adult_20='m027', female_adult_05='f005', female_adult_09='f009')
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def load(k, n): return np.asarray(Image.open(f'{SRC}/{k}_{n}.tga').convert('RGBA'), float) / 255
def save(a, name, size, q=82): im = Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')); im.resize((size, size), Image.LANCZOS).save(f'{OUT}/{name}.webp', quality=q, method=6)
def hair(rgb, grey, w):
    """w: 머리카락일 확률. 검은 머리 또는 흰머리로 바꾼다"""
    l = rgb @ [.3, .59, .11]; w = w[..., None]
    t = np.stack([l * .93 + .05, l * .92 + .05, l * .9 + .05], -1) if grey else np.stack([l * .62, l * .55, l * .51], -1)
    return rgb * (1 - w) + t * w
for name, k in ID.items():
    grey = k in ('f015', 'm004'); H = load(k, 'head_color')[..., :3]; n = H.shape[0]; y, x = np.mgrid[0:n, 0:n] / n
    l = H @ [.3, .59, .11]; mx, mn = H.max(-1), H.min(-1); hue = (H[..., 1] - H[..., 2]) / np.maximum(mx - mn, .02)  # 0=붉은 피부, 1=노란 금발
    if k == 'f015': w = np.maximum(ss(.4, .5, hue), ss(.42, .3, l)) * (1 - ss(.19, .15, np.hypot((x - .5) * .95, (y - .29) * .85))) * (1 - ss(.48, .51, y) * ss(.7, .67, y))
    elif k in ('m004', 'm022'): w = np.zeros_like(l)
    else: w = ss(.4, .24, l) * (1 - ss(.15, .11, np.hypot((x - .5), (y - .32) * .8)) * ss(.24, .27, y))
    w = w * (1 - ss(.215, .2, x) * ss(.57, .59, y))  # 입안은 그대로 둔다
    w = np.asarray(Image.fromarray((w * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(n / 400)), float) / 255
    H = hair(H, grey, w); skin = ss(.3, .5, l)[..., None] * (1 - w[..., None]); H = H * (1 - skin) + H * [1.0, 1.035, 1.01] * skin  # 붉은기를 조금 덜어 낸다
    ex, ey = (.185, .71) if k == 'm022' else (.263, .933); r = np.hypot(x - ex, y - ey); iris = ss(.034, .028, r)[..., None]; H = H * (1 - iris) + (H @ [.3, .59, .11])[..., None] * [.62, .4, .27] * iris
    save(H, f'{name}_head', 1024); save(load(k, 'body_color')[..., :3], f'{name}_body', 1024)
    for p in ('head', 'body'): save(load(k, p + '_normal')[..., :3], f'{name}_{p}_n', 512, 86)
    if os.path.exists(f'{SRC}/{k}_opacity_color.tga'):
        O = load(k, 'opacity_color'); O[..., :3] = hair(O[..., :3], grey, np.ones(O.shape[:2])); save(O, f'{name}_opacity', 512)
    if os.path.exists(f'{SRC}/{k}_glasses_opacity_color.tga'): save(load(k, 'glasses_opacity_color'), f'{name}_glasses', 256)
