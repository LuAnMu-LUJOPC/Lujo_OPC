import sys, re, math

ENTRADA = sys.argv[1] if len(sys.argv) > 1 else "entrada.txt"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else "salida.txt"
Z_CORTE = float(input("Bajada en Z: "))
Z_SUBIDA = float(input("Subida en Z (recomendación 0.2): "))
F_BAJADA= float(input("Feed al bajar:"))
F_CORTE= float(input("Feed del corte:"))
TOL= (float(input("Herramienta que usas (en mm)")))/1000

def xy(l):
    x = re.search(r'X(-?[\d.]+)', l); y = re.search(r'Y(-?[\d.]+)', l)
    return (float(x.group(1)), float(y.group(1))) if x and y else None

paths = []  # {'pts':[...], 'circ':None|(end)}
lines = [l.strip() for l in open(ENTRADA, encoding="utf-8", errors="ignore")]
i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith("G00") and "X" in l:
        paths.append({'pts': [xy(l)], 'circ': False})
    elif l.startswith("G03"):
        e = xy(lines[i + 1])
        paths[-1]['pts'].append(e); paths[-1]['circ'] = True
        i += 2
    elif l.startswith("G01") and "X" in l and paths:
        paths[-1]['pts'].append(xy(l))
    i += 1

lim, vistos = [], set()
for p in paths:
    pts = [p['pts'][0]]
    for q in p['pts'][1:]:
        if math.dist(q, pts[-1]) > 1e-6 or p['circ']:
            pts.append(q)
    if len(pts) < 2:
        continue
    k = tuple(pts); kr = tuple(reversed(pts))
    if k in vistos or (not p['circ'] and kr in vistos):
        continue
    vistos.add(k)
    lim.append({'pts': pts, 'circ': p['circ']})

pos, pend, orden = None, lim[:], []
while pend:
    if pos is None:
        pos = pend[0]['pts'][0]
    best = None
    for idx, p in enumerate(pend):
        d1 = math.dist(pos, p['pts'][0])
        d2 = math.dist(pos, p['pts'][-1]) if not p['circ'] else 1e9
        d, rev = (d1, False) if d1 <= d2 else (d2, True)
        if best is None or d < best[0]:
            best = (d, idx, rev)
    d, idx, rev = best
    p = pend.pop(idx)
    if rev:
        p = {'pts': p['pts'][::-1], 'circ': False}
    orden.append(p)
    pos = p['pts'][-1]

f = lambda v: f"{v:.4f}"
out = ["G28", "M06 1", "M03 S1500"]
pos = None
necesita_f = False
for p in orden:
    s = p['pts'][0]
    if pos is None or math.dist(pos, s) > TOL:
        out.append(f"G00 Z{f(Z_SUBIDA)}")
        out.append(f"G00 X{f(s[0])} Y{f(s[1])}")
        out.append(f"G01 Z{f(Z_CORTE)} F{F_BAJADA}")
        necesita_f = True
    if p['circ']:
        e = p['pts'][1]
        necesita_f = False
        out += [f"F{F_CORTE}", "G03 0", f"  X{f(e[0])} Y{f(e[1])} Z{f(Z_CORTE)}", "  G05"]
    else:
        for n, q in enumerate(p['pts'][1:]):
            out.append(f"G01 X{f(q[0])} Y{f(q[1])}" + (f" F{F_CORTE}" if necesita_f else ""))
            necesita_f = False
    pos = p['pts'][-1]
out += [f"G00 Z{f(Z_SUBIDA)}", "G28", "M30"]
open(SALIDA, "w").write("\n".join(out) + "\n")
print(len(paths), "trazos originales ->", len(orden), "trazos;", len(out), "líneas")

