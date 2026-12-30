# -*- coding: utf-8 -*-
"""Narración de «Titanic: la ruta que se corta» (Viajes con reloj) con edge-tts (voz Jorge, es-MX)
+ tiempos por palabra (WordBoundary).

Gera:
  titanic_jorge.mp3   — áudio da narração
  titanic_jorge.json  — {"voz", "rate", "texto", "duracao", "palavras": [{"t", "d", "txt"}]}
Uso: python narrar_titanic.py [--rate=-10%] [--voz=es-MX-JorgeNeural]
"""
import argparse
import asyncio
import json
from pathlib import Path

import edge_tts

AQUI = Path(__file__).resolve().parent
TEXTO = ("Viajes con reloj: el tiempo es la tensión. "
         "Titanic: la ruta que se corta. "
         "El barco más grande del mundo llevaba botes para la mitad de sus 2.200 personas. "
         "El 10 de abril de 1912, el Titanic salió de Southampton, tocó Cherburgo y Queenstown, "
         "y puso rumbo a Nueva York. "
         "El 14 de abril, a las 23:40, un iceberg le cortó la ruta. "
         "¿Era solo culpa del hielo? "
         "Se hundió en menos de tres horas, a 3.800 m de fondo. "
         "A 2.000 km de Nueva York, ¿cuánto faltaba para llegar?")


async def gerar(texto, voz, rate, saida, meta):
    com = edge_tts.Communicate(texto, voz, rate=rate, boundary="WordBoundary")
    audio, palavras = bytearray(), []
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio.extend(ch["data"])
        elif ch["type"] == "WordBoundary":
            palavras.append({"t": round(ch["offset"] / 1e7, 3), "d": round(ch["duration"] / 1e7, 3),
                             "txt": ch["text"]})
    saida.write_bytes(bytes(audio))
    dur = max(p["t"] + p["d"] for p in palavras)
    meta.write_text(json.dumps({"voz": voz, "rate": rate, "texto": texto, "duracao": round(dur, 3),
                                "palavras": palavras}, ensure_ascii=False, indent=1), encoding="utf-8")
    return dur, palavras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", default="-10%")
    ap.add_argument("--voz", default="es-MX-JorgeNeural")
    ap.add_argument("--saida", default="titanic_jorge")
    a = ap.parse_args()
    mp3, js = AQUI / f"{a.saida}.mp3", AQUI / f"{a.saida}.json"
    dur, palavras = asyncio.run(gerar(TEXTO, a.voz, a.rate, mp3, js))
    print(f"{mp3.name}: {dur:.2f} s, {len(palavras)} palavras, {mp3.stat().st_size / 1024:.0f} KB")
    for i, p in enumerate(palavras, 1):
        print(f"  {i:3d} {p['t']:6.2f} +{p['d']:.2f}  {p['txt']}")


if __name__ == "__main__":
    main()
