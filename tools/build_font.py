#!/usr/bin/env python3
"""index.html 에 나오는 글자만 골라 Pretendard 가변 글꼴을 줄이고 index.html 안에 넣음.
필요한 것: pip install fonttools brotli
쓰는 법:   python3 tools/build_font.py PretendardVariable.ttf index.html
게임에 새 글자를 넣었으면 다시 돌리면 됨. 빠진 글자는 기기 글꼴로 나옴.
라이선스(OFL 1.1)가 고친 글꼴에 원래 이름(Pretendard)을 쓰지 못하게 해서 UJ Sans 로 이름을 바꿈."""
import sys, re, io, base64
from fontTools import subset
from fontTools.ttLib import TTFont
src, html = sys.argv[1:3]
s = open(html, encoding='utf-8').read()
M = re.compile(r"(/\*UJFONT\*/')[^']*(')")
assert len(M.findall(s)) == 1, 'index.html 에 글꼴 자리가 없음'
chars = {c for c in M.sub(r'\1\2', s) if ord(c) > 32} | {chr(i) for i in range(32, 127)}
f = TTFont(src); have = set(f.getBestCmap())
o = subset.Options(); o.layout_features = ['kern', 'mark', 'mkmk', 'ccmp', 'locl', 'tnum']; o.name_IDs = ['*']; o.hinting = False; o.flavor = 'woff2'; o.notdef_outline = True
u = subset.Subsetter(o); u.populate(unicodes=[ord(c) for c in chars if ord(c) in have]); u.subset(f)
for n in f['name'].names:
    if n.nameID in (0, 13, 14): continue   # 저작권과 라이선스 글은 그대로
    t = n.toUnicode()
    if 'pretendard' in t.lower(): n.string = re.sub('pretendard( ?variable)?', lambda m: 'UJSans' if n.nameID in (6, 25) else 'UJ Sans', t, flags=re.I)
b = io.BytesIO(); f.flavor = 'woff2'; f.save(b); d = base64.b64encode(b.getvalue()).decode()
s = M.sub(lambda m: m.group(1) + d + m.group(2), s); open(html, 'w', encoding='utf-8').write(s)
miss = sorted(c for c in chars if ord(c) not in have)
print('글자', len(chars), '한글', sum('가' <= c <= '힣' for c in chars), '글꼴 KB', len(b.getvalue()) // 1024, '없는 글자', ''.join(miss))
