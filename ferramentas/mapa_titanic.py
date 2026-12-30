"""Mapa de papel del Titanic: hoja vertical del Atlántico Norte (Southampton arriba, Nueva York abajo).

    La hoja mide 1700×3040 px y la ventana del mapa 1540×2740 (exactamente 9:16). El eje vertical es la longitud
    (1,5°E arriba → 77,5°O abajo) y el horizontal la latitud invertida (63,5°N a la izquierda → 32,0°N a la derecha):
    el norte queda a la izquierda y el oeste abajo, como un mapa antiguo girado para caber en el móvil. Así caben
    arriba Reino Unido, Irlanda, Francia y España; abajo, Groenlandia, Canadá, la costa este de EE. UU. y Nueva York;
    y en medio, todo el Atlántico Norte.

    Datos: Natural Earth 10m (países, lagos, ríos) en ferramentas/dados/mapa/. La ruta es real:
    Southampton → Cherburgo → Queenstown (Cobh) → Fastnet → Corner (42°N 47°O) → pecio (41°43′N 49°57′O) →
    Nantucket → Ambrose → Nueva York. El pecio cae entre Corner y Nantucket, sobre el tramo final del gran círculo.
"""
import json
import math
import os
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
PROJ = AQUI.parent
PREVIA = PROJ / "previa"
GEO = AQUI / "dados" / "mapa"

# hoja y ventana del mapa
FOLHA_W, FOLHA_H = 1700, 3040
MX0, MY0, MW, MH = 80, 150, 1540, 2740
LAT_N, LAT_S = 63.5, 32.0                 # eje horizontal (arriba-izquierda → derecha: norte a la izquierda)
LON_E, LON_O = 1.5, -77.5                 # eje vertical (arriba → abajo: este arriba, oeste abajo)
S_LON = MH / (LON_E - LON_O)              # 34.6835 px/°
S_LAT = MW / (LAT_N - LAT_S)              # 48.8889 px/°

# mundo (tapete) y posición de la hoja en el mundo
MUNDO_W, MUNDO_H = 4400, 5200
WC = (2200, 2450)
OX, OY = WC[0] - FOLHA_W // 2, WC[1] - FOLHA_H // 2
SX0, SY0 = OX + MX0, OY + MY0            # origen del mundo = esquina de la ventana del mapa

SEA = (128, 156, 170)
CREM = (238, 232, 214)
CREM_CLARO = (247, 242, 228)
VECINOS = [(222, 214, 194), (214, 210, 188), (228, 218, 196), (212, 206, 182), (224, 212, 190), (218, 212, 190)]
CORES_PAIS = {
    "United Kingdom": (228, 203, 166),
    "Ireland": (214, 208, 178),
    "France": (226, 214, 186),
    "Spain": (220, 196, 160),
    "Portugal": (224, 204, 168),
    "United States of America": (226, 208, 172),
    "Canada": (224, 214, 188),
    "Greenland": (232, 230, 220),
    "Morocco": (222, 204, 170),
    "Algeria": (222, 204, 170),
}
AGUA = (92, 132, 166)
AGUA_OSC = (68, 100, 132)
TINTA = (43, 35, 28)
VERMELHO = (172, 46, 38)

# puntos de la ruta (lat, lon) — coordenadas reales
CIDADES = {
    "southampton": ("Southampton", 50.9000, -1.4000),
    "cherburgo": ("Cherburgo", 49.6300, -1.6200),
    "queenstown": ("Queenstown", 51.8500, -8.3000),
    "fastnet": ("Fastnet", 51.3890, -9.6030),
    "esquina": ("Corner", 42.0000, -47.0000),
    "pecio": ("Pecio", 41.7256, -49.9470),
    "nantucket": ("Nantucket", 40.5000, -69.0000),
    "ambroise": ("Ambrose", 40.4700, -73.8300),
    "nueva_york": ("Nueva York", 40.7000, -74.0000),
}
ROTA_NOMES = ["southampton", "cherburgo", "queenstown", "fastnet", "esquina", "pecio", "nantucket", "ambroise",
              "nueva_york"]
# etiquetas visibles en el mapa: clave -> (dx, dy, anclaje, tamaño, fuente)
ETIQUETAS = {
    "southampton": (-14, -8, "rm", 56, "ArchivoBlack-Regular.ttf"),
    "cherburgo": (18, 4, "lm", 52, "ArchivoBlack-Regular.ttf"),
    "queenstown": (-16, 10, "rm", 54, "ArchivoBlack-Regular.ttf"),
    "fastnet": (-12, 36, "rm", 30, "IBMPlexMono-Medium.ttf"),
    "esquina": (14, 6, "lm", 30, "IBMPlexMono-Medium.ttf"),
    "pecio": (-18, -14, "rt", 46, "ArchivoBlack-Regular.ttf"),
    "nantucket": (14, 8, "lm", 30, "IBMPlexMono-Medium.ttf"),
    "ambroise": (14, 4, "lm", 30, "IBMPlexMono-Medium.ttf"),
    "nueva_york": (-20, -8, "rm", 62, "ArchivoBlack-Regular.ttf"),
}
H_ETIQ = ("southampton", "cherburgo", "queenstown", "pecio", "nueva_york")


# ------------------------------------------------------------------ proyección
def ps(lon, lat):
    """(x, y) en px de la hoja (1700×3040)."""
    return (MX0 + (LAT_N - lat) * S_LAT, MY0 + (LON_E - lon) * S_LON)


def pw(lon, lat):
    """(x, y) en px de la ventana del mapa (1540×2740)."""
    return ((LAT_N - lat) * S_LAT, (LON_E - lon) * S_LON)


def cidade_world(nome):
    _, lat, lon = CIDADES[nome]
    x, y = pw(lon, lat)
    return (SX0 + x, SY0 + y)


def _motor():
    c = []
    if os.environ.get("EDITLABS_MOTOR"):
        c.append(Path(os.environ["EDITLABS_MOTOR"]))
    for b in [AQUI] + list(AQUI.parents):
        c += [b / "plugins" / "edit-labs-ai" / "motor" / "colagem", b / "motor" / "colagem"]
    for x in c:
        if (x / "pecas.py").exists():
            if str(x) not in sys.path:
                sys.path.insert(0, str(x))
            return x
    raise SystemExit("não achei motor/colagem (defina EDITLABS_MOTOR)")


_motor()
import pecas as PC  # noqa: E402


def _fonte(nome, corpo):
    return PC.fonte(nome, corpo)


def _textura(tom, w, h, semente, forca=0.80):
    pg = Image.open(_motor() / "kit" / "papel_antigo.jpg").convert("L")
    rng = np.random.default_rng(semente)
    cw, ch = min(w, pg.width - 800), min(h, pg.height - 800)
    x0 = int(rng.integers(400, pg.width - 400 - cw + 1))
    y0 = int(rng.integers(400, pg.height - 400 - ch + 1))
    bloco = np.asarray(pg.crop((x0, y0, x0 + cw, y0 + ch)), dtype=np.float32)
    reps_y, reps_x = -(-h // ch), -(-w // cw)
    linhas = []
    for i in range(reps_y):
        cols = []
        for j in range(reps_x):
            b = bloco if (i + j) % 2 == 0 else bloco[:, ::-1]
            cols.append(b)
        linha = np.concatenate(cols, axis=1)
        linhas.append(linha if i % 2 == 0 else linha[::-1])
    g = np.concatenate(linhas, axis=0)[:h, :w]
    g = (g - g.mean(dtype=np.float64)) / 255.0
    a = np.clip(np.array(tom, dtype=np.float32)[None, None, :] / 255.0 + g[..., None] * forca, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8)).convert("RGB")


def _janela_mask():
    """máscara L (MW×MH) da janela com borda suave de 1 px."""
    m = np.zeros((MH, MW), np.float32)
    m[1:-1, 1:-1] = 1.0
    return cv2.GaussianBlur(m, (0, 0), 0.7)


# ------------------------------------------------------------------ dados geográficos
def _polys(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]


_CACHE_GEO = {}


def _cor_pais(adm):
    if adm in CORES_PAIS:
        return CORES_PAIS[adm]
    return VECINOS[zlib.crc32(adm.encode("utf-8")) % len(VECINOS)]


def _paises_projetados():
    """[(nome, cor, [aneis projetados em px da janela])] só para os países que tocam a janela."""
    if "paises" in _CACHE_GEO:
        return _CACHE_GEO["paises"]
    d = json.loads((GEO / "ne_10m_admin_0_countries.geojson").read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        if not f.get("geometry"):
            continue
        adm = f["properties"].get("ADMIN") or f["properties"].get("NAME") or ""
        aneis = []
        for poly in _polys(f["geometry"]):
            for k, anel in enumerate(poly):
                lons = [p[0] for p in anel]
                lats = [p[1] for p in anel]
                if k > 0:
                    continue                      # furos (lagos interiores) ignorados no preenchimento
                if max(lons) < LON_O - 1 or min(lons) > LON_E + 1 or max(lats) < LAT_S - 1 or min(lats) > LAT_N + 1:
                    continue
                aneis.append([pw(lo, la) for lo, la in anel])
        if aneis:
            out.append((adm, _cor_pais(adm), aneis))
    _CACHE_GEO["paises"] = out
    return out


def _lagos_projetados():
    if "lagos" in _CACHE_GEO:
        return _CACHE_GEO["lagos"]
    d = json.loads((GEO / "ne_10m_lakes.geojson").read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        g = f.get("geometry")
        if not g:
            continue
        nome = f["properties"].get("name") or ""
        for poly in _polys(g):
            anel = poly[0]
            lons = [p[0] for p in anel]
            lats = [p[1] for p in anel]
            if max(lons) < LON_O or min(lons) > LON_E or max(lats) < LAT_S or min(lats) > LAT_N:
                continue
            out.append((nome, [pw(lo, la) for lo, la in anel]))
            break
    _CACHE_GEO["lagos"] = out
    return out


def _rios_projetados():
    if "rios" in _CACHE_GEO:
        return _CACHE_GEO["rios"]
    d = json.loads((GEO / "ne_10m_rivers_lake_centerlines.geojson").read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        g = f.get("geometry")
        if not g:
            continue
        rank = f["properties"].get("scalerank") or 9
        linhas = [g["coordinates"]] if g["type"] == "LineString" else (
            g["coordinates"] if g["type"] == "MultiLineString" else [])
        for ln in linhas:
            lons = [p[0] for p in ln]
            lats = [p[1] for p in ln]
            if max(lons) < LON_O or min(lons) > LON_E or max(lats) < LAT_S or min(lats) > LAT_N:
                continue
            out.append((rank, [pw(lo, la) for lo, la in ln]))
    _CACHE_GEO["rios"] = out
    return out


# ------------------------------------------------------------------ ruta y trayectoria
def _catmull(p, n=20):
    p = np.vstack([p[0], p, p[-1]])
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-2])
    return np.array(out, dtype=np.float64)


def _gc(a, b, n, incluir=True):
    """n puntos del gran círculo entre a y b (lat, lon en grados); incluir=True añade el punto final."""
    la1, lo1 = math.radians(a[0]), math.radians(a[1])
    la2, lo2 = math.radians(b[0]), math.radians(b[1])
    d = 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 +
                                math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    out = []
    for i in range(n):
        f = i / float(n) if incluir else i / float(n - 1)
        A = math.sin((1 - f) * d) / math.sin(d)
        B = math.sin(f * d) / math.sin(d)
        x = A * math.cos(la1) * math.cos(lo1) + B * math.cos(la2) * math.cos(lo2)
        y = A * math.cos(la1) * math.sin(lo1) + B * math.cos(la2) * math.sin(lo2)
        z = A * math.sin(la1) + B * math.sin(la2)
        out.append((math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))))
    if incluir:
        out.append(b)
    return out


def _rota_lonlat():
    """Puntos (lat, lon) de la ruta completa, con los tramos del canal y los gran círculo del Atlántico."""
    pts = [
        (50.90, -1.40), (50.82, -1.33), (50.74, -1.16), (50.55, -1.14), (50.22, -1.26), (49.88, -1.46),
        (49.63, -1.62),                                          # Cherburgo
        (49.72, -1.94), (49.92, -2.45), (50.02, -3.10), (49.96, -4.00), (49.96, -4.60),   # cabo de la Hague y sur de Cornualles
        (50.15, -6.10), (51.10, -7.65), (51.78, -8.22), (51.85, -8.30),                   # Roche's Point → Queenstown
        (51.66, -8.95), (51.389, -9.603),                                                  # Fastnet
    ]
    pts += _gc((51.389, -9.603), (42.0, -47.0), 12)                                        # gran círculo hasta el Corner
    pts += [(41.95, -48.0), (41.86, -48.6), (41.79, -49.1), (41.7256, -49.947)]            # Corner → pecio
    pts += _gc((41.7256, -49.947), (40.5, -69.0), 12)                                      # pecio → Nantucket
    pts += [(40.47, -70.60), (40.45, -72.20), (40.47, -73.83), (40.70, -74.00)]            # Nantucket → Ambrose → Nueva York
    return pts


def _rota_suave_janela(n=14):
    pts = np.array([pw(lon, lat) for lat, lon in _rota_lonlat()])
    return _catmull(pts, n)


def rota_amostrada(passo=3.0):
    """Ruta suavizada remuestreada por longitud de arco. Devuelve dict con arrays (s, x, y, ang) en px del mundo,
    total, s_nomes (s de cada punto nombrado) y s_pecio."""
    if "rota" in _CACHE_GEO:
        return _CACHE_GEO["rota"]
    pts = _rota_suave_janela()
    seg = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s[-1])
    ss = np.arange(0.0, total + 1e-6, passo)
    xs = np.interp(ss, s, pts[:, 0])
    ys = np.interp(ss, s, pts[:, 1])
    dx = np.gradient(xs, ss)
    dy = np.gradient(ys, ss)
    ang = np.degrees(np.arctan2(dy, dx))
    k = 9
    ker = np.ones(k) / k
    ang = np.convolve(np.pad(ang, k // 2, mode="edge"), ker, mode="valid")
    ang = np.degrees(np.unwrap(np.radians(ang)))
    ang[:k // 2] = ang[k // 2]
    ang[-(k // 2):] = ang[-k // 2 - 1]
    out = {"s": ss, "x": SX0 + xs, "y": SY0 + ys, "ang": ang, "total": total}
    s_nomes = {}
    for nome in ROTA_NOMES:
        x, y = cidade_world(nome)
        s_nomes[nome] = float(ss[int(np.argmin((out["x"] - x) ** 2 + (out["y"] - y) ** 2))])
    s_nomes["southampton"] = 0.0
    s_nomes["nueva_york"] = total
    out["s_nomes"] = s_nomes
    out["s_pecio"] = s_nomes["pecio"]
    _CACHE_GEO["rota"] = out
    return out


def pos_rota(s, r=None):
    """(x, y, ang) del mundo para la longitud de arco s (limitado a [0, total])."""
    r = r or rota_amostrada()
    sc = float(np.clip(s, 0.0, r["total"]))
    return (float(np.interp(sc, r["s"], r["x"])), float(np.interp(sc, r["s"], r["y"])),
            float(np.interp(sc, r["s"], r["ang"])))


def ruta_trecho(a, b, passo=4.0):
    """[(x, y) del mundo] entre las claves nombradas a y b (o valores de s si son números)."""
    r = rota_amostrada()
    sa = r["s_nomes"][a] if isinstance(a, str) else float(a)
    sb = r["s_nomes"][b] if isinstance(b, str) else float(b)
    n = max(2, int(round(abs(sb - sa) / passo)))
    out = []
    for i in range(n + 1):
        s = sa + (sb - sa) * i / n
        x, y, _ = pos_rota(s, r)
        out.append((x, y))
    return out


def rota_restante(passo=4.0):
    """[(x, y) del mundo] del pecio a Nueva York (lo que faltaba)."""
    return ruta_trecho("pecio", "nueva_york", passo)


# ------------------------------------------------------------------ folha (márgenes, mar, grados)
def _texto_rot(img, centro, txt, fonte_nome, corpo, cor, rot=-90, op=255, tracking=0):
    """desenha texto (eventualmente girado) centrado em 'centro' sobre img RGBA (in place)."""
    f = _fonte(fonte_nome, corpo)
    if tracking:
        larg = sum(f.getlength(c) + tracking for c in txt)
        w = int(larg + 40)
        h = int(corpo * 1.6 + 40)
        tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(tmp)
        x = 20.0
        for c in txt:
            d.text((x, h / 2), c, font=f, fill=cor + (op,), anchor="lm")
            x += f.getlength(c) + tracking
    else:
        l, t, r, b = f.getbbox(txt)
        tmp = Image.new("RGBA", (int(r - l + 40), int(b - t + 40)), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((20 - l, 20 - t), txt, font=f, fill=cor + (op,))
    if rot:
        tmp = tmp.rotate(rot, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(tmp, (int(round(centro[0] - tmp.width / 2)), int(round(centro[1] - tmp.height / 2))))


def construir_folha():
    """Hoja de papel cortada a tijera: márgenes con cartela, brújula girada, ventana del mar y rótulos de grado."""
    rng = np.random.default_rng(404)
    ss = 2

    def lado(x0, y0, x1, y1, nx, ny, n=26, amp=3.2):
        raw = np.cumsum(rng.normal(0, 1, n))
        raw -= np.linspace(raw[0], raw[-1], n)
        raw /= (np.abs(raw).max() + 1e-6)
        out = []
        for i, t in enumerate(np.linspace(0, 1, n, endpoint=False)):
            k = amp * (0.9 + 0.9 * raw[i]) + 1.6 * math.sin(6.283 * t * 3 + 0.4)
            out.append((x0 + (x1 - x0) * t + nx * k, y0 + (y1 - y0) * t + ny * k))
        return out

    pts = (lado(6, 6, FOLHA_W - 6, 6, 0, 1) + lado(FOLHA_W - 6, 6, FOLHA_W - 6, FOLHA_H - 6, -1, 0) +
           lado(FOLHA_W - 6, FOLHA_H - 6, 6, FOLHA_H - 6, 0, -1) + lado(6, FOLHA_H - 6, 6, 6, 1, 0))
    m = Image.new("L", (FOLHA_W * ss, FOLHA_H * ss), 0)
    ImageDraw.Draw(m).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    m = m.resize((FOLHA_W, FOLHA_H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))

    folha = _textura(CREM, FOLHA_W, FOLHA_H, 31, 0.55).convert("RGBA")
    folha.putalpha(m)

    yy, xx = np.mgrid[0:FOLHA_H, 0:FOLHA_W].astype(np.float32)
    a = np.asarray(folha, np.float32).copy()
    vin = 1.0 - 0.06 * np.clip((np.sqrt(((xx - FOLHA_W / 2) / 900) ** 2 + ((yy - FOLHA_H / 2) / 1650) ** 2) - 0.55), 0, 1)
    a[..., :3] *= vin[..., None]
    folha = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    wm = Image.new("L", (MW * ss, MH * ss), 0)
    ImageDraw.Draw(wm).rectangle([0, 0, MW * ss, MH * ss], fill=255)
    wm = wm.resize((MW, MH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    mar = _textura(SEA, MW, MH, 32, 0.55).convert("RGBA")
    arr = np.asarray(mar, np.float32).copy()
    yy2, xx2 = np.mgrid[0:MH, 0:MW].astype(np.float32)
    som = 1.0 - 0.10 * (yy2 / MH) ** 2 - 0.06 * (xx2 / MW) ** 2
    arr[..., :3] *= som[..., None]
    mar = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    mar.putalpha(wm)
    folha.alpha_composite(mar, (MX0, MY0))

    d = ImageDraw.Draw(folha)
    for inset, wdt, al in ((9, 3, 190), (16, 1, 120)):
        d.rectangle([MX0 + inset, MY0 + inset, MX0 + MW - inset, MY0 + MH - inset], outline=TINTA + (al,), width=wdt)

    # cartela (margem superior)
    f_tit = _fonte("ArchivoBlack-Regular.ttf", 46)
    d.text((MX0 + 4, 34), "ATLÁNTICO NORTE", font=f_tit, fill=TINTA + (235,))
    x_sub = int(MX0 + 4 + f_tit.getlength("ATLÁNTICO NORTE") + 22)
    d.text((x_sub, 44), "DE SOUTHAMPTON A NUEVA YORK · ABRIL DE 1912",
           font=_fonte("IBMPlexMono-Medium.ttf", 27), fill=TINTA + (200,))
    # brújula girada: N apunta a la izquierda, O (oeste) hacia abajo
    cx, cy = FOLHA_W - 156, 76
    d.line([(cx + 78, cy - 18), (cx - 8, cy - 18)], fill=TINTA + (210,), width=4)
    d.polygon([(cx - 24, cy - 18), (cx - 4, cy - 28), (cx - 4, cy - 8)], fill=TINTA + (210,))
    d.text((cx - 52, cy - 20), "N", font=_fonte("ArchivoBlack-Regular.ttf", 30), fill=TINTA + (220,), anchor="rm")
    d.line([(cx + 52, cy + 2), (cx + 52, cy + 78)], fill=TINTA + (210,), width=4)
    d.polygon([(cx + 52, cy + 92), (cx + 42, cy + 72), (cx + 62, cy + 72)], fill=TINTA + (210,))
    d.text((cx + 66, cy + 62), "O", font=_fonte("ArchivoBlack-Regular.ttf", 30), fill=TINTA + (220,), anchor="lm")

    # grados en los márgenes (latitudes arriba, longitudes a la izquierda)
    fg = _fonte("IBMPlexMono-Medium.ttf", 24)
    for lat in (60, 50, 40):
        x = MX0 + (LAT_N - lat) * S_LAT
        d.line([(x, MY0 - 14), (x, MY0)], fill=TINTA + (170,), width=2)
        d.text((x, MY0 - 34), f"{lat}°N", font=fg, fill=TINTA + (175,), anchor="mm")
    for lon in (0, -10, -20, -30, -40, -50, -60, -70):
        y = MY0 + (LON_E - lon) * S_LON
        d.line([(MX0 - 14, y), (MX0, y)], fill=TINTA + (170,), width=2)
        etq = "0°" if lon == 0 else f"{abs(lon)}°O"
        d.text((MX0 - 18, y), etq, font=fg, fill=TINTA + (175,), anchor="rm")

    d.text((FOLHA_W / 2, FOLHA_H - 52),
           "PROYECCIÓN EQUIRRECTANGULAR  ·  EJE VERTICAL: LONGITUD (ESTE ARRIBA, OESTE ABAJO)  ·  NORTE A LA IZQUIERDA",
           font=_fonte("IBMPlexMono-Medium.ttf", 23), fill=TINTA + (150,), anchor="mm")
    return folha


# ------------------------------------------------------------------ terras (papel colorido recortado)
def construir_terras():
    """Países recortados en papel (tonos claros) con borde blanco de tijera y contorno de tinta."""
    jan = _janela_mask()
    paises = _paises_projetados()
    masks = []
    uniao = np.zeros((MH, MW), np.float32)
    for adm, cor, aneis in paises:
        m = Image.new("L", (MW, MH), 0)
        dm = ImageDraw.Draw(m)
        for anel in aneis:
            if len(anel) >= 3:
                dm.polygon([(float(x), float(y)) for x, y in anel], fill=255)
        arr = np.asarray(m.filter(ImageFilter.GaussianBlur(0.65)), np.float32) / 255.0
        arr = np.clip(arr * 1.15, 0, 1) * jan
        uniao = np.maximum(uniao, arr)
        masks.append((adm, cor, arr))

    halo = cv2.dilate((uniao > 0.35).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    halo = cv2.GaussianBlur(halo, (0, 0), 1.3) * (cv2.dilate(jan, np.ones((3, 3), np.uint8)) > 0.01)
    out = np.zeros((MH, MW, 4), np.float32)
    out[..., :3] = np.array(CREM_CLARO, np.float32)
    out[..., 3] = halo * 0.96

    for k, (adm, cor, m) in enumerate(masks):
        tex = np.asarray(_textura(cor, MW, MH, 200 + k * 7, 0.62), np.float32)
        mb = cv2.GaussianBlur(m, (0, 0), 5)
        tex = tex * (0.93 + 0.11 * mb[..., None])
        er = cv2.erode((m > 0.5).astype(np.float32), np.ones((3, 3), np.uint8))
        cont = np.clip(cv2.GaussianBlur(m - er, (0, 0), 0.6) * 1.9, 0, 1) * 0.80
        tex = tex * (1 - cont[..., None]) + np.array(TINTA, np.float32) * cont[..., None]
        a = np.clip(m * 1.05, 0, 1)
        out[..., :3] = out[..., :3] * (1 - a[..., None]) + tex * a[..., None]
        out[..., 3] = np.maximum(out[..., 3], a)
    out[..., 3] *= jan
    rgba = np.dstack([np.clip(out[..., :3], 0, 255), np.clip(out[..., 3] * 255, 0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


# ------------------------------------------------------------------ aguas (lagos y ríos)
def construir_aguas():
    """Lagos y ríos del Natural Earth 10m dibujados a 2× y reducidos."""
    ss = 2
    jan = _janela_mask()
    lagos = _lagos_projetados()

    def pintar_lagos(filtro=None):
        m = Image.new("L", (MW * ss, MH * ss), 0)
        dm = ImageDraw.Draw(m)
        for nome, anel in lagos:
            if filtro is not None and not filtro(nome):
                continue
            if len(anel) >= 3:
                dm.polygon([(x * ss, y * ss) for x, y in anel], fill=255)
        return np.asarray(m.resize((MW, MH), Image.LANCZOS), np.float32) / 255.0

    todos = pintar_lagos()
    out = np.zeros((MH, MW, 4), np.float32)
    halo = cv2.GaussianBlur(cv2.dilate(np.clip(todos * 1.6, 0, 1), np.ones((5, 5), np.uint8)), (0, 0), 1.0) * 0.85
    out[..., :3] = np.array(CREM_CLARO, np.float32)
    out[..., 3] = halo * jan

    tex = np.asarray(_textura(AGUA, MW, MH, 51, 0.5), np.float32)
    a = np.clip(todos * 1.2, 0, 1) * jan
    er = cv2.erode((todos > 0.5).astype(np.float32), np.ones((3, 3), np.uint8))
    cont = np.clip(cv2.GaussianBlur(todos - er, (0, 0), 0.6) * 1.8, 0, 1) * 0.75
    tex = tex * (1 - cont[..., None]) + np.array(AGUA_OSC, np.float32) * cont[..., None]
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + tex * a[..., None]
    out[..., 3] = np.maximum(out[..., 3], a)

    mr = Image.new("L", (MW * ss, MH * ss), 0)
    dr = ImageDraw.Draw(mr)
    for rank, pts in _rios_projetados():
        if len(pts) < 2:
            continue
        w = 4 if rank <= 4 else (3 if rank <= 7 else 2)
        dr.line([(x * ss, y * ss) for x, y in pts], fill=255, width=int(w * ss), joint="curve")
    rline = np.asarray(mr.resize((MW, MH), Image.LANCZOS), np.float32) / 255.0
    a_r = np.clip(rline * 1.4, 0, 1) * jan * 0.82
    out[..., :3] = out[..., :3] * (1 - a_r[..., None]) + np.array(AGUA, np.float32) * a_r[..., None]
    out[..., 3] = np.maximum(out[..., 3], a_r)
    rgba = np.dstack([np.clip(out[..., :3], 0, 255), np.clip(out[..., 3] * 255, 0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


# ------------------------------------------------------------------ rótulos, ciudades, ruta de lápiz
def construir_rotulos():
    """Cuadrícula tenue, nombres de países y mares, ciudades de la ruta y la ruta punteada a lápiz (tramo navegado)."""
    lay = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for lat in (40, 50, 60):
        x = (LAT_N - lat) * S_LAT
        d.line([(x, 0), (x, MH)], fill=TINTA + (30,), width=2)
    for lon in (0, -10, -20, -30, -40, -50, -60, -70):
        y = (LON_E - lon) * S_LON
        d.line([(0, y), (MW, y)], fill=TINTA + (30,), width=2)

    # nombres de países (girados -90°, se leen de arriba a abajo)
    _texto_rot(lay, (420, 190), "REINO UNIDO", "ArchivoBlack-Regular.ttf", 42, TINTA, op=80, tracking=5)
    _texto_rot(lay, (500, 265), "IRLANDA", "ArchivoBlack-Regular.ttf", 36, TINTA, op=80, tracking=4)
    _texto_rot(lay, (830, 165), "FRANCIA", "ArchivoBlack-Regular.ttf", 44, TINTA, op=70, tracking=7)
    _texto_rot(lay, (1170, 225), "ESPAÑA", "ArchivoBlack-Regular.ttf", 56, TINTA, op=68, tracking=10)
    _texto_rot(lay, (1258, 350), "PORTUGAL", "IBMPlexMono-Medium.ttf", 32, TINTA, op=130, tracking=4)
    _texto_rot(lay, (395, 2135), "CANADÁ", "ArchivoBlack-Regular.ttf", 72, TINTA, op=66, tracking=16)
    _texto_rot(lay, (1325, 2410), "ESTADOS UNIDOS", "ArchivoBlack-Regular.ttf", 42, TINTA, op=70, tracking=8)
    _texto_rot(lay, (700, 2005), "TERRANOVA", "IBMPlexMono-Medium.ttf", 36, TINTA, op=130, tracking=5)
    _texto_rot(lay, (92, 1660), "GROENLANDIA", "IBMPlexMono-Medium.ttf", 36, TINTA, op=140, tracking=5)

    # mares (tinta clara)
    _texto_rot(lay, (626, 1140), "OCÉANO ATLÁNTICO NORTE", "IBMPlexMono-Medium.ttf", 48, (248, 246, 236), op=165,
               tracking=8)
    _texto_rot(lay, (300, 1800), "MAR DEL LABRADOR", "IBMPlexMono-Medium.ttf", 30, (240, 246, 250), op=140,
               tracking=5)

    # ruta punteada a lápiz: solo el tramo navegado (Southampton → pecio); lo que faltaba queda en blanco
    r = rota_amostrada()
    s_fin = r["s_pecio"]
    ss_ = np.arange(0.0, s_fin, 4.0)
    xs_ = np.interp(ss_, r["s"], r["x"] - SX0)
    ys_ = np.interp(ss_, r["s"], r["y"] - SY0)
    dash = np.floor(ss_ / 20.0).astype(int) % 2 == 0
    for i in range(len(ss_) - 1):
        if dash[i]:
            d.line([(xs_[i], ys_[i]), (xs_[i + 1], ys_[i + 1])], fill=(126, 88, 66, 160), width=6)

    # puntos y etiquetas
    for chave, (nome, lat, lon) in CIDADES.items():
        x, y = pw(lon, lat)
        if not (-20 <= x <= MW + 20 and -20 <= y <= MH + 20):
            continue
        hero = chave in H_ETIQ
        if hero:
            d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=CREM_CLARO + (255,), outline=TINTA + (235,), width=3)
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=VERMELHO + (255,))
        else:
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=CREM_CLARO + (235,), outline=TINTA + (200,), width=2)
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=VERMELHO + (240,))
        if chave in ETIQUETAS:
            dx, dy, anc, corpo, fn = ETIQUETAS[chave]
            f = _fonte(fn, corpo)
            if chave == "pecio":
                txt = "PECIO · 41°43′N 49°57′O"
                cor = (122, 32, 26)
            elif hero:
                txt = nome.upper()
                cor = (132, 34, 28)
            else:
                txt = nome.upper()
                cor = TINTA
            d.text((x + dx, y + dy), txt, font=f, fill=cor + (245,), anchor=anc,
                   stroke_width=4, stroke_fill=CREM_CLARO + (235,))
    return lay


# ------------------------------------------------------------------ fondo (tapete) y caché
def construir_fundo():
    """Tapete azul-pizarra oscuro con grano de papel (fondo del mundo)."""
    w, h = MUNDO_W, MUNDO_H
    rng = np.random.default_rng(91)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.zeros((h, w, 3), np.float32)
    col_centro = np.array((32, 48, 56), np.float32)
    col_borde = np.array((14, 22, 28), np.float32)
    r = np.sqrt(((xx - WC[0]) / (w * 0.60)) ** 2 + ((yy - WC[1]) / (h * 0.56)) ** 2)
    t = np.clip(r, 0, 1)[..., None]
    base[:] = col_centro * (1 - t) + col_borde * t
    g = rng.normal(0, 1, (h // 8 + 2, w // 8 + 2)).astype(np.float32)
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
    g2 = rng.normal(0, 1, (h // 3 + 2, w // 3 + 2)).astype(np.float32)
    g2 = cv2.resize(g2, (w, h), interpolation=cv2.INTER_CUBIC)
    base += (g * 7.0 + g2 * 2.0)[..., None]
    m = rng.normal(0, 1, (h // 150 + 2, w // 150 + 2)).astype(np.float32)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC)
    base += (m * 10.0)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def gerar_cache(forcar=False):
    """Genera/recarga los PNG de la hoja en previa/ y devuelve las capas."""
    PREVIA.mkdir(parents=True, exist_ok=True)
    f_folha = PREVIA / "_tit_folha.png"
    f_terras = PREVIA / "_tit_terras.png"
    f_aguas = PREVIA / "_tit_aguas.png"
    f_rot = PREVIA / "_tit_rotulos.png"
    if forcar or not (f_folha.exists() and f_terras.exists() and f_aguas.exists() and f_rot.exists()):
        construir_folha().save(f_folha)
        construir_terras().save(f_terras)
        construir_aguas().save(f_aguas)
        construir_rotulos().save(f_rot)
    return {"folha": Image.open(f_folha).convert("RGBA"), "terras": Image.open(f_terras).convert("RGBA"),
            "aguas": Image.open(f_aguas).convert("RGBA"), "rotulos": Image.open(f_rot).convert("RGBA")}


def montar_mapa_world(c):
    """Folha completa (RGBA 1700×3040) con todas las capas compuestas."""
    hoja = c["folha"].copy()
    hoja.alpha_composite(c["terras"], (MX0, MY0))
    hoja.alpha_composite(c["aguas"], (MX0, MY0))
    hoja.alpha_composite(c["rotulos"], (MX0, MY0))
    return hoja


if __name__ == "__main__":
    forcar = "--forcar" in sys.argv
    c = gerar_cache(forcar)
    mapa = montar_mapa_world(c)
    mapa.save(PREVIA / "_tit_mapa_world.png")
    pv = Image.new("RGB", mapa.size, (22, 34, 36))
    pv.paste(mapa, (0, 0), mapa)
    pv.resize((FOLHA_W // 2, FOLHA_H // 2), Image.LANCZOS).save(PREVIA / "_tit_mapa_preview.jpg", quality=88)
    r = rota_amostrada()
    print("rota total px:", round(r["total"], 1), "| amostras:", len(r["s"]))
    for nome in ROTA_NOMES:
        x, y = cidade_world(nome)
        print(f"  {nome:12s} mundo=({x:.1f}, {y:.1f})  s={r['s_nomes'][nome]:.1f}  ({100 * r['s_nomes'][nome] / r['total']:.1f} %)")
    print("ok")
