"""Peças de papel do Titanic (ep. 2 "La ruta que se corta", série «Viajes con reloj»).

Tudo o que entra na cena e não é mapa: transatlântico de papel (4 chaminés, 2 mastros, botes, casco negro),
relógio de papel 23:40 → 02:20, régua de profundidade (0 → 3.800 m), iceberg de papel para o mapa, fichas de dados,
selos de borracha, cartões de foto P&B com bordo branco de tesoura, tiras de papel rasgado com marcador amarelo
animável e o botão final SÍGUEME.

Uso: python pecas_titanic.py  -> folha de conferência em previa/_tit_pecas.jpg
"""
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
PROJ = AQUI.parent
def _ref_dir():
    """pasta de referências do episódio: primeiro a local (repositório), depois a do canal (árvore de trabalho)"""
    for c in (PROJ / "referencias" / "titanic", PROJ.parent / "referencias" / "titanic"):
        if (c / "_final").is_dir():
            return c
    return PROJ / "referencias" / "titanic"


REF = _ref_dir()
D = REF / "_final"
PREVIA = PROJ / "previa"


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

TINTA = PC.TINTA
VERMELHO = PC.VERMELHO
AMARELO = (255, 208, 46)
CREME_TIRA = (247, 241, 226)
PAPEL_FOTO = (246, 241, 229)
INK2 = (72, 60, 48)

ROJO = (168, 52, 44)
ROJO_OSC = (118, 36, 32)
CARBON = (50, 46, 42)
CASCO = (44, 41, 38)
GRIS = (128, 120, 108)
CREMA = (245, 238, 220)
ORO = (224, 172, 72)
OCRE = (214, 152, 76)
VERDE = (62, 110, 98)
AZUL = (70, 110, 150)
CARA_RELOGIO = (250, 245, 232)
HIELO = (236, 243, 246)
HIELO_SOMBRA = (196, 216, 226)
HIELO_LINHA = (140, 172, 190)


# ------------------------------------------------------------------ fotos P&B (mesmo padrão de Punto Nemo / Transiberiano)
def bw(im, forca=1.12, gama=1.0):
    """preto e branco de verdade, com contraste ajustável em volta de 0,52"""
    g = np.asarray(im.convert("L"), np.float32) / 255.0
    g = np.clip((g - 0.52) * forca + 0.52, 0, 1) ** gama
    return Image.fromarray((g * 255 + 0.5).astype(np.uint8)).convert("RGB")


def foto_bw(im, w, h, foco=(0.5, 0.5), crop=None, forca=1.12, gama=1.0):
    from PIL import ImageOps
    if isinstance(im, (str, Path)):
        im = ImageOps.exif_transpose(Image.open(im))
    im = im.convert("RGB")
    if crop:
        im = im.crop(crop)
    w0, h0 = im.size
    r = w / h
    if w0 / h0 > r:
        nw = int(h0 * r)
        x0 = int(min(max(foco[0] * w0 - nw / 2, 0), w0 - nw))
        im = im.crop((x0, 0, x0 + nw, h0))
    else:
        nh = int(w0 / r)
        y0 = int(min(max(foco[1] * h0 - nh / 2, 0), h0 - nh))
        im = im.crop((0, y0, w0, y0 + nh))
    im = im.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    return bw(im, forca, gama)


def mascara_tijera(w, h, semente=1, amp=2.2, n=20):
    """máscara L com recorte à mão (borda levemente ondulada, sem cantos perfeitos)"""
    rng = np.random.default_rng(semente)
    w, h = int(w), int(h)

    def lado(x0, y0, x1, y1, nx, ny):
        raw = np.cumsum(rng.normal(0, 1, n))
        raw -= np.linspace(raw[0], raw[-1], n)
        raw /= (np.abs(raw).max() + 1e-6)
        out = []
        for i, t in enumerate(np.linspace(0, 1, n, endpoint=False)):
            k = amp * (0.95 + 0.85 * raw[i])
            out.append((x0 + (x1 - x0) * t + nx * k, y0 + (y1 - y0) * t + ny * k))
        return out

    pts = (lado(0, 0, w, 0, 0, 1) + lado(w, 0, w, h, -1, 0) +
           lado(w, h, 0, h, 0, -1) + lado(0, h, 0, 0, 1, 0))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.filter(ImageFilter.GaussianBlur(0.6))


def fonte_que_cabe(txt, fonte_nome, corpo, largura_max, corpo_min=16):
    c = float(corpo)
    while c > corpo_min and PC.fonte(fonte_nome, int(round(c))).getlength(txt) > largura_max:
        c -= 1.0
    c = int(round(c))
    return PC.fonte(fonte_nome, c), c


def con_fita(img, larg=140, alt=42, ang=-8, semente=1, dx=0):
    """cola uma tira de fita crepe no topo (centro) de uma peça RGBA, devolvendo a peça numa tela maior"""
    pad = alt
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + pad), (0, 0, 0, 0))
    out.alpha_composite(img.convert("RGBA"), (pad, pad))
    t = PC.fita(larg, alt, ang, semente)
    out.alpha_composite(t, (int(out.width / 2 - t.width / 2 + dx), int(pad - t.height / 2 + 4)))
    return out


def tarjeta_foto(im, w, h, foco=(0.5, 0.5), crop=None, l1=None, l2=None, cap_px=None, cap2_px=None, semente=1,
                 fita=False, forca=1.12, gama=1.0, margem=None, cor_txt=TINTA, amp=2.4):
    """cartão-polaroide: foto P&B colada em papel claro, com legenda opcional embaixo e corte de tesoura"""
    m = margem if margem is not None else max(10, int(round(w * 0.038)))
    cap_px = cap_px or max(30, int(round(w * 0.13)))
    cap2_px = cap2_px or max(22, int(round(w * 0.075)))
    alto_cap = 0
    if l1:
        alto_cap += int(cap_px * 1.42)
    if l2:
        alto_cap += int(cap2_px * 1.6)
    if l1 or l2:
        alto_cap += int(m * 0.35)
    W = int(round(w + 2 * m))
    H = int(round(m + h + alto_cap + (m if not alto_cap else m * 0.85)))
    card = PC.textura_papel(W, H, PAPEL_FOTO, semente)
    card.paste(foto_bw(im, w, h, foco, crop, forca, gama), (m, m))
    d = ImageDraw.Draw(card)
    y = m + h + int(m * 0.30)
    if l1:
        fo, c = fonte_que_cabe(l1, "ArchivoBlack-Regular.ttf", cap_px, W - 2 * m - 4)
        d.text((W / 2, y + c * 0.62), l1, font=fo, fill=cor_txt + (255,), anchor="mm")
        y += int(cap_px * 1.42)
    if l2:
        fo2, c2 = fonte_que_cabe(l2, "IBMPlexMono-Medium.ttf", cap2_px, W - 2 * m - 4)
        d.text((W / 2, y + c2 * 0.56), l2, font=fo2, fill=INK2 + (255,), anchor="mm")
    card.putalpha(mascara_tijera(W, H, semente, amp))
    if fita:
        card = con_fita(card, int(W * 0.34), int(max(34, cap_px * 0.55)), -7, semente + 3)
    return card


# ------------------------------------------------------------------ marcador e tiras rasgadas
def barra_marcador(w, h, semente=1, cor=AMARELO, op=0.80):
    """risca de marcador (ressaltador): faixa amarela translúcida, com riscas e pontas irregulares"""
    ss = 2
    W, H = max(8, int(w * ss)), max(6, int(h * ss))
    rng = np.random.default_rng(semente)
    yv = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    base = np.ones((H, W), np.float32)
    for _ in range(3):
        yy = rng.uniform(0.1, 0.9)
        base *= 1 - 0.05 * np.exp(-((yv - yy) / rng.uniform(0.05, 0.11)) ** 2)
    n = rng.normal(0, 1, (H, max(8, W // 26))).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    base *= 0.93 + 0.07 * np.tanh(n)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    left = (0.020 + 0.018 * np.sin(v * 7.0 + semente)) * W
    right = W - (0.030 + 0.020 * np.sin(v * 5.0 + semente * 1.7)) * W
    a = np.clip((xx - left) / (0.025 * W), 0, 1) * np.clip((right - xx) / (0.035 * W), 0, 1)
    top = 0.030 * H + 0.022 * H * np.sin(u * 5.0 + semente * 0.9)
    bot = H - 0.030 * H - 0.025 * H * np.sin(u * 4.0 + semente * 1.3)
    a *= np.clip((yy - top) / (0.07 * H), 0, 1) * np.clip((bot - yy) / (0.07 * H), 0, 1)
    a = cv2.GaussianBlur(a, (0, 0), 1.3)
    rgb = np.array(cor, np.float32)[None, None, :] * base[..., None]
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a * op * 255, 0, 255)]).astype(np.uint8)
    return Image.fromarray(out, "RGBA").resize((int(w), int(h)), Image.LANCZOS)


def texto_transp(txt, corpo, fonte_nome="ArchivoBlack-Regular.ttf", cor=TINTA, pad=10):
    fo = PC.fonte(fonte_nome, int(round(corpo)))
    asc, desc = fo.getmetrics()
    w = int(math.ceil(fo.getlength(txt))) + 2 * pad
    h = int(asc + desc) + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w / 2, h / 2), txt, font=fo, fill=cor + (255,), anchor="mm")
    im.info["texto_px"] = int(round(corpo))
    im.info["texto_min"] = 46
    return im


def tira_partes(partes, corpo=70, semente=5, pad=(30, 20), sobra=26, fonte_nome="ArchivoBlack-Regular.ttf",
                fundo=CREME_TIRA, hl=AMARELO, hl_op=0.94, amp=1.2, cor=TINTA):
    """Tira de papel rasgado com texto e barras de marcador SEPARADAS (para entrar POR TRÁS do texto e animar).
    partes: [(texto, marcado_bool)]. Volta dict: strip, texto, barras = [(dx_esq, dy_centro, w, h, img, idx, txt)],
    W, H. dx/dy em px relativos ao centro da tira."""
    fo = PC.fonte(fonte_nome, int(round(corpo)))
    larg = sum(fo.getlength(p[0]) for p in partes)
    W = int(math.ceil(larg) + 2 * pad[0] + sobra)
    H = int(corpo * 1.26 + 2 * pad[1])
    x0 = pad[0] + sobra / 2
    yc = H / 2 + 1
    strip = PC.rasgar(PC.textura_papel(W, H, fundo, semente), amp=amp, passo=16, semente=semente)
    strip.info["texto_px"] = int(round(corpo))
    strip.info["texto_min"] = 46
    texto = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dt = ImageDraw.Draw(texto)
    x = x0
    barras = []
    for i, p in enumerate(partes):
        txt, marcado = p[0], bool(p[1])
        wt = fo.getlength(txt)
        a, b = txt.strip(), txt
        if marcado:
            lead = len(b) - len(b.lstrip())
            wvis = fo.getlength(a)
            w_lead = fo.getlength(b[:lead]) if lead else 0.0
            bw_ = int(wvis + 26)
            bh_ = int(corpo * 0.76)
            bar = barra_marcador(bw_, bh_, semente * 13 + i, hl, hl_op)
            dx = x + w_lead - 13 - W / 2
            dy = yc + corpo * 0.01 - H / 2
            barras.append((dx, dy, bw_, bh_, bar, i, a))
        dt.text((x, yc), txt, font=fo, fill=cor + (255,), anchor="lm")
        x += wt
    texto.info["texto_px"] = int(round(corpo))
    texto.info["texto_min"] = 46
    return {"strip": strip, "texto": texto, "barras": barras, "W": W, "H": H}


def tira_bloques(lineas, corpo=72, semente=5, pad=(32, 24), fonte_nome="ArchivoBlack-Regular.ttf",
                 fundo=CREME_TIRA, entre=1.16, hl=AMARELO, hl_op=0.94, amp=3.0, cor=TINTA):
    """Tira de papel rasgado com uma ou mais linhas centralizadas e barras de marcador animáveis (por trás do texto).
    lineas: [[(txt, marcado), ...], ...]. Volta dict: strip, texto, barras = [(dx, dy, bw, bh, img, (li, pi), txt)], W, H."""
    fo = PC.fonte(fonte_nome, int(round(corpo)))
    lh = corpo * entre
    largs = [sum(fo.getlength(p[0]) for p in ln) for ln in lineas]
    W = int(math.ceil(max(largs)) + 2 * pad[0]) + 8
    H = int(math.ceil(lh * len(lineas) + 2 * pad[1]))
    strip = PC.rasgar(PC.textura_papel(W, H, fundo, semente), amp=amp, passo=18, semente=semente)
    strip.info["texto_px"] = int(round(corpo))
    strip.info["texto_min"] = 46
    texto = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dt = ImageDraw.Draw(texto)
    barras = []
    for li, ln in enumerate(lineas):
        yc = pad[1] + lh * (li + 0.5)
        x = (W - largs[li]) / 2
        for pi, (txt, marcado) in enumerate(ln):
            wt = fo.getlength(txt)
            if marcado:
                a, b = txt.strip(), txt
                lead = len(b) - len(b.lstrip())
                wvis = fo.getlength(a)
                w_lead = fo.getlength(b[:lead]) if lead else 0.0
                bw_ = int(wvis + 26)
                bh_ = int(corpo * 0.76)
                bar = barra_marcador(bw_, bh_, semente * 13 + li * 7 + pi, hl, hl_op)
                dx = x + w_lead - 13 - W / 2
                dy = yc + corpo * 0.012 - H / 2
                barras.append((dx, dy, bw_, bh_, bar, (li, pi), a))
            dt.text((x, yc), txt, font=fo, fill=cor + (255,), anchor="lm")
            x += wt
    texto.info["texto_px"] = int(round(corpo))
    texto.info["texto_min"] = 46
    return {"strip": strip, "texto": texto, "barras": barras, "W": W, "H": H}


def tira_linhas(linhas, corpo=74, semente=5, pad=(34, 26), fonte_nome="ArchivoBlack-Regular.ttf", fundo=CREME_TIRA,
                cor=TINTA, entre=1.08, amp=4):
    """Tira de papel rasgado com uma ou mais linhas centralizadas (sem ressalto)."""
    fo = PC.fonte(fonte_nome, int(round(corpo)))
    lh = int(round(corpo * entre))
    W = int(max(fo.getlength(t) for t in linhas) + 2 * pad[0]) + 8
    H = int(lh * len(linhas) + 2 * pad[1]) + 8
    im = PC.textura_papel(W, H, fundo, semente)
    d = ImageDraw.Draw(im)
    y = pad[1] + lh / 2
    for t in linhas:
        d.text((W / 2, y), t, font=fo, fill=cor + (255,), anchor="mm")
        y += lh
    im = PC.rasgar(im, amp=amp, passo=16, semente=semente)
    im.info["texto_px"] = int(round(corpo))
    im.info["texto_min"] = 46
    return im


# ------------------------------------------------------------------ relógio
def _reloj_dial(d, hora=8, minuto=0, acento=VERMELHO, cara=CARA_RELOGIO, ss=3):
    """mostrador redondo de relógio analógico (RGBA, d×d px)"""
    N = int(round(d * ss))
    c = N / 2.0
    r = N * 0.455
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    def circ(rr, fill=None, outline=None, w=0):
        dr.ellipse([c - rr, c - rr, c + rr, c + rr], fill=fill, outline=outline, width=int(w))

    circ(r, fill=cara + (255,), outline=TINTA + (255,), w=N * 0.048)
    circ(r * 0.83, outline=TINTA + (70,), w=N * 0.010)
    for k in range(60):
        a = math.radians(k * 6 - 90)
        if k % 5 == 0:
            r0 = r * (0.70 if k % 15 == 0 else 0.73)
            r1 = r * 0.86
            w = N * 0.036 if k % 15 == 0 else N * 0.024
        else:
            r0, r1, w = r * 0.81, r * 0.85, N * 0.008
        dr.line([(c + math.cos(a) * r0, c + math.sin(a) * r0), (c + math.cos(a) * r1, c + math.sin(a) * r1)],
                fill=TINTA + (255,), width=max(1, int(w)))
    am = math.radians((minuto % 60) * 6 - 90)
    ah = math.radians(((hora % 12) + minuto / 60.0) * 30 - 90)

    def mano(ang, r0, r1, w, cor):
        p0 = (c + math.cos(ang) * r0, c + math.sin(ang) * r0)
        p1 = (c + math.cos(ang) * r1, c + math.sin(ang) * r1)
        dr.line([p0, p1], fill=cor + (255,), width=int(w))
        dr.ellipse([p1[0] - w / 2, p1[1] - w / 2, p1[0] + w / 2, p1[1] + w / 2], fill=cor + (255,))

    mano(am, -r * 0.10, r * 0.70, N * 0.034, TINTA)
    mano(ah, -r * 0.06, r * 0.46, N * 0.058, acento)
    circ(N * 0.045, fill=TINTA + (255,))
    circ(N * 0.018, fill=cara + (255,))
    return im.resize((int(round(d)), int(round(d))), Image.LANCZOS)


def relogio_papel(diam=160, hora=8, minuto=0, semente=1, borda=7, acento=VERMELHO):
    """relógio de papel recortado com bordo branco de tesoura (para colar em cartões ou no mapa)."""
    dial = _reloj_dial(diam - 2 * borda - 4, hora, minuto, acento)
    tela = Image.new("RGBA", (diam - 2 * borda - 4, diam - 2 * borda - 4), (0, 0, 0, 0))
    tela.alpha_composite(dial)
    return PC.recorte(tela, borda=borda, envelhece=False, semente=semente)


def reloj_intervalo(semente=21, W=820, H=430):
    """Cartão de papel rasgado: mostrador 23:40 → seta → mostrador 02:20, com legenda «2 H 40 MIN».
    (da colisão à hora em que o Titanic afundou: 2 h 40 min, menos de três horas)"""
    im = PC.textura_papel(W, H, (250, 243, 226), semente)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 12], fill=ROJO + (255,))
    dd = 250
    cx1, cx2, cy = 196, W - 196, 166
    for cx, hh, mm, acento in ((cx1, 23, 40, TINTA), (cx2, 2, 20, VERMELHO)):
        dial = _reloj_dial(dd, hh, mm, acento=acento)
        im.alpha_composite(dial, (int(cx - dd / 2), int(cy - dd / 2)))
    # seta entre os relógios
    xa, xb = cx1 + dd / 2 + 20, cx2 - dd / 2 - 22
    ya = cy
    d.line([(xa, ya), (xb, ya)], fill=TINTA + (255,), width=10)
    d.polygon([(xb + 22, ya), (xb - 4, ya - 24), (xb - 4, ya + 24)], fill=TINTA + (255,))
    fnum = PC.fonte("ArchivoBlack-Regular.ttf", 56)
    d.text((cx1, 336), "23:40", font=fnum, fill=TINTA + (255,), anchor="mm")
    d.text((cx2, 336), "02:20", font=fnum, fill=VERMELHO + (255,), anchor="mm")
    fsub = PC.fonte("IBMPlexMono-Medium.ttf", 30)
    d.text((W / 2, 398), "2 H 40 MIN  ·  MENOS DE TRES HORAS", font=fsub, fill=INK2 + (255,), anchor="mm")
    im = PC.rasgar(im, amp=5, passo=18, semente=semente)
    im.info["texto_px"] = 56
    im.info["texto_min"] = 46
    return im


# ------------------------------------------------------------------ transatlântico de papel
def transatlantico_papel(larg=520, semente=3, borda=9):
    """Transatlântico de papel (perfil, proa à direita): casco negro, superestrutura branca, 4 chaminés ocres com
    topo negro, 2 mastros com cordame e botes. Recortado à tesoura com bordo branco. Volta RGBA."""
    W1, H1 = 960.0, 440.0
    ss = 3
    im = Image.new("RGBA", (int(W1 * ss), int(H1 * ss)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(p):
        return (p[0] * ss, p[1] * ss)

    def poly(pts, fill, outline=TINTA, lw=5.0):
        d.polygon([S(p) for p in pts], fill=fill + (255,))
        if outline is not None:
            d.line([S(p) for p in pts + [pts[0]]], fill=outline + (255,), width=int(lw * ss), joint="curve")

    def li(p0, p1, fill, w, caps=True):
        d.line([S(p0), S(p1)], fill=fill + (255,), width=int(w * ss))
        if caps:
            for p in (p0, p1):
                d.ellipse([(p[0] - w / 2) * ss, (p[1] - w / 2) * ss, (p[0] + w / 2) * ss, (p[1] + w / 2) * ss],
                          fill=fill + (255,))

    def ci(cx, cy, rad, fill, outline=TINTA, lw=4.0):
        d.ellipse([(cx - rad) * ss, (cy - rad) * ss, (cx + rad) * ss, (cy + rad) * ss], fill=fill + (255,),
                  outline=(outline + (255,)) if outline is not None else None, width=int(lw * ss))

    def rr(x0, y0, x1, y1, rad, fill, outline=TINTA, lw=4.0):
        d.rounded_rectangle([x0 * ss, y0 * ss, x1 * ss, y1 * ss], radius=rad * ss, fill=fill + (255,),
                            outline=(outline + (255,)) if outline is not None else None, width=int(lw * ss))

    # ---- cordame (primeiro, para ficar atrás de mastros e chaminés)
    li((866, 22), (934, 168), (66, 58, 50), 3.0, False)          # mastro de proa → roda da proa
    li((866, 22), (800, 118), (66, 58, 50), 3.0, False)          # mastro de proa → primeira chaminé / deck
    li((134, 36), (78, 196), (66, 58, 50), 3.0, False)           # mastro de popa → popa
    li((134, 36), (236, 118), (66, 58, 50), 3.0, False)
    li((866, 40), (700, 26), (66, 58, 50), 2.6, False)           # antena entre mastros

    # ---- mastros
    li((150, 196), (138, 26), CARBON, 8.0)                       # mastro de popa
    li((852, 168), (864, 14), CARBON, 8.0)                       # mastro de proa
    rr(146, 52, 172, 66, 3, CARBON, TINTA, 3)                    # cesto de vigia (popa)
    rr(860, 60, 886, 74, 3, CARBON, TINTA, 3)                    # cesto de vigia (proa)
    poly([(846, 174), (858, 174), (860, 118), (850, 118)], CARBON, None, 0)

    # ---- chaminés (4, ocres com topo negro, ligeiramente inclinadas para a popa)
    for cx in (345, 460, 575, 690):
        base_l, base_r = cx - 27, cx + 27
        top_l, top_r = cx - 21 - 14, cx + 21 - 14
        poly([(base_l, 122), (base_r, 122), (top_r, 26), (top_l, 26)], OCRE, TINTA, 5.0)
        poly([(top_l, 26), (top_r, 26), (top_r + 2.0, 58), (top_l + 2.0, 58)], CARBON, TINTA, 4.0)
        li((cx - 10, 116), (cx - 10 - 10, 62), (240, 196, 120), 5.0, False)   # brilho

    # ---- superestrutura branca (dois níveis)
    rr(190, 130, 800, 196, 4, CREMA, TINTA, 5.0)
    poly([(560, 130), (560, 112), (748, 112), (760, 130)], CREMA, TINTA, 5.0)     # deck de comando
    rr(752, 148, 842, 196, 4, CREMA, TINTA, 5.0)                                  # ponte de comando
    # janelas da superestrutura (fileiras de janelinhas escuras)
    for yy in (144, 168, 184):
        for x0 in range(206, 790, 26):
            if yy == 144 and 552 < x0 < 756:
                continue
            d.rectangle([x0 * ss, yy * ss, (x0 + 12) * ss, (yy + 7) * ss], fill=CARBON + (255,))
    for x0 in range(764, 832, 20):
        d.rectangle([x0 * ss, 162 * ss, (x0 + 11) * ss, 172 * ss], fill=CARBON + (255,))
    # linha de divisão dos decks
    li((194, 156), (796, 156), TINTA, 3.0, False)
    # ---- botes salva-vidas (5, pendurados nos turcos sobre a superestrutura)
    for bx in (292, 404, 520, 634, 744):
        for dxp in (-13, 13):
            li((bx + dxp, 110), (bx + dxp, 134), CARBON, 3.0, False)
        rr(bx - 22, 130, bx + 22, 146, 8, (252, 248, 236), CARBON, 3.2)
        li((bx - 18, 138), (bx + 18, 138), (190, 176, 150), 2.4, False)

    # ---- casco negro (popa arredondada à esquerda, proa lançada à direita)
    poly([(70, 196), (700, 196), (946, 160), (888, 368), (176, 368), (84, 298)], CASCO, TINTA, 6.0)
    # linha de flutuação mais clara e vigias (portholes)
    li((96, 336), (886, 336), (96, 70, 56), 5.0, False)
    for k, x0 in enumerate(range(200, 850, 40)):
        ci(x0, 226 + 22 * (k % 2), 5.2, (238, 228, 200), None, 0)
    for x0 in range(190, 870, 34):
        d.rectangle([x0 * ss, 264 * ss, (x0 + 16) * ss, 274 * ss], fill=(232, 222, 194, 255))
    # âncora e leme
    li((872, 280), (884, 300), (232, 222, 194), 5.0, False)
    ci(878, 272, 8, (232, 222, 194), None, 0)
    poly([(100, 330), (152, 330), (162, 396), (120, 396)], CASCO, TINTA, 5.0)
    ci(166, 356, 15, ORO, TINTA, 4.0)                            # hélice
    # proa: talhamar
    li((946, 160), (936, 176), TINTA, 6.0, False)

    im = im.resize((int(larg), int(round(larg * H1 / W1))), Image.LANCZOS)
    return PC.recorte(im, borda=borda, envelhece=False, semente=semente)


# ------------------------------------------------------------------ régua de profundidade
def cinta_profundidade(altura=820, semente=33, largura=236):
    """Régua de papel vertical: 0 m no topo, 3.800 m no fundo, com marcas a cada 200 m e rótulos a cada 1.000 m.
    O 3.800 m (fundo do pecio) vai em vermelho, com a seta da descida."""
    W, H = largura, altura
    im = PC.textura_papel(W, H, (250, 243, 226), semente)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 12], fill=ROJO + (255,))
    fh = PC.fonte("IBMPlexMono-Medium.ttf", 21)
    d.text((W / 2, 38), "PROFUNDIDAD", font=fh, fill=INK2 + (255,), anchor="mm")
    y0, y1 = 96, H - 84                       # 0 m e 3.800 m
    esc = (y1 - y0) / 3800.0
    xr = 34
    # linha da régua e seta para baixo
    d.line([(xr, y0), (xr, y1 + 18)], fill=TINTA + (255,), width=6)
    d.polygon([(xr, y1 + 44), (xr - 16, y1 + 14), (xr + 16, y1 + 14)], fill=TINTA + (255,))
    # marcas
    fl = PC.fonte("IBMPlexMono-Medium.ttf", 27)
    fa = PC.fonte("ArchivoBlack-Regular.ttf", 29)
    for m in range(0, 3801, 200):
        y = y0 + m * esc
        if m % 1000 == 0 and m < 3800:
            d.line([(xr, y), (xr + 26, y)], fill=TINTA + (255,), width=5)
            d.text((xr + 38, y), f"{m // 1000}.000", font=fl, fill=TINTA + (255,), anchor="lm")
        else:
            d.line([(xr, y), (xr + 13, y)], fill=INK2 + (220,), width=3)
    # 3.800 m em vermelho
    y38 = y0 + 3800 * esc
    d.line([(xr - 16, y38), (xr + 34, y38)], fill=VERMELHO + (255,), width=7)
    d.text((xr + 42, y38), "3.800 m", font=fa, fill=VERMELHO + (255,), anchor="lm")
    # pequenos flocos de profundidade (pontinhos) para dar textura de carta batimétrica
    rng = np.random.default_rng(semente)
    for _ in range(26):
        x = rng.uniform(xr + 60, W - 22)
        y = rng.uniform(y0 + 30, y1 - 20)
        r = rng.uniform(1.6, 3.2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(150, 140, 120, 90))
    im = PC.rasgar(im, amp=4, passo=16, semente=semente)
    im.info["texto_px"] = 29
    im.info["texto_min"] = 46
    return im


# ------------------------------------------------------------------ iceberg de papel
def iceberg_papel(larg=150, semente=4, borda=6):
    """Iceberg de papel azul-branco (dois picos e facetas) com bordo branco de tesoura, para o mapa."""
    W1, H1 = 360.0, 250.0
    ss = 3
    im = Image.new("RGBA", (int(W1 * ss), int(H1 * ss)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def S(p):
        return (p[0] * ss, p[1] * ss)

    def poly(pts, fill, outline=TINTA, lw=5.0):
        d.polygon([S(p) for p in pts], fill=fill + (255,))
        if outline is not None:
            d.line([S(p) for p in pts + [pts[0]]], fill=outline + (255,), width=int(lw * ss), joint="curve")

    main = [(18, 212), (48, 150), (70, 160), (104, 76), (132, 104), (162, 30), (196, 86), (224, 62), (254, 122),
            (296, 106), (340, 212)]
    poly(main, HIELO, TINTA, 6.0)
    # facetas sombreadas (lado direito de cada pico)
    poly([(162, 30), (196, 86), (224, 62), (254, 122), (296, 106), (340, 212), (196, 212), (176, 120)],
         HIELO_SOMBRA, None, 0)
    # facetas (linhas)
    for pts in ([(162, 30), (176, 120), (196, 212)], [(176, 120), (120, 160), (70, 160)],
                [(224, 62), (236, 140), (254, 212)], [(196, 212), (236, 140), (296, 106)],
                [(104, 76), (122, 140), (96, 212)], [(132, 104), (122, 140), (150, 150)]):
        d.line([S(p) for p in pts], fill=HIELO_LINHA + (255,), width=int(4.2 * ss), joint="curve")
    # linha d'água
    d.line([S((14, 212)), S((346, 212))], fill=TINTA + (255,), width=int(5 * ss))
    im = im.resize((int(larg), int(round(larg * H1 / W1))), Image.LANCZOS)
    return PC.recorte(im, borda=borda, envelhece=False, semente=semente)


# ------------------------------------------------------------------ fichas, selos, botão
def chip_dato(num, label, semente=3, corpo_num=124, corpo_lab=54):
    """Ficha de dado: número grande em tinta + rótulo em monospace, com a barra do marcador SEPARADA (para animar).
    Volta dict: base (RGBA), barras = [(dx, dy, bw, bh, img)], W, H — dx/dy relativos ao centro da ficha."""
    fn = PC.fonte("ArchivoBlack-Regular.ttf", corpo_num)
    fl = PC.fonte("IBMPlexMono-Medium.ttf", corpo_lab)
    wnum, wlab = fn.getlength(num), fl.getlength(label)
    W = int(max(wnum, wlab + 30) + 2 * 48) + 8
    y_num = 22 + corpo_num * 0.60
    y_lab = 22 + corpo_num * 1.02 + corpo_lab * 0.86
    H = int(y_lab + corpo_lab * 0.70 + 26) + 8
    im = PC.textura_papel(W, H, (250, 243, 226), semente)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=ROJO + (255,))
    d.text((W / 2, y_num), num, font=fn, fill=TINTA + (255,), anchor="mm")
    d.rectangle([W / 2 - 34, y_num + corpo_num * 0.50, W / 2 + 34, y_num + corpo_num * 0.50 + 5], fill=ROJO + (255,))
    d.text((W / 2, y_lab), label, font=fl, fill=(58, 46, 38, 255), anchor="mm")
    bw_, bh_ = int(wlab + 30), int(corpo_lab * 0.86)
    bar = barra_marcador(bw_, bh_, semente * 17 + 3, AMARELO, 0.96)
    barras = [((W - wlab) / 2 - 15 - W / 2, y_lab - H / 2 - 1, bw_, bh_, bar)]
    base = PC.rasgar(im, amp=4.5, passo=16, semente=semente)
    base.info["texto_px"] = corpo_lab
    base.info["texto_min"] = 40
    return {"base": base, "barras": barras, "W": W, "H": H, "lab_px": corpo_lab, "num_px": corpo_num}


def selo(linha1, linha2=None, semente=7, corpo1=66, corpo2=40, cor=VERMELHO, dois_lados=True):
    """Selo de borracha retangular (com textura de tinta gasta): linha grande + linha pequena opcional."""
    f1 = PC.fonte("ArchivoBlack-Regular.ttf", corpo1)
    f2 = PC.fonte("IBMPlexMono-Medium.ttf", corpo2) if linha2 else None
    w1 = f1.getlength(linha1)
    w2 = f2.getlength(linha2) if linha2 else 0
    wtxt = max(w1, w2)
    h1 = corpo1 * 1.08
    h2 = (corpo2 * 1.55) if linha2 else 0
    padx, pady = 34, 24
    W, H = int(wtxt + 2 * padx + 28), int(h1 + h2 + 2 * pady + 24)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((12, 12, W - 12, H - 12), radius=16, outline=cor + (255,), width=8)
    d.rounded_rectangle((24, 24, W - 24, H - 24), radius=9, outline=cor + (255,), width=3)
    y = 12 + pady + h1 * 0.46
    d.text((W / 2, y), linha1, font=f1, fill=cor + (255,), anchor="mm")
    if linha2:
        d.text((W / 2, y + h1 * 0.54 + h2 * 0.46), linha2, font=f2, fill=cor + (255,), anchor="mm")
    a = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(semente)
    r1 = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 2.0)
    r1 = (r1 - r1.min()) / (r1.max() - r1.min())
    r2 = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 9.0)
    r2 = (r2 - r2.min()) / (r2.max() - r2.min())
    a[..., 3] *= np.clip((r1 - 0.16) * 2.6, 0, 1) * np.clip(0.55 + r2 * 0.9, 0.55, 1.0) * 0.93
    out = Image.fromarray(a.astype(np.uint8))
    out.info["texto_px"] = corpo1
    out.info["texto_min"] = 46
    return out


def boton_seguir(semente=31, W=840, H=236):
    """Tira final com o botão vermelho SÍGUEME e a assinatura da série."""
    im = PC.textura_papel(W, H, CREME_TIRA, semente)
    d = ImageDraw.Draw(im)
    bw, bh = 400, 96
    x0, y0 = (W - bw) / 2, 26
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=18, fill=VERMELHO + (255,))
    d.rounded_rectangle([x0 + 8, y0 + 8, x0 + bw - 8, y0 + bh - 8], radius=12, outline=(250, 226, 200, 150), width=3)
    d.text((W / 2, y0 + bh / 2 + 2), "SÍGUEME", font=PC.fonte("ArchivoBlack-Regular.ttf", 62),
           fill=(250, 243, 226, 255), anchor="mm")
    d.text((W / 2, y0 + bh + 46), "VIAJES CON RELOJ  ·  EL TIEMPO ES LA TENSIÓN",
           font=PC.fonte("IBMPlexMono-Medium.ttf", 31), fill=INK2 + (255,), anchor="mm")
    im = PC.rasgar(im, amp=5, passo=18, semente=semente)
    im.info["texto_px"] = 62
    im.info["texto_min"] = 46
    return im


# ------------------------------------------------------------------ folha de conferência
def _conferencia():
    PREVIA.mkdir(parents=True, exist_ok=True)
    fundo = (26, 42, 44)
    pecas = [
        ("transatlantico", transatlantico_papel(560)),
        ("reloj_intervalo", reloj_intervalo()),
        ("cinta_profundidad", cinta_profundidade()),
        ("iceberg", iceberg_papel(190)),
        ("reloj_2340", relogio_papel(190, 23, 40, 4)),
        ("reloj_0220", relogio_papel(190, 2, 20, 5)),
        ("chip_botes", chip_dato("1.178", "PLAZAS EN BOTES", 3, 112, 46)["base"]),
        ("chip_abordo", chip_dato("2.200", "PERSONAS A BORDO", 4, 112, 46)["base"]),
        ("chip_km", chip_dato("2.000", "KM HASTA NUEVA YORK", 5, 112, 46)["base"]),
        ("selo_10abr", selo("10 ABR 1912", semente=11, corpo1=62)),
        ("selo_2200", selo("2.200 A BORDO", semente=12, corpo1=66)),
        ("selo_1440", selo("14 ABR · 23:40", semente=13, corpo1=62)),
        ("selo_3800", selo("3.800 M DE FONDO", semente=14, corpo1=58)),
        ("boton", boton_seguir()),
    ]
    ancho = 1900
    x = y = 30
    fila_h = 0
    sh = Image.new("RGB", (ancho, 2200), fundo)
    for nome, im in pecas:
        im = im.convert("RGBA")
        if x + im.width + 30 > ancho and x > 30:
            x = 30
            y += fila_h + 40
            fila_h = 0
        sh.paste(im, (x, y), im)
        ImageDraw.Draw(sh).text((x, y + im.height + 6), nome, fill=(255, 230, 120))
        x += im.width + 30
        fila_h = max(fila_h, im.height + 24)
    sh = sh.crop((0, 0, ancho, min(2200, y + fila_h + 40)))
    sh.save(PREVIA / "_tit_pecas.jpg", quality=88)
    print("folha de conferência:", PREVIA / "_tit_pecas.jpg", sh.size)
    for nome, im in pecas:
        print(f"  {nome:18s} {im.size}")


if __name__ == "__main__":
    _conferencia()
