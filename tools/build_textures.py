#!/usr/bin/env python3
"""Poly Haven(CC0) 재질 사진을 게임용으로 가공해 assets/tx 에 저장.
필요한 것: pip install pillow numpy
쓰는 법:   python3 tools/build_textures.py 내려받은폴더 assets/tx
내려받은폴더에는 <이름>_d.jpg(색) <이름>_n.jpg(요철, GL) <이름>_r.jpg(거칠기)가 있어야 함.
 *_a.webp : 사진 색 / 둘레 평균색 = 비율 f. 0.5 가 f=1 이 되도록 sqrt(f/4) 로 저장 (게임의 원래 색을 유지하고 결만 입히기 위함)
 *_n.jpg  : R,G = 요철 방향, B = 거칠기 / 평균 거칠기 * 0.5
 brick.webp : 벽돌은 그대로 붙이는 그림 (밝은 회색 바탕, 색은 건물 색을 곱함)"""
import sys, numpy as np
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
SET = {'road': ('asphalt_04', 0.25, 230), 'pave': ('rectangular_paving', 0.5, 400), 'grass': ('leafy_grass', 0.45, 200), 'deck': ('weathered_brown_planks', 0.5, 260), 'brick': ('red_brick', 0.5, 90)}
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-6, None) ** (1 / 2.4) - .055)
def load(n, s, m='RGB'): return np.asarray(Image.open(f'{SRC}/{n}_{s}.jpg').convert(m).resize((1024, 1024), Image.LANCZOS), float) / 255
def blur(a, r):  # 이어 붙여도 경계가 없게 둘러서 흐림 (r = 표준편차, 푸리에)
    k = np.fft.fftfreq(a.shape[0]); g = np.exp(-2 * (np.pi * r) ** 2 * (k[:, None] ** 2 + k[None, :] ** 2))
    return np.stack([np.fft.ifft2(np.fft.fft2(a[..., i]) * g).real for i in range(a.shape[2])], 2)
for k, (n, hue, rad) in SET.items():
    c = lin(load(n, 'd')); y = (c * [.2126, .7152, .0722]).sum(2, keepdims=True)
    fy = y / np.maximum(blur(y, rad), 1e-3); fc = c / np.maximum(blur(c, rad), 1e-3); f = fy * (1 - hue) + fc * hue
    f /= f.mean((0, 1))
    if k == 'brick': im = srgb(np.clip(f ** 1.2 * .62, 0, 1)); Image.fromarray((im * 255 + .5).astype('u1')).save(f'{OUT}/brick.webp', quality=82, method=6)
    else: Image.fromarray((np.clip(np.sqrt(f / 4), 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{k}_a.webp', quality=82, method=6)
    nn, r = load(n, 'n'), load(n, 'r', 'L'); q = np.dstack([nn[..., 0], nn[..., 1], np.clip(r / r.mean() * .5, 0, 1)])
    if k == 'brick': q = nn
    Image.fromarray((q * 255 + .5).astype('u1')).save(f'{OUT}/{k}_n.jpg', quality=78, subsampling=0, optimize=True)
