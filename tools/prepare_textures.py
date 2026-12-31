"""Poly Haven 1K JPG를 게임용 WebP로 바꾼다. 사용법: python tools/prepare_textures.py <원본 폴더> assets/textures
정점 색으로 물들일 재질은 밝기와 채도를 중립에 가깝게 맞춘다. (pip install pillow numpy)"""
import sys, numpy as np
from PIL import Image
src, dst = sys.argv[1:3]
# id: (남길 채도, 목표 평균 밝기 0~1 또는 None, 거칠기 맵 사용)
SPEC = {
    'interior_tiles': (.35, .82, True), 'red_brick_03': (1, .46, True), 'pavement_03': (.7, .56, True),
    'clean_asphalt': (.6, .34, True), 'oak_veneer_01': (1, .66, True), 'painted_plaster_wall': (.2, .90, False),
    'concrete_wall_008': (.25, .74, False), 'bark_platanus': (1, .42, False)}
for name, (sat, mean, arm) in SPEC.items():
    a = np.asarray(Image.open(f'{src}/{name}_color.jpg').convert('RGB'), float) / 255
    g = a.mean(2, keepdims=True); a = g + (a - g) * sat
    a = np.clip(a * mean / a.mean(), 0, 1)
    Image.fromarray((a * 255).astype('uint8')).save(f'{dst}/{name}_color.webp', quality=82, method=6)
    Image.open(f'{src}/{name}_normal.jpg').convert('RGB').save(f'{dst}/{name}_normal.webp', quality=86, method=6)
    if arm: Image.open(f'{src}/{name}_arm.jpg').convert('RGB').save(f'{dst}/{name}_arm.webp', quality=78, method=6)
