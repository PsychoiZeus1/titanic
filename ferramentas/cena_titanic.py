"""Titanic — la ruta que se corta (ep. 2 de «Viajes con reloj»), 48 s, 9:16, colagem de papel.

Cena do vídeo feita com o motor de colagem (motor/colagem), o mapa de papel de mapa_titanic.py e as peças de
pecas_titanic.py (transatlântico de papel que sai de Southampton e encolhe no Atlântico, iceberg, relógio 23:40,
régua de profundidade, fichas de dados, selos de borracha, cartões de foto P&B com bordo branco de tesoura, tiras
de papel rasgado com marcador amarelo animável e o botão final SÍGUEME).

Relógio da narração (titanic_jorge.json; os desenhos rodam a 14 qps, 2 quadros de 24 por desenho):
  o marcador entra no PRIMEIRO desenho em que a palavra já está sendo dita: qa(t) = ceil(t*14 - eps) * 24/14,
  e cresce de sx=0 a sx=1 durante a palavra (qb(t) = ceil(t_fim*14 - eps) * 24/14).

Beats (quadros de autoria a 24 qps):
  S1     0– 88   gancho: mapa inteiro aberto, VIAJES CON RELOJ / EL TIEMPO ES LA TENSIÓN; o traço vermelho sai de
                 Southampton, para EM SECO no pecio (82,2 % do percurso programado) e a rota fantasma tracejada
                 segue até Nova York (o «~82 %» que falta no mapa)
  S2    88–170   TITANIC / LA RUTA QUE SE CORTA sobre o traço congelado
  S3   170–344   o barco: RMS TITANIC 1912 + botes (1.178 PLACAS EN BOTES) → 2.200 PERSONAS, selo 2.200 A BORDO
  S4   344–406   EL 10 DE ABRIL DE 1912, selo 10 ABR 1912, cartão do Titanic atracado em Southampton
  S5   406–570   viagem: Southampton → Cherburgo → Queenstown → rumo a Nova York; o barco encolhe no oceano
  S6   570–714   14 ABR · 23:40, relógio de papel 23:40, ICEBERG no pecio, UN ICEBERG / LE CORTÓ LA RUTA
  S7   714–778   ¿ERA SOLO / CULPA DEL HIELO? (capitão Smith + jornal Evening World)
  S8   778–922   Se hundió en menos de tres horas (relógio 23:40 → 02:20), selo 3.800 M DE FONDO, régua e pecio NOAA
  S9   922–1066  plano aberto: A 2.000 KM DE NUEVA YORK (traço fantasma aceso até NY) / ¿CUÁNTO FALTABA PARA LLEGAR?
  S10 1066–1152  plano aberto final: VIAJES CON RELOJ · EL TIEMPO ES LA TENSIÓN + SÍGUEME

Uso (Python do venv-colagem, EDITLABS_MOTOR apontando para motor/colagem e ffmpeg no PATH):
    python ferramentas/cena_titanic.py --quadros 0,24,60,...
    python ferramentas/cena_titanic.py --margens
    python ferramentas/cena_titanic.py --video
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

AQUI = Path(__file__).resolve().parent
PROJ = AQUI.parent
PREVIA = PROJ / "previa"
def _ref_dir():
    """pasta de referências do episódio: primeiro a local (repositório), depois a do canal (árvore de trabalho)"""
    for c in (PROJ / "referencias" / "titanic", PROJ.parent / "referencias" / "titanic"):
        if (c / "_final").is_dir():
            return c
    return PROJ / "referencias" / "titanic"


REF = _ref_dir()
D = REF / "_final"


def _achar_motor():
    cands = []
    if os.environ.get("EDITLABS_MOTOR"):
        cands.append(Path(os.environ["EDITLABS_MOTOR"]))
    for base in [AQUI] + list(AQUI.parents):
        cands += [base / "plugins" / "edit-labs-ai" / "motor" / "colagem", base / "motor" / "colagem"]
    for c in cands:
        if (c / "motor.py").exists():
            return c
    sys.exit("Não achei o motor de colagem: defina EDITLABS_MOTOR=<plugin>/motor/colagem")


sys.path.insert(0, str(_achar_motor()))
sys.path.insert(0, str(AQUI))
import motor as M          # noqa: E402
import pecas as PC         # noqa: E402
import cena as C           # noqa: E402
import mapa_titanic as MAP   # noqa: E402
import pecas_titanic as PS   # noqa: E402

W, H = M.W, M.H
FIM = 1152                                  # 48,0 s a 24 qps (voz termina em 43,69 s; ~4,3 s de fecho)
WC = MAP.WC                                 # centro da folha no mundo (2200, 2450)
INK2 = PS.INK2
VERMELHO = PS.VERMELHO
MAXW = 900                                  # largura máxima das tiras na tela (margem segura 80..1000)

# =====================================================================================================================
# relógio: palavras da narração e o passo dos desenhos (14 qps)
# =====================================================================================================================
_PAL = [None] + json.loads((PROJ / "narracion" / "titanic_jorge.json").read_text(encoding="utf-8"))["palavras"]
PASSO = 24.0 / 14.0                          # 1 desenho = 24/14 quadros de autoria


def tt(i):
    return _PAL[i]["t"]


def dd(i):
    return _PAL[i]["d"]


def tf(i):
    """fim da palavra i (t + d)"""
    return _PAL[i]["t"] + _PAL[i]["d"]


def _grade(t):
    return int(math.ceil(t * 14.0 - 1e-6)) * PASSO


def qa(t):
    """quadro (float, na grade de 14 qps) do primeiro desenho em que a palavra já está sendo dita"""
    return _grade(t)


def qb(t_fim):
    """quadro (float) em que o marcador termina de crescer (fim da palavra)"""
    return _grade(t_fim)


# índices das palavras (1-based, na ordem de titanic_jorge.json)
I_VIAJES, I_RELOJ1 = 1, 3
I_TIEMPO, I_TENSION = 5, 8
I_TITANIC, I_RUTA, I_CORTA = 9, 11, 14
I_BARCO, I_MAS, I_GRANDE, I_MUNDO = 16, 17, 18, 20
I_LLEVABA, I_BOTES, I_MITAD = 21, 22, 25
I_2200 = 28
I_10ABRIL, I_1912 = 30, 32
I_TITANIC2, I_SALIO, I_SOTON = 34, 35, 37
I_TOCO, I_CHERB, I_QUEEN = 38, 39, 41
I_RUMBO, I_NUEVA, I_YORK = 44, 46, 47
I_14ABRIL, I_2340 = 49, 51
I_ICEBERG, I_CORTO, I_RUTA2 = 53, 55, 57
I_ERA, I_SOLO, I_CULPA, I_HIELO = 58, 59, 60, 62
I_HUNDIO, I_MENOS, I_TRES, I_HORAS = 64, 66, 68, 69
I_3800, I_FONDO = 71, 73
I_2000, I_NUEVA2, I_YORK2, I_CUANTO, I_FALTABA, I_PARA, I_LLEGAR = 75, 77, 78, 79, 80, 81, 82

# cortes entre planos (quadros de autoria a 24 qps)
Q_T1 = 88      # 3,667 s  gancho → Titanic (flash)
Q_T2 = 170     # 7,083 s  Titanic → o barco (rasgo de papel)
Q_T3 = 344     # 14,333 s o barco → 10 de abril (flash)
Q_T4 = 406     # 16,917 s 10 de abril → viagem (flash)
Q_T5 = 570     # 23,750 s viagem → 14 de abril (empurra para cima)
Q_T6 = 714     # 29,750 s 14 de abril → culpa do hielo (íris)
Q_T7 = 778     # 32,417 s culpa do hielo → naufrágio (empurra para a esquerda)
Q_T8 = 922     # 38,417 s naufrágio → o que faltava (flash)
Q_T9 = 1066    # 44,417 s o que faltava → plano aberto final (recua)

# =====================================================================================================================
# a viagem do barco: Southampton → Cherburgo → Queenstown → pecio (a voz manda nas paradas)
# =====================================================================================================================
_ROTA = MAP.rota_amostrada()
S_C = float(_ROTA["s_nomes"]["cherburgo"])
S_Q = float(_ROTA["s_nomes"]["queenstown"])
S_P = float(_ROTA["s_nomes"]["pecio"])
S_TOT = float(_ROTA["total"])
PECIO = MAP.cidade_world("pecio")
NY = MAP.cidade_world("nueva_york")

T_INI = qa(tt(I_SALIO))          # 423,43: o Titanic sai de Southampton quando a voz diz «salió»
Q_CHERB = qa(tt(I_CHERB))        # 469,71: chega a Cherburgo
Q_CHERB_SAI = 479.0              # parte de Cherburgo
Q_QUEEN = qa(tt(I_QUEEN))        # 486,86: chega a Queenstown
Q_QUEEN_SAI = qb(tf(I_QUEEN))    # 504,00: parte de Queenstown
Q_PECIO = qa(tt(I_CORTO))        # 670,29: o traço para EM SECO no pecio («cortó»)
Q_HUNDIO = qa(tt(I_HUNDIO))      # 785,14: o barco afunda

_CH_S = [(T_INI, 0.0, "io"), (Q_CHERB, S_C, "segura"), (Q_CHERB_SAI, S_C, "io"),
         (Q_QUEEN, S_Q, "segura"), (Q_QUEEN_SAI, S_Q, "io"),
         (Q_PECIO, S_P, "segura"), (FIM, S_P, "segura")]


def s_rota(f):
    return float(M.valor(_CH_S, float(f), 0.0))


def pos_barco(f):
    x, y, ang = MAP.pos_rota(s_rota(f))
    return float(x), float(y), float(ang)


def barco_k(f):
    """(x, y, ang, op) do barco no quadro f: segue a rota; em «Se hundió» aderna, desce e some no papel do mar."""
    x, y, ang = pos_barco(f)
    op = 1.0
    if f > Q_HUNDIO:
        u = min(1.0, (f - Q_HUNDIO) / 26.0)
        y += 48.0 * M.curva("out", u)
        x += 7.0 * M.curva("out", u)
        ang += 30.0 * M.curva("io", min(1.0, (f - Q_HUNDIO) / 18.0))
        op = 1.0 - u
    return x, y, ang, op


# =====================================================================================================================
# câmera e utilidades de chaves
# =====================================================================================================================
def k(*pares):
    return [tuple(x) for x in pares]


def plan(z, alvo, tela=(540, 960)):
    """chaves da câmera para pôr o ponto do mundo 'alvo' no ponto 'tela' com zoom z"""
    return (z, alvo[0] - (tela[0] - W / 2) / z, alvo[1] - (tela[1] - H / 2) / z)


def chaves_cai(q0, x, y, rot=0.0, de_y=-150, esc=1.0, op_sai=None):
    """cai do alto e pousa; op_sai=(q_a, q_b) opcional para sumir no fim"""
    op = [(q0, 0.0, "lin"), (q0 + 2, 1.0, "segura")]
    if op_sai:
        op += [(op_sai[0], 1.0, "lin"), (op_sai[1], 0.0, "segura")]
    return {"x": k((q0, x, "segura")), "y": k((q0, y + de_y, "out"), (q0 + 6, y, "segura")),
            "s": [(q0 + a, v * esc, c) for a, v, c in C.POP],
            "rot": k((q0, rot - 7, "out"), (q0 + 8, rot, "segura")), "op": op}


def _copia(ch):
    return {kk: [tuple(v) for v in vv] for kk, vv in ch.items()}


def capa(nome, img, chaves, mundo=False, sombra=(9, 20, 0.28), boil="obj", ancora=None, ini=0, fim=FIM):
    return M.Camada(nome, img, ini, fim, ancora=ancora, chaves=chaves, mundo=mundo, boil=boil, sombra=sombra)


def _op_com_saida(q0, op_sai, fim):
    op = [(q0, 1.0, "segura")]
    if op_sai and q0 < op_sai[0]:
        op += [(op_sai[0], 1.0, "lin"), (op_sai[1], 0.0, "segura")]
    return op


# =====================================================================================================================
# recursos do mundo (cacheados em previa/)
# =====================================================================================================================
def _fundo_world():
    p = PREVIA / "_tit_fundo.png"
    if p.exists():
        return Image.open(p).convert("RGB")
    PREVIA.mkdir(parents=True, exist_ok=True)
    im = MAP.construir_fundo()
    im.save(p)
    return im


def _mapa_world():
    p = PREVIA / "_tit_mapa_world.png"
    if p.exists():
        return Image.open(p).convert("RGBA")
    c = MAP.gerar_cache()
    m = MAP.montar_mapa_world(c)
    m.save(p)
    return m


# =====================================================================================================================
# tiras de papel com marcador (texto e barras separados, barras por trás do texto)
# =====================================================================================================================
def _ajusta_corpo(partes, corpo, max_w, pad=(30, 20), sobra=26):
    c = int(round(corpo))

    def larg(c_):
        fo = PC.fonte("ArchivoBlack-Regular.ttf", int(round(c_)))
        return int(math.ceil(sum(fo.getlength(p[0]) for p in partes) + 2 * pad[0] + sobra))

    while max_w is not None and c > 34 and larg(c) > max_w:
        c -= 1
    return c


def tiras(nome, partes, corpo, x, y, ini, fim=FIM, rot=0.0, mundo=False, max_w=MAXW, semente=5, de_y=-150,
          sombra=(9, 20, 0.28), barras_t=None, pad=(30, 20), op_sai=None, esc=1.0, ev=None):
    """Tira de papel rasgado com texto; cada trecho marcado ganha uma barra de marcador POR TRÁS do texto.
    barras_t = {índice_da_parte: (t0, t1)}: a barra começa em qa(t0) (primeiro desenho em que a palavra é dita) e
    cresce de sx=0 a sx=1 até qb(t1)."""
    bts = barras_t or {}
    corpo = _ajusta_corpo(partes, corpo, max_w, pad)
    tp = PS.tira_partes(partes, corpo, semente, pad=pad)
    Wt, Ht = tp["W"], tp["H"]
    base = chaves_cai(ini, x, y, rot, de_y, esc, op_sai)
    out = [capa(nome, tp["strip"], _copia(base), mundo, sombra, "paper", ini=ini, fim=fim)]
    rad = math.radians(rot)
    for dx, dy, bw, bh, bar, idx, txt in tp["barras"]:
        if idx in bts and bts[idx] is not None:
            t0, t1 = bts[idx]
            q0 = max(ini + 6.0, qa(t0))
            q1 = max(q0 + 2.0, qb(t1))
            bx = x + esc * (math.cos(rad) * dx - math.sin(rad) * dy)
            by = y + esc * (math.sin(rad) * dx + math.cos(rad) * dy)
            ch = {"x": k((q0, bx, "segura")), "y": k((q0, by, "segura")), "rot": k((q0, rot, "segura")),
                  "s": k((q0, esc, "segura")), "sx": k((q0, 0.0, "lin"), (q1, 1.0, "out")),
                  "op": _op_com_saida(q0, op_sai, fim)}
            out.append(M.Camada(f"{nome}_hl{idx}", bar, q0, fim, ancora=(0, bh / 2), chaves=ch, mundo=mundo,
                                boil="paper", sombra=(3, 6, 0.16)))
            if ev:
                ev(q0, "marcador", f"{nome}:{txt}", q1=q1)
        else:                                   # barra fixa: vai colada na tira e cai junto
            full = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
            full.alpha_composite(bar, (int(Wt / 2 + dx), int(Ht / 2 + dy - bh / 2)))
            out.append(capa(f"{nome}_hl{idx}", full, _copia(base), mundo, (3, 6, 0.16), None, ini=ini, fim=fim))
    out.append(capa(nome + "_txt", tp["texto"], _copia(base), mundo, None, "type", ini=ini, fim=fim))
    return out


def bloque(nome, lineas, corpo, x, y, ini, fim=FIM, rot=0.0, mundo=False, max_w=MAXW, semente=5, pad=(28, 20),
           de_y=-150, sombra=(9, 20, 0.28), barras_t=None, op_sai=None, esc=1.0, ev=None, entre=1.14):
    """Tira de papel rasgado com mais de uma linha centralizada; barras_t = {(linha, parte): (t0, t1)}."""
    bts = barras_t or {}
    c = int(round(corpo))

    def ancho(c_):
        fo = PC.fonte("ArchivoBlack-Regular.ttf", int(round(c_)))
        return int(math.ceil(max(sum(fo.getlength(p[0]) for p in ln) for ln in lineas)) + 2 * pad[0] + 8)

    while max_w is not None and c > 34 and ancho(c) > max_w:
        c -= 1
    tb = PS.tira_bloques(lineas, corpo=c, semente=semente, pad=pad, entre=entre)
    Wt, Ht = tb["W"], tb["H"]
    base = chaves_cai(ini, x, y, rot, de_y, esc, op_sai)
    out = [capa(nome, tb["strip"], _copia(base), mundo, sombra, "paper", ini=ini, fim=fim)]
    rad = math.radians(rot)
    for dx, dy, bw, bh, bar, key, txt in tb["barras"]:
        if key in bts and bts[key] is not None:
            t0, t1 = bts[key]
            q0 = max(ini + 6.0, qa(t0))
            q1 = max(q0 + 2.0, qb(t1))
            bx = x + esc * (math.cos(rad) * dx - math.sin(rad) * dy)
            by = y + esc * (math.sin(rad) * dx + math.cos(rad) * dy)
            ch = {"x": k((q0, bx, "segura")), "y": k((q0, by, "segura")), "rot": k((q0, rot, "segura")),
                  "s": k((q0, esc, "segura")), "sx": k((q0, 0.0, "lin"), (q1, 1.0, "out")),
                  "op": _op_com_saida(q0, op_sai, fim)}
            out.append(M.Camada(f"{nome}_hl{key[0]}_{key[1]}", bar, q0, fim, ancora=(0, bh / 2), chaves=ch,
                                mundo=mundo, boil="paper", sombra=(3, 6, 0.16)))
            if ev:
                ev(q0, "marcador", f"{nome}:{txt}", q1=q1)
        else:
            full = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
            full.alpha_composite(bar, (int(Wt / 2 + dx), int(Ht / 2 + dy - bh / 2)))
            out.append(capa(f"{nome}_hl{key[0]}_{key[1]}", full, _copia(base), mundo, (3, 6, 0.16), None,
                            ini=ini, fim=fim))
    out.append(capa(nome + "_txt", tb["texto"], _copia(base), mundo, None, "type", ini=ini, fim=fim))
    return out


def tira_simples(nome, img, x, y, ini, fim=FIM, rot=0.0, mundo=False, de_y=-150, sombra=(9, 20, 0.28),
                 op_sai=None, esc=1.0):
    return capa(nome, img, chaves_cai(ini, x, y, rot, de_y, esc, op_sai), mundo, sombra, "paper", ini=ini, fim=fim)


def caida_portada(img, nome, q0, x, y, rot, mundo, ancora=None, sombra=(9, 20, 0.28), boil="obj", fim=FIM,
                  esc=1.0, de_y=-170, op_sai=None):
    return capa(nome, img, chaves_cai(q0, x, y, rot, de_y, esc, op_sai), mundo, sombra, boil, ancora=ancora,
                ini=q0, fim=fim)


def carimbo_cena(nome, img, q0, x, y, rot, fim=FIM, esc=1.0, fade=None):
    """carimbo de borracha (C.carimbo) com fade opcional no fim."""
    L = C.carimbo(nome, img, q0, x, y, rot, fim=fim, mundo=False, esc=esc)
    if fade:
        L.chaves["op"] = k((q0, 0.0, "lin"), (q0 + 2, 1.0, "segura"), (fade[0], 1.0, "lin"), (fade[1], 0.0, "segura"))
    return L


def chip_con_barra(nome, label, chip, x, y, ini, fim, rot, esc, t0, t1, op_sai=None, ev=None):
    """Ficha de dado com a barra do marcador animada por trás do rótulo (o rótulo é redesenhado por cima)."""
    base, Wc, Hc = chip["base"], chip["W"], chip["H"]
    lab_px = chip.get("lab_px", 46)
    ch = chaves_cai(ini, x, y, rot, de_y=-140, esc=esc, op_sai=op_sai)
    out = [capa(nome, base, _copia(ch), False, (9, 20, 0.28), "paper", ini=ini, fim=fim)]
    rad = math.radians(rot)
    for dx, dy, bw, bh, img in chip["barras"]:
        q0 = max(ini + 6.0, qa(t0))
        q1 = max(q0 + 2.0, qb(t1))
        bx = x + esc * (math.cos(rad) * dx - math.sin(rad) * dy)
        by = y + esc * (math.sin(rad) * dx + math.cos(rad) * dy)
        chb = {"x": k((q0, bx, "segura")), "y": k((q0, by, "segura")), "rot": k((q0, rot, "segura")),
               "s": k((q0, esc, "segura")), "sx": k((q0, 0.0, "lin"), (q1, 1.0, "out")),
               "op": _op_com_saida(q0, op_sai, fim)}
        out.append(M.Camada(nome + "_hl", img, q0, fim, ancora=(0, bh / 2), chaves=chb, mundo=False, boil="paper",
                            sombra=(3, 6, 0.16)))
        # rótulo redesenhado por cima da barra (a barra fica atrás da tinta do texto)
        txt = PS.texto_transp(label, lab_px, "IBMPlexMono-Medium.ttf", INK2, pad=6)
        cdx = dx + bw / 2.0
        cdy = dy + 1.0
        cx = x + esc * (math.cos(rad) * cdx - math.sin(rad) * cdy)
        cy = y + esc * (math.sin(rad) * cdx + math.cos(rad) * cdy)
        cht = {"x": k((q0, cx, "segura")), "y": k((q0, cy, "segura")), "rot": k((q0, rot, "segura")),
               "s": k((q0, esc, "segura")), "op": _op_com_saida(q0, op_sai, fim)}
        out.append(M.Camada(nome + "_lab", txt, q0, fim, chaves=cht, mundo=False, boil=None, sombra=None))
        if ev:
            ev(q0, "marcador", f"{nome}:{label}", q1=q1)
    return out


# =====================================================================================================================
# a cena
# =====================================================================================================================
def construir():
    cam = C.Camera()
    EV = []

    def ev_(q, cls, nome, **kw):
        d = {"q": round(float(q), 3), "t": round(float(q) / 24.0, 3), "cls": cls, "nome": nome}
        d.update(kw)
        EV.append(d)

    # ---------------------------------------------------------------- câmera por planos
    # S1 gancho: mapa inteiro aberto (Southampton em cima, pecio e Nova York embaixo)
    cam.plano(0, plan(0.440, WC, (540, 1118)), "out")
    cam.plano(88, plan(0.453, WC, (540, 1113)), "lin")
    # S2 Titanic: aproxima devagar; o traço congelado fica atrás
    cam.plano(90, plan(0.515, (2160, 1440), (540, 1000)), "out")
    cam.plano(170, plan(0.545, (2150, 1500), (540, 1005)), "lin")
    # S3 o barco: chega perto do Reino Unido / França; a folha sobe para o meio da tela
    cam.plano(176, plan(0.600, (2250, 1740), (540, 1080)), "out")
    cam.plano(344, plan(0.640, (2250, 1900), (540, 1120)), "lin")
    # S4 10 de abril: Southampton no centro, o casco na estera escura em cima
    cam.plano(350, plan(0.860, (2046, 1180.6), (540, 760)), "out")
    cam.plano(406, plan(0.900, (2050, 1190), (540, 770)), "lin")
    # S5 viagem: câmera colada na proa do barco (proa sempre em (640, 1052))
    for f in range(410, 571, 2):
        x, y, _ = pos_barco(f)
        z = 0.640 + (0.700 - 0.640) * (f - 406) / (570.0 - 406.0)
        cam.plano(f, plan(z, (x, y), (640, 1052)), "lin")
    # S6 14 de abril: continua seguindo o barco até o pecio e assenta
    for f in range(572, 671, 2):
        x, y, _ = barco_k(f)[:3]
        z = 0.700 + (0.880 - 0.700) * (f - 570) / (Q_PECIO - 570.0)
        cam.plano(f, plan(z, (x, y), (640, 1052)), "lin")
    cam.plano(680, plan(0.900, PECIO, (610, 1044)), "lin")
    cam.plano(714, plan(0.930, PECIO, (600, 1040)), "lin")
    # S7 culpa do hielo: aproxima no pecio (cartões na frente)
    cam.plano(722, plan(0.940, PECIO, (570, 1035)), "lin")
    cam.plano(778, plan(0.980, PECIO, (548, 1028)), "lin")
    # S8 naufrágio: pecio no centro-baixo (o rótulo PECIO fica à esquerda); régua à direita, cartões à esquerda
    cam.plano(786, plan(0.860, PECIO, (660, 1080)), "out")
    cam.plano(922, plan(0.900, PECIO, (660, 1080)), "lin")
    # S9 o que faltava: plano aberto do mapa inteiro
    cam.plano(928, plan(0.356, WC, (540, 952)), "out")
    cam.plano(1066, plan(0.362, WC, (540, 948)), "lin")
    # S10 plano aberto final
    cam.plano(1074, plan(0.356, WC, (540, 952)), "out")
    cam.plano(1152, plan(0.362, WC, (540, 948)), "lin")

    trans = [
        M.Transicao(Q_T1, Q_T1 + 6, "flash", semente=3),
        M.Transicao(Q_T2, Q_T2 + 6, "rasgo", semente=4),
        M.Transicao(Q_T3, Q_T3 + 6, "flash", semente=5),
        M.Transicao(Q_T4, Q_T4 + 6, "flash", semente=6),
        M.Transicao(Q_T5, Q_T5 + 8, "empurra", direcao=(0, -1)),
        M.Transicao(Q_T6, Q_T6 + 8, "iris", centro=(540, 900), semente=8),
        M.Transicao(Q_T7, Q_T7 + 8, "empurra", direcao=(-1, 0)),
        M.Transicao(Q_T8, Q_T8 + 8, "flash", semente=10),
        M.Transicao(Q_T9, Q_T9 + 8, "recua"),
    ]

    world, screen = [], []

    # ======================================================================================= MUNDO
    world.append(capa("MAPA", _mapa_world(), {"x": k((0, WC[0], "segura")), "y": k((0, WC[1], "segura"))},
                      True, (18, 38, 0.34), "paper"))

    # ---- S1: o traço vermelho que sai de Southampton e para EM SECO no pecio (82,2 % de q4→q94 = 90 q)
    pts_soton_pecio = MAP.ruta_trecho(0.0, S_P, 4.0)
    tr_s1 = C.Traco("TRAZO_S1", pts_soton_pecio, 4, 78, espessura=22, cor=PC.VERMELHO, curva="in", op=0.92,
                    tremor=1.4, fim=Q_T4, semente=21)
    world.append(tr_s1.camada)
    ev_(4, "traco", "TRAZO_S1", q1=78)
    world.append(C.rajada("CORTE_S1", PECIO[0], PECIO[1], 78, raio=170, n=12, cor=(250, 244, 230), mundo=True,
                          dur=8, espessura=10, semente=71, fim=86))
    ev_(78, "corte", "TRAZO_S1")

    # ---- rota fantasma (pecio → Nova York) tracejada: aparece em S1 e fica até o fim
    tr_fant = C.Traco("ROTA_FANTASMA", MAP.rota_restante(4.0), 80, 104, espessura=13, cor=PC.VERMELHO, curva="lin",
                      tracejado=(26, 20), op=0.72, tremor=1.0, fim=FIM, semente=31)
    world.append(tr_fant.camada)
    ev_(80, "traco", "ROTA_FANTASMA", q1=104)

    # ---- S5: o traço vermelho único Southampton → pecio com pausas em Cherburgo e Queenstown (trim multi-tramo)
    tr_rota = C.Traco("TRAZO_ROTA", pts_soton_pecio, T_INI, Q_PECIO, espessura=20, cor=PC.VERMELHO, curva="io",
                      op=0.92, tremor=1.4, fim=FIM, semente=23)
    tr_rota.camada.chaves["trim"] = [(float(q), float(s / S_P), c) for q, s, c in _CH_S]
    world.append(tr_rota.camada)
    ev_(T_INI, "traco", "TRAZO_ROTA", q1=Q_PECIO, pausas=[Q_CHERB, Q_QUEEN, Q_CHERB_SAI, Q_QUEEN_SAI])

    # ---- S6: rajada curta no pecio quando o traço se corta em «cortó»
    world.append(C.rajada("CORTE_PECIO", PECIO[0], PECIO[1], Q_PECIO, raio=150, n=12, cor=(250, 244, 228),
                          mundo=True, dur=8, espessura=9, semente=73, fim=Q_PECIO + 8))
    ev_(Q_PECIO, "corte", "TRAZO_ROTA")

    # ---- o TRANSATLÂNTICO (personagem): aparece em Southampton em S5, encolhe no oceano, para no pecio e afunda
    ship = PS.transatlantico_papel(520, semente=3, borda=9)
    anc_ship = (ship.width * 0.935, ship.height * 0.45)
    xs, ys, rots, ops = [], [], [], []
    for f in range(406, FIM + 1, 2):
        x, y, ang, op = barco_k(f)
        xs.append((f, x, "lin"))
        ys.append((f, y, "lin"))
        rots.append((f, ang, "lin"))
        ops.append((f, op, "lin"))
    ch_barco = {"x": xs, "y": ys, "rot": rots, "op": ops,
                "s": k((406, 0.72, "segura"), (T_INI - 6, 0.72, "io"), (T_INI + 2, 0.80, "out"),
                       (T_INI + 10, 0.72, "lin"), (Q_QUEEN_SAI, 0.56, "io"), (Q_PECIO, 0.20, "segura"),
                       (Q_HUNDIO, 0.20, "lin"), (Q_HUNDIO + 26, 0.15, "segura"))}
    world.append(M.Camada("BARCO", ship, 406, FIM, ancora=anc_ship, chaves=ch_barco, mundo=True, boil="paper",
                          sombra=(9, 14, 0.34)))
    ev_(408, "partida", "BARCO_INICIO")
    ev_(T_INI, "partida", "BARCO")
    ev_(Q_CHERB, "escala", "CHERBURGO")
    ev_(Q_CHERB_SAI, "partida", "BARCO_CHERBURGO")
    ev_(Q_QUEEN, "escala", "QUEENSTOWN")
    ev_(Q_QUEEN_SAI, "partida", "BARCO_QUEENSTOWN")
    ev_(Q_PECIO, "chegada", "BARCO_PECIO")
    ev_(Q_HUNDIO, "afundar", "BARCO")

    # ---- S6: o iceberg de papel no pecio (marcado em «iceberg», q654,9)
    ice = PS.iceberg_papel(larg=220, semente=4, borda=6)
    world.append(caida_portada(ice, "ICEBERG_PAPEL", qa(tt(I_ICEBERG)), 2506, 2886, 0.0, True,
                               sombra=(8, 14, 0.32), boil="paper", fim=FIM, esc=1.0, de_y=-60))
    ev_(qa(tt(I_ICEBERG)), "iceberg", "ICEBERG_PAPEL")

    # ---- S9: a rota que faltava acesa (traço sólido brilhante + seta em Nova York)
    tr_recalc = C.Traco("ROTA_RECALQUE", MAP.rota_restante(4.0), 930, 1004, espessura=32, cor=(196, 56, 44),
                        curva="io", seta=True, tam_seta=70, op=0.96, tremor=1.2, fim=FIM, semente=37)
    world.append(tr_recalc.camada)
    ev_(930, "traco", "ROTA_RECALQUE", q1=1004)

    # ======================================================================================= TELA
    screen.append(C.vinheta(FIM))

    # ---- noite (S5→S6): o filme escurece quando o Titanic entra na noite de 14 de abril (fica até o fim)
    noite = Image.new("RGBA", (W, H), (14, 24, 44, 255))
    screen.append(capa("NOCHE", noite, {"op": k((552, 0.0, "lin"), (586, 0.36, "segura"))}, False, None, None,
                       ini=548, fim=FIM))

    # ---------------------------------------------------------------- S1 gancho 0–3,67 s
    for L in tiras("TITULO_1", [("VIAJES", True), (" CON ", False), ("RELOJ", True)], corpo=82, x=540, y=318, ini=-4,
                   fim=Q_T1, rot=-1.3, max_w=MAXW, semente=11, de_y=-160,
                   barras_t={0: (tt(I_VIAJES), tf(I_VIAJES)), 2: (tt(I_RELOJ1), tf(I_RELOJ1))}, ev=ev_):
        screen.append(L)
    ev_(2, "pouso", "TITULO_1")
    for L in tiras("TITULO_2", [("EL ", False), ("TIEMPO", True), (" ES LA ", False), ("TENSIÓN", True)], corpo=66,
                   x=540, y=432, ini=34, fim=Q_T1, rot=1.0, max_w=MAXW, semente=12, de_y=-150,
                   barras_t={1: (tt(I_TIEMPO), tf(I_TIEMPO)), 3: (tt(I_TENSION), tf(I_TENSION))}, ev=ev_):
        screen.append(L)
    ev_(40, "pouso", "TITULO_2")

    # ---------------------------------------------------------------- S2 Titanic 3,67–7,08 s
    for L in tiras("TITANIC", [("TITANIC", True)], corpo=140, x=540, y=300, ini=86, fim=Q_T2, rot=-1.2,
                   max_w=MAXW, semente=14, de_y=-170, barras_t={0: (tt(I_TITANIC), tf(I_TITANIC))}, ev=ev_):
        screen.append(L)
    ev_(92, "pouso", "TITANIC")
    for L in tiras("SUBTITULO", [("LA ", False), ("RUTA", True), (" QUE SE ", False), ("CORTA", True)], corpo=66,
                   x=540, y=470, ini=98, fim=Q_T2, rot=1.0, max_w=MAXW, semente=15, de_y=-150,
                   barras_t={1: (tt(I_RUTA), tf(I_RUTA)), 3: (tt(I_CORTA), tf(I_CORTA))}, ev=ev_):
        screen.append(L)
    ev_(104, "pouso", "SUBTITULO")

    # ---------------------------------------------------------------- S3 o barco 7,08–14,33 s
    # grupo A: EL BARCO MÁS / GRANDE DEL MUNDO
    for L in bloque("TIRA_BARCO", [[("EL ", False), ("BARCO", True), (" MÁS", True)],
                                   [("GRANDE", True), (" DEL ", False), ("MUNDO", True)]], corpo=78, x=540, y=340,
                    ini=172, fim=Q_T3, rot=-1.0, max_w=MAXW, semente=21, de_y=-160, op_sai=(216, 222),
                    barras_t={(0, 1): (tt(I_BARCO), tf(I_BARCO)), (0, 2): (tt(I_MAS), tf(I_MAS)),
                              (1, 0): (tt(I_GRANDE), tf(I_GRANDE)), (1, 2): (tt(I_MUNDO), tf(I_MUNDO))}, ev=ev_):
        screen.append(L)
    ev_(178, "pouso", "TIRA_BARCO")
    card_reboque = PS.tarjeta_foto(D / "soton_reboque_1912.jpg", 340, 168, foco=(0.5, 0.52), l1="RMS TITANIC",
                                   l2="1912 · SOUTHAMPTON", cap_px=44, cap2_px=25, semente=31, fita=True, forca=1.14)
    screen.append(caida_portada(card_reboque, "CARTA_REBOQUE", 180, 295, 850, -2.8, False, sombra=(10, 22, 0.32),
                                fim=Q_T3))
    ev_(186, "pouso", "CARTA_REBOQUE")
    card_botes = PS.tarjeta_foto(D / "titanic_botes_1912.jpg", 330, 228, foco=(0.5, 0.48),
                                 l2="BOTES SALVAVIDAS · 1912", cap2_px=25, semente=32, fita=True, forca=1.16)
    screen.append(caida_portada(card_botes, "CARTA_BOTES", 186, 795, 850, 2.6, False, sombra=(10, 22, 0.32),
                                fim=Q_T3))
    ev_(192, "pouso", "CARTA_BOTES")
    # grupo A2 (q218): LLEVABA BOTES / PARA LA MITAD + ficha 1.178 PLAZAS EN BOTES
    for L in bloque("TIRA_BOTES", [[("LLEVABA", True), (" BOTES", True)],
                                   [("PARA LA ", False), ("MITAD", True)]], corpo=84, x=540, y=350, ini=218,
                    fim=Q_T3, rot=1.0, max_w=MAXW, semente=22, de_y=-160, op_sai=(256, 262),
                    barras_t={(0, 0): (tt(I_LLEVABA), tf(I_LLEVABA)), (0, 1): (tt(I_BOTES), tf(I_BOTES)),
                              (1, 1): (tt(I_MITAD), tf(I_MITAD))}, ev=ev_):
        screen.append(L)
    ev_(224, "pouso", "TIRA_BOTES")
    chip_botes = PS.chip_dato("1.178", "PLAZAS EN BOTES", semente=3, corpo_num=112, corpo_lab=46)
    for L in chip_con_barra("CHIP_BOTES", "PLAZAS EN BOTES", chip_botes, 540, 566, 222, Q_T3, -1.8, 0.68,
                            tt(I_MITAD), tf(I_MITAD), ev=ev_):
        screen.append(L)
    ev_(228, "pouso", "CHIP_BOTES")
    # grupo B (q260): 2.200 PERSONAS + selo 2.200 A BORDO
    for L in bloque("TIRA_2200", [[("2.200", True), (" PERSONAS", True)]], corpo=88, x=540, y=352, ini=260,
                    fim=Q_T3, rot=-1.2, max_w=MAXW, semente=23, de_y=-160,
                    barras_t={(0, 0): (tt(I_2200), tf(I_2200)), (0, 1): (tt(I_2200), tf(I_2200))}, ev=ev_):
        screen.append(L)
    ev_(266, "pouso", "TIRA_2200")
    selo_2200 = PS.selo("2.200 A BORDO", semente=12, corpo1=66)
    screen.append(carimbo_cena("SELO_2200", selo_2200, 268, 540, 1112, -3.5, fim=Q_T3, esc=0.92))
    ev_(272, "carimbo", "SELO_2200")

    # ---------------------------------------------------------------- S4 10 de abril de 1912 14,33–16,92 s
    for L in tiras("TIRA_FECHA", [("EL ", False), ("10 DE ABRIL", True), (" DE ", False), ("1912", True)], corpo=62,
                   x=540, y=330, ini=345, fim=Q_T4, rot=-1.2, max_w=MAXW, semente=24, de_y=-160,
                   barras_t={1: (tt(I_10ABRIL), tf(I_10ABRIL)), 3: (tt(I_1912), tf(I_1912))}, ev=ev_):
        screen.append(L)
    ev_(351, "pouso", "TIRA_FECHA")
    selo_10abr = PS.selo("10 ABR 1912", semente=11, corpo1=62)
    screen.append(carimbo_cena("SELO_10ABR", selo_10abr, qa(tt(I_10ABRIL)), 540, 478, -4.2, fim=Q_T4, esc=0.92,
                               fade=(398, 405)))
    ev_(qa(tt(I_10ABRIL)) + 2, "carimbo", "SELO_10ABR")
    card_doca = PS.tarjeta_foto(D / "soton_doca_1912.png", 600, 450, foco=(0.5, 0.55),
                                l2="SOUTHAMPTON · 10 DE ABRIL DE 1912", cap2_px=28, semente=33, fita=True, forca=1.14)
    screen.append(caida_portada(card_doca, "CARTA_DOCA", 352, 540, 1115, -1.6, False, sombra=(11, 24, 0.34),
                                fim=Q_T4, de_y=-180))
    ev_(358, "pouso", "CARTA_DOCA")

    # ---------------------------------------------------------------- S5 a viagem 16,92–23,75 s
    card_perfil = PS.tarjeta_foto(D / "soton_perfil_1912.jpg", 300, 252, foco=(0.5, 0.5),
                                  l2="SOUTHAMPTON · 10 DE ABRIL DE 1912", cap2_px=22, semente=34, fita=True, forca=1.14)
    screen.append(caida_portada(card_perfil, "CARTA_PERFIL", 410, 270, 770, -2.8, False, sombra=(11, 24, 0.34),
                                fim=Q_T5, op_sai=(443, 451)))
    ev_(416, "pouso", "CARTA_PERFIL")
    card_saindo = PS.tarjeta_foto(D / "soton_saindo_1912.jpg", 300, 200, foco=(0.5, 0.5),
                                  l2="TITANIC SALIENDO · 10 ABR 1912", cap2_px=22, semente=35, fita=True, forca=1.14)
    screen.append(caida_portada(card_saindo, "CARTA_SAINDO", 414, 805, 740, 2.6, False, sombra=(11, 24, 0.34),
                                fim=Q_T5, op_sai=(444, 452)))
    ev_(420, "pouso", "CARTA_SAINDO")
    card_cherb = PS.tarjeta_foto(D / "cherbourg_1912.jpg", 320, 206, foco=(0.5, 0.5),
                                 l2="CHERBURGO · 10 DE ABRIL DE 1912", cap2_px=22, semente=36, fita=True, forca=1.14)
    screen.append(caida_portada(card_cherb, "CARTA_CHERB", 456, 300, 760, -2.4, False, sombra=(11, 24, 0.34),
                                fim=Q_T5, op_sai=(479, 487)))
    ev_(462, "pouso", "CARTA_CHERB")
    card_queen = PS.tarjeta_foto(D / "queenstown_1912.jpg", 270, 214, foco=(0.5, 0.5),
                                 l2="QUEENSTOWN · 11 ABR 1912", cap2_px=21, semente=37, fita=True, forca=1.14)
    screen.append(caida_portada(card_queen, "CARTA_QUEEN", 488, 262, 785, -2.8, False, sombra=(11, 24, 0.34),
                                fim=Q_T5, op_sai=(508, 516)))
    ev_(494, "pouso", "CARTA_QUEEN")
    card_qpart = PS.tarjeta_foto(D / "queenstown_partida_1912.jpg", 290, 216, foco=(0.5, 0.5),
                                 l2="QUEENSTOWN · PARTIDA", cap2_px=21, semente=38, fita=True, forca=1.14)
    screen.append(caida_portada(card_qpart, "CARTA_QPART", 492, 805, 752, 2.6, False, sombra=(11, 24, 0.34),
                                fim=Q_T5, op_sai=(509, 517)))
    ev_(498, "pouso", "CARTA_QPART")
    for L in tiras("TIRA_RUMBO", [("RUMBO", True), (" A ", False), ("NUEVA", True), (" ", False), ("YORK", True)],
                   corpo=72, x=540, y=318, ini=512, fim=Q_T5, rot=-1.2, max_w=MAXW, semente=39, de_y=-160,
                   barras_t={0: (tt(I_RUMBO), tf(I_RUMBO)), 2: (tt(I_NUEVA), tf(I_NUEVA)),
                             4: (tt(I_YORK), tf(I_YORK))}, ev=ev_):
        screen.append(L)
    ev_(518, "pouso", "TIRA_RUMBO")

    # ---------------------------------------------------------------- S6 14 de abril, 23:40 / o iceberg 23,75–29,75 s
    selo_14 = PS.selo("14 ABR", semente=13, corpo1=66)
    screen.append(carimbo_cena("SELO_14ABR", selo_14, qa(tt(I_14ABRIL)), 360, 340, -4.0, fim=Q_T6, esc=0.95,
                               fade=(636, 646)))
    ev_(qa(tt(I_14ABRIL)) + 2, "carimbo", "SELO_14ABR")
    selo_2340 = PS.selo("23:40", semente=14, corpo1=66)
    screen.append(carimbo_cena("SELO_2340", selo_2340, qa(tt(I_2340)), 735, 358, 3.4, fim=Q_T6, esc=0.95,
                               fade=(638, 648)))
    ev_(qa(tt(I_2340)) + 2, "carimbo", "SELO_2340")
    relogio_s6 = PS.relogio_papel(170, hora=23, minuto=40, semente=4, borda=7, acento=VERMELHO)
    screen.append(caida_portada(relogio_s6, "RELOJ_2340", 606, 228, 760, -6.0, False, sombra=(6, 12, 0.30),
                                boil="paper", fim=Q_T6, de_y=-140))
    ev_(612, "pouso", "RELOJ_2340")
    card_ice = PS.tarjeta_foto(D / "iceberg_titanic_1912.jpg", 330, 186, foco=(0.5, 0.5),
                               l2="ICEBERG · 14 ABR 1912", cap2_px=24, semente=39, fita=True, forca=1.16)
    screen.append(caida_portada(card_ice, "CARTA_ICE", 644, 795, 760, 2.6, False, sombra=(11, 24, 0.34),
                                fim=Q_T6, de_y=-170))
    ev_(650, "pouso", "CARTA_ICE")
    for L in bloque("TIRA_ICE", [[("UN ", False), ("ICEBERG", True)],
                                 [("LE ", False), ("CORTÓ", True), (" LA ", False), ("RUTA", True)]], corpo=78,
                    x=540, y=356, ini=648, fim=Q_T6, rot=-1.0, max_w=MAXW, semente=41, de_y=-160,
                    barras_t={(0, 1): (tt(I_ICEBERG), tf(I_ICEBERG)), (1, 1): (tt(I_CORTO), tf(I_CORTO)),
                              (1, 3): (tt(I_RUTA2), tf(I_RUTA2))}, ev=ev_):
        screen.append(L)
    ev_(654, "pouso", "TIRA_ICE")

    # ---------------------------------------------------------------- S7 ¿Era solo culpa del hielo? 29,75–32,42 s
    for L in bloque("TIRA_HIELO", [[("¿ERA", True), (" SOLO", True)],
                                   [("CULPA", True), (" DEL ", False), ("HIELO?", True)]], corpo=80, x=540, y=350,
                    ini=711, fim=Q_T7, rot=-1.0, max_w=MAXW, semente=51, de_y=-160,
                    barras_t={(0, 0): (tt(I_ERA), tf(I_ERA)), (0, 1): (tt(I_SOLO), tf(I_SOLO)),
                              (1, 0): (tt(I_CULPA), tf(I_CULPA)), (1, 2): (tt(I_HIELO), tf(I_HIELO))}, ev=ev_):
        screen.append(L)
    ev_(717, "pouso", "TIRA_HIELO")
    card_smith = PS.tarjeta_foto(D / "smith_retrato.jpg", 280, 380, foco=(0.5, 0.35), l1="EDWARD J. SMITH",
                                 l2="CAPITÁN · 1912", cap_px=30, cap2_px=21, semente=40, fita=True, forca=1.12)
    screen.append(caida_portada(card_smith, "CARTA_SMITH", 716, 262, 815, -2.6, False, sombra=(10, 22, 0.32),
                                fim=Q_T7))
    ev_(722, "pouso", "CARTA_SMITH")
    card_diario = PS.tarjeta_foto(D / "diario_evening_world.jpg", 300, 350, foco=(0.5, 0.5), l1="EVENING WORLD",
                                  l2="15 DE ABRIL DE 1912", cap_px=30, cap2_px=21, semente=41, fita=True, forca=1.14)
    screen.append(caida_portada(card_diario, "CARTA_DIARIO", 722, 812, 820, 2.4, False, sombra=(10, 22, 0.32),
                                fim=Q_T7))
    ev_(728, "pouso", "CARTA_DIARIO")

    # ---------------------------------------------------------------- S8 se hundió en menos de tres horas 32,42–38,42 s
    for L in bloque("TIRA_HORAS", [[("EN ", False), ("MENOS", True), (" DE", False)],
                                   [("TRES", True), (" ", False), ("HORAS", True)]], corpo=90, x=540, y=352,
                    ini=784, fim=Q_T8, rot=-1.0, max_w=MAXW, semente=61, de_y=-160,
                    barras_t={(0, 1): (tt(I_MENOS), tf(I_MENOS)), (1, 0): (tt(I_TRES), tf(I_TRES)),
                              (1, 2): (tt(I_HORAS), tf(I_HORAS))}, ev=ev_):
        screen.append(L)
    ev_(790, "pouso", "TIRA_HORAS")
    cinta = PS.cinta_profundidade(altura=820, semente=33, largura=236)
    screen.append(caida_portada(cinta, "CINTA", 832, 884, 826, -1.2, False, sombra=(8, 16, 0.30), boil="paper",
                                fim=Q_T8, esc=0.84, de_y=-180))
    ev_(838, "pouso", "CINTA")
    reloj_int = PS.reloj_intervalo(semente=21)
    screen.append(caida_portada(reloj_int, "RELOJ_2340_0220", 790, 300, 610, -2.2, False, sombra=(10, 22, 0.32),
                                boil="paper", fim=Q_T8, esc=0.50, de_y=-150))
    ev_(796, "pouso", "RELOJ_2340_0220")
    selo_3800 = PS.selo("3.800 M DE FONDO", semente=14, corpo1=58)
    screen.append(carimbo_cena("SELO_3800", selo_3800, qa(tt(I_3800)), 310, 800, -3.5, fim=Q_T8, esc=0.60))
    ev_(qa(tt(I_3800)) + 2, "carimbo", "SELO_3800")
    card_proa = PS.tarjeta_foto(D / "pecio_proa.jpg", 250, 175, foco=(0.5, 0.5), l2="PECIO · 3.800 M · NOAA",
                                cap2_px=22, semente=42, fita=True, forca=1.14, gama=0.95)
    screen.append(caida_portada(card_proa, "CARTA_PROA", 838, 300, 1270, 2.0, False, sombra=(10, 22, 0.32),
                                fim=Q_T8, de_y=-170))
    ev_(844, "pouso", "CARTA_PROA")

    # ---------------------------------------------------------------- S9 a 2.000 km de Nova York 38,42–44,42 s
    chip_km = PS.chip_dato("2.000", "KM HASTA NUEVA YORK", semente=5, corpo_num=112, corpo_lab=46)
    for L in chip_con_barra("CHIP_KM", "KM HASTA NUEVA YORK", chip_km, 540, 350, 924, Q_T9, -1.6, 0.70,
                            tt(I_2000), tf(I_2000), op_sai=(1003, 1011), ev=ev_):
        screen.append(L)
    ev_(930, "pouso", "CHIP_KM")
    for L in bloque("TIRA_CUANTO", [[("¿CUÁNTO", True), (" FALTABA", True)],
                                    [("PARA", True), (" ", False), ("LLEGAR?", True)]], corpo=78, x=540, y=350,
                    ini=1002, fim=Q_T9, rot=1.0, max_w=MAXW, semente=91, de_y=-160,
                    barras_t={(0, 0): (tt(I_CUANTO), tf(I_CUANTO)), (0, 1): (tt(I_FALTABA), tf(I_FALTABA)),
                              (1, 0): (tt(I_PARA), tf(I_PARA)), (1, 2): (tt(I_LLEGAR), tf(I_LLEGAR))}, ev=ev_):
        screen.append(L)
    ev_(1008, "pouso", "TIRA_CUANTO")

    # ---------------------------------------------------------------- S10 plano aberto final 44,42–48,0 s
    titulo_final = PS.tira_linhas(["VIAJES CON RELOJ", "EL TIEMPO ES LA TENSIÓN"], corpo=54, semente=97, pad=(34, 22))
    screen.append(tira_simples("TITULO_FINAL", titulo_final, 540, 352, 1070, fim=FIM, rot=-1.0, de_y=-160))
    ev_(1076, "pouso", "TITULO_FINAL")
    boton = PS.boton_seguir(semente=99)
    screen.append(caida_portada(boton, "BOTON", 1080, 540, 1578, -1.2, False, sombra=(12, 26, 0.34), boil="paper",
                                fim=FIM, esc=0.76, de_y=-170))
    ev_(1086, "pouso", "BOTON")

    cam = cam.montar()
    camadas = world + screen
    try:
        ajustes = M.ajustar_texto(camadas, cam, FIM, transicoes=trans)
    except Exception as e:                                   # pragma: no cover
        ajustes = [("erro", str(e))]
    info = {"fim": FIM, "duracao_s": round(FIM / 24.0, 3), "camadas": len(camadas),
            "mundo": len(world), "tela": len(screen),
            "transicoes": [[t.q0, t.q1, t.tipo] for t in trans], "ajustes_texto": ajustes,
            "viagem": {"saida_q": T_INI, "cherburgo_q": Q_CHERB, "cherburgo_saida_q": Q_CHERB_SAI,
                       "queenstown_q": Q_QUEEN, "queenstown_saida_q": Q_QUEEN_SAI,
                       "pecio_q": Q_PECIO, "hundio_q": Q_HUNDIO,
                       "s_pecio": round(S_P, 2), "s_total": round(S_TOT, 2)},
            "eventos": sorted(EV, key=lambda e: (e["q"], e["cls"]))}
    return camadas, cam, trans, info


FUNDO = None


def _fundo():
    global FUNDO
    if FUNDO is None:
        FUNDO = _fundo_world()
    return FUNDO


def main():
    ap = argparse.ArgumentParser(description="Cena Titanic (colagem de papel, 9:16, 48 s)")
    ap.add_argument("--quadros", default="", help="lista de quadros de autoria (24 qps) para salvar PNGs em previa/")
    ap.add_argument("--pasta", default=str(PREVIA / "quadros_tit"))
    ap.add_argument("--margens", action="store_true", help="roda o revisor de enquadramento (zona segura Reels)")
    ap.add_argument("--video", action="store_true", help="renderiza o vídeo mudo em previa/sem_som.mp4")
    ap.add_argument("--saida", default=str(PREVIA / "sem_som.mp4"))
    a = ap.parse_args()
    camadas, cam, trans, info = construir()
    (PREVIA / "_tit_cena.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"camadas: {len(camadas)} (mundo {info['mundo']} + tela {info['tela']}) | ajustes_texto: {info['ajustes_texto']}")
    if a.margens:
        ignorar = ("MAPA", "VINHETA", "ROTA_", "TRAZO_", "TRANS_", "BARCO", "CINTA", "ICEBERG", "NOCHE")
        qs = list(range(2, FIM, 6))
        ach = M.checar_margens(camadas, cam, qs, regiao=M.REGIAO_REELS, ignorar=ignorar)
        if not ach:
            print("margens: nenhum objeto do mundo cortado ou fora da zona segura")
        else:
            for f, nome, prob, box in ach[:80]:
                print(f"  q{f:3d} {nome:16s} {prob:28s} {box}")
            print(f"  ... total {len(ach)}")
    if a.quadros:
        qs = [int(x) for x in a.quadros.split(",") if x.strip()]
        M.render(camadas, cam, _fundo(), FIM, Path(a.pasta), quadros=qs, transicoes=trans)
        print(f"quadros salvos em {a.pasta}: {len(qs)}")
    if a.video:
        M.render(camadas, cam, _fundo(), FIM, a.saida, transicoes=trans)
        print(f"vídeo mudo: {a.saida}")


if __name__ == "__main__":
    main()
