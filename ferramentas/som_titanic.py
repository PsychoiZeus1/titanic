"""Som do vídeo «Titanic: la ruta que se corta» (ep. 2 de «Viajes con reloj»): voz de Jorge + trilha e efeitos
REAIS do Mixkit (licença gratuita), camas de mar/vento/relógio, ducking da música sob a voz, efeitos presos aos
eventos da cena e master a −16 LUFS / pico ≤ −1,2 dBTP.

    python ferramentas/som_titanic.py --mix      -> som/mix.wav + som/som.json + stems
    python ferramentas/som_titanic.py --final    -> junta previa/sem_som.mp4 + mix -> entrega/titanic.mp4

Eventos: lidos de previa/_tit_cena.json (o --video/--quadros de cena_titanic.py regrava o arquivo).
Níveis: cada efeito tem um alvo rel_db medido contra a MEDIANA da voz (env 30 ms na fala): o pico do env 30 ms do
efeito fica VOZ_MED + rel_db. As camas (mar distante, mar grosso, vento frio, relógios, mar calmo) são niveladas pela
MEDIANA do env 30 ms da amostra: mediana = VOZ_MED + rel_db. A música entra a TRILHA_LUFS e cede DUCK_DB quando a
voz fala (sidechain).

A trilha é «Silent Descent» (Mixkit, 614, Eugenio Mininni), sóbria e em piano cordas: os primeiros 40 s são
quase pianíssimo e a faixa cresce em 42,0 s, exatamente quando a voz termina a pergunta final («¿cuánto faltaba
para llegar?», 43,69 s) — o swell sustenta o plano aberto e o botão. As camas: mar distante (0–17,2 s), mar grosso
(16,6–39,2 s), vento frio da noite (23,2–33,0 s), relógio de campainha no 23:40 (25,1–27,8 s), tic-tac do intervalo
23:40 → 02:20 (32,9–38,3 s) e mar calmo no plano aberto (38,2–48,0 s).

Fontes Mixkit (ver README/CREDITOS):
  trilha:  614_silent_descent.mp3 (do início)
  efeitos: fuentes_mixkit/*.mp3 (papel, marcador, obturador, tesoura, sino, relógio, buzina, casco, gelo, mar,
           vento, impacto de metal, whooshes...)
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
PROJ = AQUI.parent
PREVIA = PROJ / "previa"
SOM = PROJ / "som"
FX = SOM / "fuentes_mixkit"
MUS = FX / "musica"
VOZ = PROJ / "narracion" / "titanic_jorge.mp3"
TRILHA = MUS / "614_silent_descent.mp3"
TRILHA_INICIO = 0.0
TRILHA_TITULO = "Silent Descent (614)"
TRILHA_AUTOR = "Eugenio Mininni"
TRILHA_LICENCA = "Mixkit Stock Music Free License — «Silent Descent» (614) (https://mixkit.co/free-stock-music/)"
SAIDA_FINAL = PROJ / "entrega" / "titanic.mp4"


def _achar_motor():
    import os
    cands = []
    if os.environ.get("EDITLABS_MOTOR"):
        cands.append(Path(os.environ["EDITLABS_MOTOR"]))
    for base in [AQUI] + list(AQUI.parents):
        cands += [base / "plugins" / "edit-labs-ai" / "motor" / "colagem", base / "motor" / "colagem"]
    for c in cands:
        if (c / "som.py").exists():
            return c
    sys.exit("Não achei o motor de colagem: defina EDITLABS_MOTOR=<plugin>/motor/colagem")


sys.path.insert(0, str(_achar_motor()))
import som as S          # noqa: E402
import som_auto as SA    # noqa: E402

SR = S.SR
FPS = 24.0
DUR = 48.0                      # 1152 quadros de autoria (48,0 s a 24 qps)
N = int(round(DUR * SR))
VOZ_LUFS = -16.0
TRILHA_LUFS = -24.5
DUCK_DB = 5.0
TETO_LIM = -1.8                 # teto do limitador no WAV master (o AAC ainda sobe ~0,5 dB; S.juntar garante ≤ −1,2)

_CACHE = {}


# =====================================================================================================================
# utilidades
# =====================================================================================================================
def carregar(nome):
    if nome not in _CACHE:
        _CACHE[nome] = S.ler(FX / nome)
    return _CACHE[nome]


def fade(x, ent=0.006, sai=0.05):
    n_e, n_s = int(ent * SR), int(sai * SR)
    x = x.copy()
    if n_e and len(x) > n_e:
        x[:n_e] *= np.linspace(0, 1, n_e, dtype=np.float32)[:, None]
    if n_s and len(x) > n_s:
        x[-n_s:] *= np.linspace(1, 0, n_s, dtype=np.float32)[:, None]
    return x


def pad(x, n=N):
    x = x[:n]
    if len(x) < n:
        x = np.pad(x, ((0, n - len(x)), (0, 0)))
    return x.astype(np.float32)


def env30(x, jan=0.03):
    return SA.env30(x, jan)


def pico_rms(x):
    e, _ = env30(x)
    return float(e.max())


def hit(x):
    """instante (s) do pico do envelope de 30 ms dentro da amostra"""
    e, passo = env30(x)
    return float(int(np.argmax(e)) * passo)


def raw_seg(nome, ss=0.0, dur=None, pitch=1.0):
    raw = carregar(nome)
    a = int(round(ss * SR))
    b = len(raw) if dur is None else min(len(raw), a + int(round(dur * SR)))
    x = raw[a:b].astype(np.float32).copy()
    if pitch != 1.0:
        x = SA.reamostrar(x, pitch)
    return x


def cortar(nome, ss=None, ini=0.0, dur=None, ent=0.008, sai=0.06, pitch=1.0):
    if ss is not None:
        ini = ss
    return fade(raw_seg(nome, ini, dur, pitch), ent, sai)


def medir_array(x, nome="_tmp.wav"):
    w = SOM / nome
    S.gravar(x, w)
    i, tp = S.medir(w)
    w.unlink()
    return i, tp


def limitar(x, teto_db=TETO_LIM):
    """limitador a 4x a taxa (pega o pico entre amostras), ataque 1 ms, soltura 60 ms"""
    cmd = ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af",
           f"aresample={SR * 4},alimiter=limit={10 ** (teto_db / 20):.4f}:attack=1:release=60:level=disabled,"
           f"aresample={SR}", "-f", "f32le", "-"]
    y = np.frombuffer(subprocess.run(cmd, input=np.asarray(x, np.float32).tobytes(), capture_output=True,
                                     check=True).stdout, np.float32).reshape(-1, 2)
    return pad(y, len(x))


def master(x, alvo=VOZ_LUFS, teto_db=TETO_LIM, iters=4):
    """ganho para o alvo de LUFS + limitador; repete porque o limitador tira um pouco de loudness"""
    g = 0.0
    y = x
    i, tp = 0.0, 0.0
    for _ in range(iters):
        y = limitar(x * 10 ** (g / 20), teto_db)
        i, tp = medir_array(y)
        d = alvo - i
        if abs(d) < 0.08:
            break
        g += d
    return y, i, tp, g


def _loop(x, dur_s, xf_s=0.4):
    """repete o trecho com crossfade igual-potência até dur_s"""
    n = int(round(dur_s * SR)) + 8
    xf = min(int(xf_s * SR), len(x) // 3)
    if len(x) >= n:
        return x[:n]
    out = x.copy()
    while len(out) < n:
        a, b = out[-xf:], x[:xf]
        t = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        out = np.concatenate([out[:-xf], a * np.cos(t * np.pi / 2) + b * np.sin(t * np.pi / 2), x[xf:]])
    return out[:n]


# =====================================================================================================================
# voz
# =====================================================================================================================
def preparar_voz():
    """loudnorm de um passe (I=-16 LUFS, TP=-1.5, LRA=7) -> WAV; mede e dá ganho fino para −16,0 LUFS na linha do tempo"""
    SOM.mkdir(parents=True, exist_ok=True)
    tmp = SOM / "_voz_ln.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(VOZ), "-af",
                    "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000", "-ac", "2", "-ar", str(SR),
                    "-c:a", "pcm_f32le", str(tmp)], check=True)
    x = pad(S.ler(tmp))
    i, tp = medir_array(x)
    g = VOZ_LUFS - i
    y = x * 10 ** (g / 20)
    if tp + g > -1.5:
        y = limitar(y, -1.8)
    i2, tp2 = medir_array(y)
    g2 = VOZ_LUFS - i2
    if abs(g2) > 0.08:
        y = y * 10 ** (g2 / 20)
        if tp2 + g2 > -1.5:
            y = limitar(y, -1.8)
        i2, tp2 = medir_array(y)
    tmp.unlink()
    S.gravar(y, SOM / "narracao_nivel.wav")
    e, _ = env30(y)
    fala = e[e > e.max() - 25]
    med = float(np.median(fala))
    meta = {"arquivo": str(VOZ.relative_to(PROJ)), "loudnorm": {"I": round(i, 2), "TP": round(tp, 2)},
            "ganho_fino_db": round(g + g2, 2), "I": round(i2, 2), "TP": round(tp2, 2),
            "env30_mediana_fala": round(med, 2), "env30_p95": round(float(np.percentile(fala, 95)), 2),
            "env30_max": round(float(e.max()), 2)}
    return y, med, meta


# =====================================================================================================================
# música + ducking
# =====================================================================================================================
def duck_por_voz(mus, voz, prof=DUCK_DB, piso=-16.0, rampa=8.0, atk=0.30, rel=0.035, olhar=0.05):
    """reduz a música em até prof dB enquanto a voz está na fala (envoltório 30 ms, ataque ~30 ms, soltura ~300 ms)"""
    e, passo = env30(voz)
    fala = e[e > e.max() - 25]
    med = float(np.median(fala))
    alvo = np.clip((e - (med + piso)) / rampa, 0.0, 1.0)
    g = np.zeros(len(alvo), np.float32)
    for k in range(len(alvo)):
        a = atk if alvo[k] > (g[k - 1] if k else 0.0) else rel
        g[k] = (g[k - 1] if k else alvo[k]) + (alvo[k] - (g[k - 1] if k else alvo[k])) * a
    t_bloco = np.arange(len(g)) * passo + 0.015 - olhar
    gdb = -prof * np.interp(np.arange(len(mus)) / SR, t_bloco, g, left=0.0, right=0.0)
    return (mus * (10 ** (gdb / 20))[:, None]).astype(np.float32), gdb


def preparar_musica():
    mus = SA.preparar_trilha(TRILHA, DUR, TRILHA_INICIO, SOM, trilha_lufs=TRILHA_LUFS, fade_in=0.8, fade_out=2.4)
    mus = pad(mus)
    S.gravar(mus, SOM / "trilha_bruta_nivel.wav")
    i, tp = S.medir(SOM / "trilha_bruta_nivel.wav")
    return mus, {"arquivo": str(TRILHA.relative_to(PROJ)), "titulo": TRILHA_TITULO, "autor": TRILHA_AUTOR,
                 "inicio_s": TRILHA_INICIO, "fade_in_s": 0.8, "fade_out_s": 2.4, "lufs": round(i, 2), "tp": round(tp, 2),
                 "licenca": TRILHA_LICENCA}


# =====================================================================================================================
# camas (mar, vento, relógios)
# =====================================================================================================================
def plano_camas():
    """[(dict)] — camas contínuas níveladas pela MEDIANA do env 30 ms contra a mediana da voz."""
    return [
        # mar distante e contínuo por trás do gancho, do título, do navio e da data
        {"nome": "1191_mar_distante_hum.mp3", "ini": 0.0, "fim": 17.2, "rel": -26.0, "ss": 0.0,
         "fade_in": 1.5, "fade_out": 1.4, "nota": "mar distante (gancho, título, navio e 10 de abril)"},
        # mar grosso: da saída de Southampton ao naufrágio
        {"nome": "1194_mar_grosso_loop.mp3", "ini": 16.6, "fim": 39.2, "rel": -21.5, "ss": 2.0,
         "fade_in": 1.2, "fade_out": 1.6, "nota": "mar grosso (viagem, noite e naufrágio)"},
        # vento frio da noite de 14 de abril (da entrada da noite à pergunta do gelo)
        {"nome": "1172_vento_frio.mp3", "ini": 23.2, "fim": 33.0, "rel": -25.0, "ss": 2.0,
         "fade_in": 1.4, "fade_out": 1.6, "nota": "vento frio da noite de 14 de abril"},
        # relógio de campainha quando entra o 23:40
        {"nome": "1046_relogio_campainha.mp3", "ini": 25.1, "fim": 27.9, "rel": -24.0, "ss": 0.0,
         "fade_in": 0.5, "fade_out": 0.6, "nota": "relógio de campainha no 23:40"},
        # tic-tac do intervalo 23:40 → 02:20
        {"nome": "1045_relogio_tic_tac.mp3", "ini": 32.9, "fim": 38.3, "rel": -23.5, "ss": 0.0,
         "fade_in": 0.5, "fade_out": 0.8, "nota": "tic-tac do intervalo 23:40 → 02:20"},
        # mar calmo do plano aberto («a 2.000 km de Nova York») até o fim
        {"nome": "1196_mar_ondas_loop.mp3", "ini": 38.2, "fim": 48.0, "rel": -22.5, "ss": 0.5,
         "fade_in": 1.4, "fade_out": 2.0, "nota": "mar calmo (plano aberto e fecho)"},
    ]


def render_camas(camas, voz_med):
    buf = np.zeros((N, 2), np.float32)
    log = []
    for c in camas:
        seg = raw_seg(c["nome"], c.get("ss", 0.0), c.get("dur"), c.get("pitch", 1.0))
        dur_s = c["fim"] - c["ini"]
        seg = _loop(seg, dur_s, c.get("loop_xf", 0.4)) if c.get("loop") else seg[: int(round(dur_s * SR))]
        e, _ = env30(seg)
        med = float(np.median(e))
        gdb = voz_med + c["rel"] - med
        y = seg * 10 ** (gdb / 20)
        y = fade(y, c.get("fade_in", 0.05), c.get("fade_out", 0.15))
        i0 = int(round(c["ini"] * SR))
        j = min(N, i0 + len(y))
        if j > i0 and i0 >= 0:
            buf[i0:j] += y[: j - i0]
        log.append({"arquivo": c["nome"], "de_s": round(c["ini"], 2), "ate_s": round(c["fim"], 2), "nota": c.get("nota", ""),
                    "alvo_mediano_sobre_voz_db": c["rel"], "ganho_db": round(float(gdb), 2),
                    "mediana_env30_dbfs": round(voz_med + c["rel"], 2)})
    return buf, log


# =====================================================================================================================
# efeitos: plano a partir dos eventos da cena
# =====================================================================================================================
def plano_sfx(evs, trans):
    """[(t, arquivo, kwargs)] — tempos em segundos na linha do tempo (q/24)"""
    P = []

    def add(t, nome, **kw):
        P.append((float(t), nome, kw))

    n_strip = n_mark = n_flash = n_carta = n_rel = n_chip = n_carimbo = 0
    for e in sorted(evs, key=lambda e: (e["q"], e["cls"])):
        cls, nm, t = e["cls"], e["nome"], e["q"] / FPS
        if cls == "pouso":
            if nm == "TITULO_1":
                add(t, "386_jornal_cai.mp3", dur=0.5, rel=-9.5, nota="título «Viajes con reloj»")
            elif nm == "TITULO_2":
                add(t, "2380_papel_movimiento.mp3", dur=0.7, rel=-12.5, nota="título «El tiempo es la tensión»")
            elif nm == "TITULO_FINAL":
                add(t, "386_jornal_cai.mp3", dur=0.5, pitch=0.96, rel=-9.0, nota="título final da série")
                add(t + 0.05, "2380_papel_movimiento.mp3", dur=0.6, rel=-13.5, nota="papel do título final")
            elif nm.startswith("CARTA_"):
                n_carta += 1
                add(t, "2996_papel_amassa_rapido.mp3", dur=0.82, rel=-8.5, nota="cartão " + nm[6:])
                add(t, "1133_camera_shutter.mp3", dur=0.3, pitch=(0.94, 1.0, 1.06)[(n_carta - 1) % 3], rel=-10.5,
                    ent=0.002, sai=0.02, nota="obturador " + nm[6:])
            elif nm.startswith("RELOJ_"):
                n_rel += 1
                add(t, "1061_relogio_tick.mp3", dur=0.66, pitch=0.84 + 0.03 * (n_rel - 1), rel=-11.0,
                    nota="relógio " + nm)
                add(t, "2380_papel_movimiento.mp3", dur=0.28, pitch=1.04, rel=-15.5, nota="papel do relógio " + nm)
                if nm == "RELOJ_2340_0220":
                    add(t + 0.12, "1069_sino_hora.mp3", dur=3.2, pitch=0.86, rel=-14.5,
                        nota="sino do intervalo 23:40 → 02:20")
            elif nm.startswith("CHIP_"):
                n_chip += 1
                add(t, "2380_papel_movimiento.mp3", dur=0.55, pitch=1.0 + 0.06 * ((n_chip % 3) - 1), rel=-12.5,
                    nota="ficha " + nm[5:])
                add(t, "1061_relogio_tick.mp3", dur=0.6, pitch=0.95 + 0.05 * (n_chip - 1), rel=-13.0,
                    nota="tique da ficha " + nm[5:])
            elif nm == "CINTA":
                add(t, "2380_papel_movimiento.mp3", dur=0.7, pitch=0.9, rel=-11.5, nota="régua de profundidade (papel)")
                add(t + 0.06, "2604_deep_air_woosh.mp3", dur=1.6, pitch=0.72, ent=0.05, sai=0.5, rel=-12.0,
                    nota="descida da régua até 3.800 m")
            elif nm == "BOTON":
                add(t, "386_jornal_cai.mp3", dur=0.5, rel=-5.5, nota="botão SÍGUEME (papel)")
                add(t, "563_tambor_impacto.mp3", dur=1.6, pitch=0.95, rel=-5.5, nota="botão SÍGUEME (impacto)")
                add(t, "3108_cristal_chime.mp3", dur=2.0, pitch=0.95, rel=-10.0, nota="botão SÍGUEME (brilho)")
                add(t, "1069_sino_hora.mp3", dur=3.0, pitch=0.88, rel=-15.5, nota="sino do botão SÍGUEME")
            else:                                   # tiras, cabeçalhos, títulos e placas: papel que cai/desliza
                n_strip += 1
                opcoes = [("1530_papel_desliza.mp3", 0.6, 0.0), ("386_jornal_cai.mp3", 0.5, -0.02),
                          ("2380_papel_movimiento.mp3", 0.75, 0.0)]
                arq, dur, pt = opcoes[n_strip % 3]
                add(t, arq, dur=dur, pitch=1.0 + pt + 0.03 * (((n_strip // 3) % 3) - 1), rel=-10.5,
                    nota="tira " + nm)
        elif cls == "marcador":
            n_mark += 1
            d = (e.get("q1", e["q"] + 10) - e["q"]) / FPS
            add(t, "2369_marcador_risca.mp3", dur=min(0.62, max(0.42, d + 0.08)),
                pitch=1.0 + 0.05 * ((n_mark % 5) - 2), rel=-12.0, ref=0.0, ent=0.004, sai=0.04,
                nota="marcador " + nm)
        elif cls == "traco":
            if nm == "TRAZO_S1":
                add(t, "2368_caneta_assina.mp3", dur=2.8, rel=-11.0, ref=0.0, ent=0.01, sai=0.15,
                    nota="traço do gancho (Southampton → pecio)")
            elif nm == "ROTA_FANTASMA":
                add(t, "2369_marcador_risca.mp3", dur=0.9, pitch=1.05, rel=-14.5, ref=0.0, ent=0.008, sai=0.1,
                    nota="rota fantasma tracejada (pecio → Nova York)")
            elif nm == "TRAZO_ROTA":
                add(t, "2368_caneta_assina.mp3", dur=2.9, rel=-11.0, ref=0.0, ent=0.01, sai=0.15,
                    nota="rota da viagem (Southampton → pecio)")
            elif nm == "ROTA_RECALQUE":
                add(t, "2368_caneta_assina.mp3", dur=2.6, pitch=1.06, rel=-10.5, ref=0.0, ent=0.01, sai=0.12,
                    nota="rota que faltava acesa (pecio → Nova York)")
        elif cls == "carimbo":
            n_carimbo += 1
            add(t, "2995_grampeador.mp3", dur=0.45, ent=0.001, sai=0.04, rel=-3.5, nota="carimbo " + nm)
            add(t, "386_jornal_cai.mp3", dur=0.45, pitch=0.95, rel=-8.0, nota="papel do carimbo " + nm)
            add(t, "563_tambor_impacto.mp3", dur=0.8, pitch=0.82 + 0.02 * (n_carimbo % 3), rel=-11.0,
                nota="peso do carimbo " + nm)
        elif cls == "partida":
            if nm == "BARCO_INICIO":
                add(t, "2380_papel_movimiento.mp3", dur=0.8, pitch=0.85, rel=-10.5, nota="barco entra no mapa (papel)")
                add(t + 0.1, "3076_casco_rangido.mp3", ss=3.6, dur=2.6, pitch=0.9, rel=-14.0,
                    nota="casco do Titanic em Southampton")
            elif nm == "BARCO":
                add(t, "1654_buzina_distante.mp3", dur=3.2, pitch=0.62, ent=0.12, sai=0.6, rel=-11.0,
                    nota="buzina do Titanic saindo de Southampton")
                add(t, "2632_whoosh_vento.mp3", dur=1.0, pitch=0.8, rel=-14.0, nota="ar da partida")
            elif nm == "BARCO_CHERBURGO":
                add(t, "1654_buzina_distante.mp3", dur=1.6, pitch=0.72, ent=0.08, sai=0.5, rel=-15.0,
                    nota="buzina curta em Cherburgo")
            elif nm == "BARCO_QUEENSTOWN":
                add(t, "1654_buzina_distante.mp3", dur=1.6, pitch=0.68, ent=0.08, sai=0.5, rel=-15.0,
                    nota="buzina curta em Queenstown")
        elif cls == "escala":
            add(t + 0.3, "3076_casco_rangido.mp3", ss=4.2, dur=2.8, pitch=0.92, rel=-15.0,
                nota="casco rangendo em " + nm)
            add(t, "1061_relogio_tick.mp3", dur=0.6, pitch=0.78, rel=-16.0, nota="tique da escala " + nm)
        elif cls == "iceberg":
            add(t, "2943_ramo_quebra.mp3", dur=0.6, pitch=0.72, ent=0.001, sai=0.15, rel=-7.5,
                nota="estalo do gelo (iceberg de papel)")
            add(t + 0.02, "2945_galho_quebra.mp3", dur=0.7, pitch=0.62, ent=0.001, sai=0.2, rel=-9.0,
                nota="rachadura do gelo")
        elif cls == "corte":
            if nm == "TRAZO_S1":
                add(t, "2945_galho_quebra.mp3", dur=0.6, pitch=0.85, ent=0.001, sai=0.15, rel=-12.0,
                    nota="o traço para em seco (gancho)")
                add(t + 0.03, "498_heartbeat_impact.mp3", dur=1.6, pitch=0.85, rel=-12.5,
                    nota="baque surdo do congelamento")
            else:
                add(t, "783_impacto_metal.mp3", dur=2.4, pitch=0.82, ent=0.002, sai=0.5, rel=-7.0,
                    nota="impacto do iceberg no casco")
                add(t, "759_vidro_quebra.mp3", dur=0.9, pitch=0.55, ent=0.001, sai=0.2, rel=-10.0,
                    nota="estalo seco do gelo")
                add(t + 0.05, "498_heartbeat_impact.mp3", dur=2.0, pitch=0.8, rel=-9.5,
                    nota="batida surda (o traço para)")
        elif cls == "chegada":
            add(t + 0.3, "3076_casco_rangido.mp3", ss=4.4, dur=3.2, pitch=0.82, rel=-12.5,
                nota="casco rastejando no gelo (pecio)")
        elif cls == "afundar":
            add(t, "1178_afundar_no_mar.mp3", ss=0.0, dur=6.4, pitch=0.9, ent=0.05, sai=1.6, rel=-5.0,
                nota="o Titanic afunda no mar")
            add(t + 0.25, "783_impacto_metal.mp3", dur=3.4, pitch=0.66, ent=0.05, sai=1.0, rel=-7.0,
                nota="garganta do casco afundando")
            add(t + 1.1, "3076_casco_rangido.mp3", ss=4.2, dur=3.5, pitch=0.72, ent=0.15, sai=0.8, rel=-12.0,
                nota="casco cedendo")
    for q0, q1, tipo in trans:
        mid = (q0 + q1) / 2.0 / FPS
        if tipo == "flash":
            seq = [("3108_cristal_chime.mp3", 2.0, 1.0), ("2350_sparkle_whoosh.mp3", 1.5, 1.0),
                   ("3062_magic_sparkle.mp3", 1.3, 1.0), ("3108_cristal_chime.mp3", 2.0, 1.05)]
            arq, dur, pt = seq[n_flash % len(seq)]
            n_flash += 1
            add(mid, arq, dur=dur, pitch=pt, rel=-10.5, nota="flash q%d" % q0)
        elif tipo == "rasgo":
            add(mid, "2996_papel_amassa_rapido.mp3", dur=0.85, pitch=0.95, rel=-8.0, nota="rasgo q%d" % q0)
            add(mid, "2385_papel_arruga.mp3", ss=0.45, dur=1.0, rel=-9.5, nota="papel rasgado q%d" % q0)
            add(mid - 0.05, "2378_tesoura_corta.mp3", ss=0.0, dur=0.64, ent=0.003, sai=0.05, rel=-10.0,
                nota="tesoura q%d" % q0)
        elif tipo == "empurra":
            add(mid, "1492_cinematic_whoosh_fast.mp3", rel=-9.0, nota="empurra q%d" % q0)
        elif tipo == "iris":
            add(mid, "1489_aire_woosh.mp3", dur=2.0, pitch=0.95, rel=-9.0, nota="íris q%d" % q0)
        elif tipo == "recua":
            add(mid, "1492_cinematic_whoosh_fast.mp3", pitch=0.86, rel=-9.5, nota="recua q%d" % q0)
            add(mid + 0.12, "167_sweep_largo_aire.mp3", dur=1.6, ent=0.15, sai=0.5, ref=0.8, rel=-12.5,
                nota="ar do plano aberto")
    # sino suave na entrada da pergunta final («¿Cuánto faltaba para llegar?», q1008 = 42,0 s)
    add(1008 / FPS, "1069_sino_hora.mp3", dur=3.2, pitch=0.88, rel=-16.0, nota="sino da pergunta final")
    return sorted(P, key=lambda x: x[0])


def render_sfx(plano, voz_med):
    buf = np.zeros((N, 2), np.float32)
    log = []
    for t, nome, kw in plano:
        kw = dict(kw)
        rel = kw.pop("rel", -12.0)
        ref = kw.pop("ref", None)
        nota = kw.pop("nota", "")
        x = cortar(nome, **kw)
        if ref is None:
            ref = hit(x)
        p = pico_rms(x)
        gdb = voz_med + rel - p
        x = x * 10 ** (gdb / 20)
        i0 = int(round((t - ref) * SR))
        if i0 < 0:
            x = x[-i0:]
            i0 = 0
        j = min(N, i0 + len(x))
        if j > i0:
            buf[i0:j] += x[: j - i0]
        log.append({"t": round(t, 3), "q": int(round(t * FPS)), "arquivo": nome, "nota": nota,
                    "alvo_sobre_voz_db": rel, "ganho_db": round(float(gdb), 2),
                    "pico_env30_dbfs": round(voz_med + rel, 2),
                    "pico_amostra_dbfs": round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 2)})
    return buf, log


# =====================================================================================================================
# mistura
# =====================================================================================================================
def mixar():
    SOM.mkdir(parents=True, exist_ok=True)
    cena = json.loads((PREVIA / "_tit_cena.json").read_text(encoding="utf-8"))
    voce, voz_med, meta_voz = preparar_voz()
    mus, meta_mus = preparar_musica()
    mus_duck, gdb_duck = duck_por_voz(mus, voce)
    camas, log_camas = render_camas(plano_camas(), voz_med)
    plano = plano_sfx(cena["eventos"], cena["transicoes"])
    sfx, log = render_sfx(plano, voz_med)
    S.gravar(mus_duck, SOM / "trilha_no_nivel.wav")
    S.gravar(camas, SOM / "camas_so.wav")
    S.gravar(sfx, SOM / "efeitos_so.wav")
    mix = (voce + mus_duck + camas + sfx).astype(np.float32)
    i_antes, tp_antes = medir_array(mix)
    y, i_fim, tp_fim, g = master(mix, VOZ_LUFS, TETO_LIM)
    S.gravar(y, SOM / "mix.wav")
    i_fim, tp_fim = S.medir(SOM / "mix.wav")

    # medidas por stem (no nível final, com o ganho de master)
    esc = 10 ** (g / 20)
    medida = {}
    for nm, sig in (("voz", voce), ("musica", mus_duck), ("camas", camas), ("efeitos", sfx), ("musica_sem_duck", mus)):
        w = SOM / "_stem.wav"
        S.gravar(sig * esc, w)
        medida[nm] = {"I": round(S.medir(w)[0], 2), "rms_db": round(float(S.rms_db(sig * esc)), 2),
                      "pico_db": round(float(20 * np.log10(np.abs(sig).max() * esc + 1e-9)), 2)}
        w.unlink()
    por_arq = {}
    for r in log:
        por_arq.setdefault(r["arquivo"], 0)
        por_arq[r["arquivo"]] += 1
    out = {"duracao_s": DUR, "fps_autoria": FPS, "alvo_lufs": VOZ_LUFS,
           "voz": meta_voz,
           "trilha": {**meta_mus, "duck_db": DUCK_DB,
                      "duck_reducao_media_db": round(float(-gdb_duck.mean()), 2)},
           "camas": log_camas,
           "stems_no_nivel_final": medida,
           "mix_antes_master": {"I": round(i_antes, 2), "TP": round(tp_antes, 2)},
           "ganho_master_db": round(float(g), 2), "master": {"I": round(i_fim, 2), "TP": round(tp_fim, 2)},
           "eventos": log, "contagem": len(log), "por_arquivo": dict(sorted(por_arq.items())),
           "fontes": {"trilha": "Mixkit 614_silent_descent.mp3 (Eugenio Mininni)",
                      "efeitos": "Mixkit SFX (fuentes_mixkit/)",
                      "camas": [c["nome"] for c in plano_camas()]}}
    (SOM / "som.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"voz: {meta_voz['I']} LUFS TP {meta_voz['TP']}  mediana env30 {voz_med:.2f} dB")
    print(f"trilha: {meta_mus['lufs']} LUFS (duck {DUCK_DB} dB, redução média {out['trilha']['duck_reducao_media_db']} dB)")
    print(f"mistura antes do master: I {i_antes:.2f} LUFS, TP {tp_antes:.2f} dB")
    print(f"master: ganho {g:+.2f} dB -> I {i_fim:.2f} LUFS, TP {tp_fim:.2f} dB  ({len(log)} efeitos + {len(log_camas)} camas)")
    for nm, m in medida.items():
        print(f"  stem {nm:16s} I {m['I']:6.2f}  rms {m['rms_db']:6.2f}  pico {m['pico_db']:6.2f}")
    print("  por arquivo:", ", ".join(f"{k.split('_')[0]}×{v}" for k, v in sorted(por_arq.items(), key=lambda kv: -kv[1])))
    return out


def final(teto=-1.2):
    video = PREVIA / "sem_som.mp4"
    mix = SOM / "mix.wav"
    if not video.exists():
        sys.exit(f"falta {video} (rode cena_titanic.py --video)")
    if not mix.exists():
        sys.exit(f"falta {mix} (rode som_titanic.py --mix)")
    SAIDA_FINAL.parent.mkdir(parents=True, exist_ok=True)
    i, tp = S.juntar(video, mix, SAIDA_FINAL, teto=teto)
    print(f"final: {SAIDA_FINAL}  I {i:.2f} LUFS  TP {tp:.2f} dBTP")
    return i, tp


def main():
    ap = argparse.ArgumentParser(description="Som do vídeo Titanic (voz + Mixkit + master −16 LUFS)")
    ap.add_argument("--mix", action="store_true", help="gera som/mix.wav + som.json")
    ap.add_argument("--final", action="store_true", help="junta previa/sem_som.mp4 + mix -> entrega/titanic.mp4")
    a = ap.parse_args()
    if a.mix or not a.final:
        mixar()
    if a.final:
        final()


if __name__ == "__main__":
    main()
