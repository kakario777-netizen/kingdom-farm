# 일부 그림만 바꿀 때: 새 원본(폴더)의 인물·초상만 새 시트에 담아 atlas.json/masks.json 항목을 덮어씀
# 사용: python3 tools/gpt/patch_gpt.py <새그림폴더>
import os, sys, json, math, base64
from PIL import Image
SRC = sys.argv[1]; DST = 'godot/sprites'
A = json.load(open(f'{DST}/atlas.json')); M = json.load(open(f'{DST}/masks.json'))
items = []
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.png'): continue
    fid = f[:-4]
    if fid == 'style_ref_npc': fid = 'npc_farmer'
    if fid.startswith(('npc_', 'ruler_', 'animal_')):
        base = fid.split('_')[1]; side = 'ur' if fid.endswith('_back') else 'dr'
        key, s, anchor = 'ch_%s_%s' % (base, side), 0.3, 'feet'
    elif fid.startswith('face_'): key, s, anchor = 'pt_' + fid[5:], 0.4, 'img'
    elif fid.startswith('pt_advisor'): key, s, anchor = fid, 0.4, 'img'
    else: continue
    im = Image.open(f'{SRC}/{f}').convert('RGBA')
    ax, ay = (512, 1490) if anchor == 'feet' else (im.width / 2, im.height)
    if fid.startswith('animal_'): ax, ay = 512, 990
    b = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox(); t = im.crop(b)
    t = t.resize((max(1, round(t.width * s)), max(1, round(t.height * s))), Image.LANCZOS)
    res = 1300 * s / 58.0 if anchor == 'feet' else 1.0
    items.append((key, t, (ax - b[0]) * s, (ay - b[1]) * s, round(res, 4)))
items.sort(key=lambda it: -it[1].height)
SZ = 4096; PAD = 16; sheets = []; x = y = rowh = 0; cur = None
def new():
    global cur, x, y, rowh
    cur = Image.new('RGBA', (SZ, SZ), (0, 0, 0, 0)); sheets.append(cur); x = y = PAD; rowh = 0
new(); base_n = len(A['sheets'])
for k, t, ax, ay, res in items:
    w, h = t.size
    if x + w + PAD > SZ: x = PAD; y += rowh + PAD; rowh = 0
    if y + h + PAD > SZ: new()
    cur.paste(t, (x, y))
    A['s'][k] = [base_n + len(sheets) - 1, x, y, w, h, round(ax, 1), round(ay, 1), res]
    x += w + PAD; rowh = max(rowh, h)
    W = max(1, math.ceil(w / res)); H = max(1, math.ceil(h / res))
    a = t.getchannel('A').resize((W, H), Image.BILINEAR); px = a.load(); bits = bytearray((W * H + 7) // 8)
    for yy in range(H):
        for xx in range(W):
            if px[xx, yy] > 90: n = yy * W + xx; bits[n >> 3] |= 1 << (n & 7)
    M[k] = [W, H, base64.b64encode(bytes(bits)).decode()]
imp = open(f'{DST}/sheet0.webp.import').read()
for i, s in enumerate(sheets):
    n = f'sheet{base_n + i}.webp'
    # 같은 이름 시트가 있으면 덮어씀(다시 패치할 때)
    s.save(f'{DST}/{n}', quality=92, method=6)
    if n not in A['sheets']: A['sheets'].append(n)
    if not os.path.exists(f'{DST}/{n}.import'):
        open(f'{DST}/{n}.import', 'w').write('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]' + imp.split('[params]')[1])
json.dump(A, open(f'{DST}/atlas.json', 'w'), separators=(',', ':'))
json.dump(M, open(f'{DST}/masks.json', 'w'), separators=(',', ':'))
print(len(items), 'sprites →', [f'sheet{base_n + i}' for i in range(len(sheets))])
