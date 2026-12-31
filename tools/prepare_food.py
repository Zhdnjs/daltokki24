"""렌더한 음식 PNG의 여백을 잘라 WebP로 줄인다.  python tools/prepare_food.py <렌더 폴더> assets/food"""
import sys, glob, os
from PIL import Image
src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
for p in sorted(glob.glob(src + '/*.png')):
    im = Image.open(p).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda a: 255 * (a > 8)).getbbox()); im.thumbnail((400, 400))
    im.save(f'{dst}/{os.path.basename(p)[:-4]}.webp', quality=84, method=6)
