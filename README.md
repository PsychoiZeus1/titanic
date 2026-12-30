# Titanic: la ruta que se corta — episodio 2 de «Viajes con reloj»

Vídeo vertical 9:16 sobre el **Titanic** y su travesía inaugural en abril de 1912: la ruta roja que sale de
Southampton, toca Cherburgo y Queenstown, y se congela en seco en el Atlántico Norte cuando un iceberg le corta el
camino. Hecho con el motor de colagem de papel [`edit-labs-ai`](https://github.com/paullabs/edit-labs-ai): mapa de
papel del Atlántico Norte con Natural Earth, fotos reales en blanco y negro con borde irregular de tijera,
transatlántico de papel que se encoge frente al océano, reloj de papel 23:40 → 02:20, cinta de profundidad hasta
3.800 m, sellos de goma y resaltador amarillo sincronizado palabra por palabra con la voz. Narración en español
(`es-MX-JorgeNeural`, `--rate=-10%`, 90 palabras, 43,69 s).

[![Hoja de contacto del vídeo final](previa/_tit_contato_final.jpg)](entrega/titanic.mp4)

- **Vídeo final (con sonido):** [`entrega/titanic.mp4`](entrega/titanic.mp4) — 1080×1920, 28 fps, 48,00 s,
  H.264 High + AAC 48 kHz estéreo 256 kb/s, 91,5 MB, **−16,0 LUFS**, **TP −1,8 dBTP**
- **Mezcla de audio:** [`som/mix.wav`](som/mix.wav) + [`som/som.json`](som/som.json) (eventos, camas, ganancias y
  medidas)
- **Créditos completos (fotos, música, efectos y camas):**
  [`referencias/titanic/CREDITOS.md`](referencias/titanic/CREDITOS.md)

## Contenido del repositorio

```
entrega/titanic.mp4     vídeo final con audio (H.264/AAC, 1080×1920, 28 fps, 48 s)
ferramentas/
  mapa_titanic.py       hoja de papel del Atlántico Norte (Natural Earth 10m), ruta real, ciudades, etiquetas
  pecas_titanic.py      piezas: transatlántico, relojes 23:40 y 02:20, iceberg, cinta de profundidad, sellos,
                        fichas, tarjetas de foto, tiras de papel y botón SÍGUEME
  cena_titanic.py       escena completa S1–S10 (100 capas), cámara, transiciones y resaltadores sincronizados
  som_titanic.py        mezcla voz + música con ducking + 6 camas + 29 efectos y máster; mux final
  folha_quadros.py      hojas de contacto a partir de una carpeta de PNG
  dados/mapa/           Natural Earth 10m (países, lagos y ríos; dominio público)
narracion/
  narrar_titanic.py     guion + voz y tiempos por palabra (edge-tts)
  titanic_jorge.mp3     narración (es-MX-JorgeNeural, -10%)
  titanic_jorge.json    tiempos por palabra (WordBoundary)
referencias/titanic/    CREDITOS.md, las 12 fotos usadas (_final/) y _fotos_finales.json
som/                    mix.wav y som.json (las fuentes Mixkit no se redistribuyen; ver abajo)
previa/                 _tit_cena.json, hoja de contacto final, _tit_pecas.jpg, _tit_mapa_preview.jpg y
                        folhas_revisao/
```

Los cuadros de inspección (`previa/quadros_tit/`), las cachés del mapa (`previa/_tit_*.png`), los tallos de audio
intermedios (`som/narracao_nivel.wav`, `trilha_*.wav`, `camas_so.wav`, `efeitos_so.wav`) y el vídeo mudo
(`previa/sem_som.mp4`) no se guardan en el repositorio: se regeneran con los comandos de abajo.

## Narración

Voz `es-MX-JorgeNeural`, `--rate=-10%` (edge-tts): **90 palabras**, 82 tokens de WordBoundary, `duracao: 43.694 s`
(`narracion/titanic_jorge.mp3` y `titanic_jorge.json`; guion en `narracion/narrar_titanic.py`).

> Viajes con reloj: el tiempo es la tensión. Titanic: la ruta que se corta. El barco más grande del mundo llevaba
> botes para la mitad de sus 2.200 personas. El 10 de abril de 1912, el Titanic salió de Southampton, tocó Cherburgo y
> Queenstown, y puso rumbo a Nueva York. El 14 de abril, a las 23:40, un iceberg le cortó la ruta. ¿Era solo culpa del
> hielo? Se hundió en menos de tres horas, a 3.800 m de fondo. A 2.000 km de Nueva York, ¿cuánto faltaba para llegar?

La voz termina a los 43,69 s; quedan ~4,3 s de cierre con el plano abierto, el título de la serie y el botón
SÍGUEME.

## Anatomía y línea de tiempo

Reloj de autoría a 24 qps (**1152 cuadros = 48,0 s**); la salida va a 28 fps con **14 dibujos por segundo** (cada
dibujo dura 2 cuadros de salida). Los tiempos de cada palabra clave salen de `narracion/titanic_jorge.json`
(WordBoundary de edge-tts). Los papeles se mueven a 14 fps; las claves de escena y la cámara van en cuadros de
autoría pares.

| Tiempo | Cuadros | Bloque | Qué se ve y qué se dice |
|---|---|---|---|
| 0,0 – 3,7 s | 0–88 | **S1 · Gancho** | «Viajes con reloj: el tiempo es la tensión.» Mapa del Atlántico Norte entero (Southampton arriba, pecio y Nueva York abajo), tiras VIAJES CON RELOJ y EL TIEMPO ES LA TENSIÓN. El trazo rojo sale de Southampton y **se congela en seco en el pecio** (q78 = 3,25 s); la ruta que faltaba, pecio → Nueva York, aparece tracejada (q80–104) |
| 3,7 – 7,1 s | 88–170 | **S2 · Titanic** | «Titanic: la ruta que se corta.» Rótulos TITANIC y LA RUTA QUE SE CORTA; la cámara se acerca al trazo congelado |
| 7,1 – 14,3 s | 170–344 | **S3 · El barco** | «El barco más grande del mundo llevaba botes para la mitad de sus 2.200 personas.» Tiras EL BARCO MÁS GRANDE DEL MUNDO y LLEVABA BOTES PARA LA MITAD; tarjetas RMS TITANIC · 1912 · SOUTHAMPTON y BOTES SALVAVIDAS · 1912; ficha **1.178 PLAZAS EN BOTES**; tira **2.200 PERSONAS** y sello **2.200 A BORDO** |
| 14,3 – 16,9 s | 344–406 | **S4 · 10 de abril de 1912** | «El 10 de abril de 1912…» Tira EL 10 DE ABRIL DE 1912, sello **10 ABR 1912** y tarjeta SOUTHAMPTON · 10 DE ABRIL DE 1912 (el Titanic en el muelle) |
| 16,9 – 23,75 s | 406–570 | **S5 · La travesía** | «…el Titanic salió de Southampton, tocó Cherburgo y Queenstown, y puso rumbo a Nueva York.» El barco de papel entra en el mapa, sale en «salió» (q423,4 = 17,64 s), se detiene en Cherburgo (q469,7 = 19,57 s) y en Queenstown (q486,9 = 20,29 s), y sigue hacia el pecio mientras se encoge y cae la noche. Tarjetas de Southampton (perfil, salida), Cherburgo y Queenstown (llegada y partida); tira RUMBO A NUEVA YORK |
| 23,75 – 29,75 s | 570–714 | **S6 · 14 de abril · 23:40** | «El 14 de abril, a las 23:40, un iceberg le cortó la ruta.» Sellos **14 ABR** y **23:40**, reloj de papel 23:40, iceberg de papel en el pecio, tarjeta ICEBERG · 14 ABR 1912 y tira UN ICEBERG LE CORTÓ LA RUTA. En «cortó» (q670,3 = 27,93 s) el trazo rojo se corta en seco en el pecio |
| 29,75 – 32,42 s | 714–778 | **S7 · ¿Culpa del hielo?** | «¿Era solo culpa del hielo?» Tira ¿ERA SOLO CULPA DEL HIELO?; tarjetas EDWARD J. SMITH · CAPITÁN · 1912 y EVENING WORLD · 15 DE ABRIL DE 1912 |
| 32,42 – 38,42 s | 778–922 | **S8 · Se hundió** | «Se hundió en menos de tres horas, a 3.800 m de fondo.» Tira EN MENOS DE TRES HORAS; el barco se hunde en «hundió» (q785,1 = 32,71 s) y desaparece; reloj de intervalo 23:40 → 02:20, cinta de profundidad (0 → 3.800 m), sello **3.800 M DE FONDO** y tarjeta PECIO · 3.800 M · NOAA |
| 38,42 – 44,42 s | 922–1066 | **S9 · Lo que faltaba** | «A 2.000 km de Nueva York, ¿cuánto faltaba para llegar?» Plano abierto con la ruta completa; ficha **2.000 KM HASTA NUEVA YORK**; la ruta que faltaba se enciende en rojo sólido con flecha hasta Nueva York (q930–1004 = 38,75–41,83 s); tira ¿CUÁNTO FALTABA PARA LLEGAR? |
| 44,42 – 48,0 s | 1066–1152 | **S10 · Plano abierto + CTA** | Título VIAJES CON RELOJ / EL TIEMPO ES LA TENSIÓN y botón SÍGUEME sobre el mapa del Atlántico con la ruta entera y la parte recalculada |

Transiciones del motor (6 u 8 cuadros): `flash` q88–94, q344–350, q406–412 y q922–930; `rasgo` q170–176;
`empurra` q570–578 (hacia arriba) y q778–786 (hacia la izquierda); `iris` q714–722 (centro 540, 900); `recua`
q1066–1074. La cámara sigue al barco en S5–S6, se queda en el pecio en S7–S8 y abre al mapa entero en S9–S10.

### Resaltador sincronizado

- El resaltador se pinta **por detrás** del texto y está siempre visible en el instante en que se pronuncia la palabra.
- Inicio: `qa = ceil(t_palabra * 14 - 1e-6) * 24/14` (cuadro float en la rejilla de 14 fps); fin:
  `qb = ceil(t_fin * 14 - 1e-6) * 24/14`. La barra arranca con `sx = 0` en `f = qa` y crece de 0 a 1 mientras se dice
  la palabra (en `f = qa` vale 0 y empieza a crecer desde el dibujo siguiente; decisión del motor aceptada).
- Palabras resaltadas (**37 marcadores**): VIAJES, RELOJ, TIEMPO, TENSIÓN, TITANIC, RUTA, CORTA, BARCO, MÁS, GRANDE,
  MUNDO, LLEVABA, BOTES, MITAD, PLAZAS EN BOTES (ficha 1.178), 2.200, PERSONAS, 10 DE ABRIL, 1912, RUMBO, NUEVA,
  YORK, ICEBERG, CORTÓ, RUTA, ¿ERA, SOLO, CULPA, HIELO?, MENOS, TRES, HORAS, KM HASTA NUEVA YORK (ficha 2.000),
  ¿CUÁNTO, FALTABA, PARA y LLEGAR?. Las fichas `1.178 PLAZAS EN BOTES` y `2.000 KM HASTA NUEVA YORK` llevan la barra
  detrás del rótulo, con la tinta del texto redibujada encima (`chip_con_barra`).

## Dirección de arte

- **Mapa:** hoja vertical de papel de 1700×3040 px (ventana de 1540×2740 px, exactamente 9:16) dentro de un mundo de
  4400×5200 px (`ox, oy = 1350, 930`; `WC = 2200, 2450`). El eje vertical es la longitud (1,5° E arriba → 77,5° O
  abajo) y el horizontal la latitud invertida (63,5° N a la izquierda → 32,0° N a la derecha): el **norte queda a la
  izquierda y el oeste abajo**, como un mapa antiguo girado para caber en el móvil. Southampton arriba, Nueva York
  abajo, el Atlántico Norte en medio. Escalas: `x = (63,5 − lat) × 48,8889 px/°`, `y = (1,5 − lon) × 34,6835 px/°`.
  La ruta real (52 puntos, `_rota_lonlat`) pasa por Southampton → Cherburgo → Queenstown (Cobh) → Fastnet → Corner
  (42° N 47° O) → pecio (41°43′ N 49°57′ O) → Nantucket → Ambrose → Nueva York, con gran círculo en el Atlántico;
  mide 2768,95 px y el pecio cae en `s = 1914,0 px`, el **69,1 %** del trazado. En kilómetros (haversine a lo largo
  de la polilínea) la ruta mide 6.118,9 km y el pecio queda al **66,7 %**; en línea recta, el pecio está a
  2.008,7 km de Nueva York (la frase «a 2.000 km»).
- **Gancho «~82 %»:** el trazo `TRAZO_S1` (Southampton → pecio) está programado de q4 a q94 (90 cuadros) pero se
  construye de q4 a q78: recorre 74 de los 90 cuadros previstos (**82,2 %**) y ahí se congela en seco con la rajada
  `CORTE_S1`. La ruta que faltaba (`ROTA_FANTASMA`, pecio → Nueva York) se dibuja aparte, tracejada, de q80 a q104,
  y es la que se enciende sólida en S9 (`ROTA_RECALQUE`, q930–1004).
- **Transatlántico de papel:** 520 px de eslora, cuatro chimeneas, dos mástiles, botes y casco negro
  (`PS.transatlantico_papel`); sigue la tangente de la ruta con la proa como ancla, escala 0,72 → 0,80 (impulso al
  salir de Southampton) → 0,56 → 0,20 (se encoge frente al océano), se detiene en el pecio y en «hundió» aderna 30°,
  baja 48 px y se desvanece en 26 cuadros.
- **Piezas de papel:** reloj de papel 23:40, reloj de intervalo 23:40 → 02:20, iceberg de papel de 220 px en el
  pecio, cinta de profundidad (0 → 3.800 m, 820 px de alto), sellos de goma con tinta desgastada (2.200 A BORDO,
  10 ABR 1912, 14 ABR, 23:40, 3.800 M DE FONDO), fichas de datos con barra roja, tiras rasgadas con texto Archivo
  Black y resaltador amarillo, y botón final SÍGUEME. Todo con `boil` de papel y sombras suaves; viñeta, grano y un
  velo azul de noche (`NOCHE`, q552–586) que oscurece el plano desde la noche del 14 de abril hasta el final.
- **Fotos reales:** 12 tarjetas en blanco y negro con borde blanco irregular de tijera (como `PN.tarjeta_foto`),
  cinta adhesiva y sombra; cada una lleva su pie en IBM Plex Mono: Southampton (reboque, muelle, perfil y salida),
  botes salvavidas, Cherburgo, Queenstown (llegada y partida), iceberg, capitán Smith, primera plana de *The Evening
  World* y la proa del pecio (NOAA). El hundimiento se cuenta con el barco de papel y el mar del mapa, sin imágenes
  de víctimas.
- **Rótulos horneados en el mapa:** nombres de países y mares (REINO UNIDO, IRLANDA, FRANCIA, ESPAÑA, PORTUGAL,
  CANADÁ, ESTADOS UNIDOS, TERRANOVA, GROENLANDIA, OCÉANO ATLÁNTICO NORTE, MAR DEL LABRADOR), las ciudades de la ruta
  (SOUTHAMPTON, CHERBURGO, QUEENSTOWN, PECIO · 41°43′N 49°57′O, NUEVA YORK en grande; FASTNET, CORNER, NANTUCKET y
  AMBROSE en pequeño) y la ruta punteada a lápiz solo en el tramo navegado.

## Audio

- **Voz:** `narracion/titanic_jorge.mp3`, normalizada con `loudnorm` de un pase (objetivo I = −16 LUFS, TP = −1,5 dB,
  LRA = 7; resultado I = −16,3 LUFS, TP −4,5 dB) y ganancia fina de +0,3 dB hasta **−16,0 LUFS** (TP −4,2 dB) en
  `som/narracao_nivel.wav`. Mediana del envolvente de 30 ms en la voz: −18,59 dBFS (p95 −13,73, máx −10,92).
- **Música:** Mixkit **«Silent Descent»** (pista 614), Eugenio Mininni, desde 0,0 s, a **−25,0 LUFS** (TP −10,6 dB)
  con `som_auto.preparar_trilha` (paso alto 45 Hz, paso bajo 11 kHz, compresor suave, fundidos de 0,8 y 2,4 s). Los
  primeros ~41 s son contenidos y ralos, sube hacia los 42 s y se abre a partir de los 49 s: el clímax cae después
  de la voz, en el cierre del plano abierto.
- **Ducking:** sidechain a partir del envolvente de 30 ms de la voz, hasta **−5 dB** mientras se habla (reducción
  media 3,57 dB); la música con ducking queda en −28,0 LUFS integrados.
- **Camas (6):** mar distante (0,0–17,2 s), mar grueso en bucle (16,6–39,2 s), viento frío de la noche del 14 de
  abril (23,2–33,0 s), reloj de campana en la entrada del 23:40 (25,1–27,9 s), tic-tac del intervalo 23:40 → 02:20
  (32,9–38,3 s) y mar calmo del plano abierto y el cierre (38,2–48,0 s). Niveladas por mediana contra la mediana de
  la voz (de −26,0 a −21,5 dB relativos, con fundidos).
- **Efectos:** **144 disparos con 29 archivos reales de Mixkit** (`som/fuentes_mixkit/`), atados a los eventos de
  `previa/_tit_cena.json`: papel que cae, se mueve, se desliza y se arruga; resaltador por palabra
  (`2369_marcador_risca`, 38 disparos: 37 marcadores + la ruta fantasma tracejada); obturador de las 12 tarjetas de
  foto; sellos (`2995_grampeador` + `386_jornal_cai` + `563_tambor_impacto`); trazos (`2368_caneta_assina`); bocina
  del Titanic en las tres salidas (`1654_buzina_distante`); casco (`3076_casco_rangido`); iceberg y corte
  (`2943_ramo_quebra`, `2945_galho_quebra`, `759_vidro_quebra`, `783_impacto_metal`, `498_heartbeat_impact`);
  hundimiento (`1178_afundar_no_mar`); relojes y campana (`1061_relogio_tick`, `1069_sino_hora`); tijera del rasgo;
  whooshes de `empurra`/`recua`/`iris`; cristales de los `flash` y golpe del botón SÍGUEME. Cada efecto se nivela
  por el pico de su envolvente de 30 ms contra la mediana de la voz.
- **Máster:** mezcla (voz + música con ducking + camas + efectos) → I −16,10 LUFS / TP −1,50 dB → ganancia
  +0,10 dB → limitador 4× (192 kHz, ataque 1 ms, suelta 60 ms) → `som/mix.wav` a **−16,0 LUFS / TP −1,8 dBFS**;
  `S.juntar` codifica AAC 256 kb/s y garantiza TP ≤ −1,2 dBTP en el MP4.

Niveles por tallo en el nivel final (`som/som.json`): voz I −15,9 / rms −19,88 / pico −4,11; música con ducking
I −28,0 / −30,99 / −12,07; camas I −35,0 / −38,11 / −14,97; efectos I −26,2 / −30,66 / −3,60; música sin ducking
I −24,9 / −27,90 / −10,51.

### Fuentes Mixkit necesarias para regenerar la mezcla

Los archivos originales de Mixkit **no se incluyen** en el repositorio (su licencia permite usarlos en proyectos, no
redistribuirlos sueltos). Para volver a ejecutar `som_titanic.py --mix`, descárgalos de <https://mixkit.co> (música
en <https://mixkit.co/free-stock-music/>) y déjalos con estos nombres:

- `som/fuentes_mixkit/musica/614_silent_descent.mp3` — «Silent Descent» (pista 614, Eugenio Mininni; Stock Music
  Free License)
- `som/fuentes_mixkit/` — 6 camas (Sound Effects Free License): `1191_mar_distante_hum`,
  `1194_mar_grosso_loop`, `1172_vento_frio`, `1046_relogio_campainha`, `1045_relogio_tic_tac`, `1196_mar_ondas_loop`
- `som/fuentes_mixkit/` — 29 efectos (Sound Effects Free License): `1654_buzina_distante`, `2368_caneta_assina`,
  `2369_marcador_risca`, `2380_papel_movimiento`, `386_jornal_cai`, `1530_papel_desliza`, `2996_papel_amassa_rapido`,
  `1133_camera_shutter`, `2995_grampeador`, `563_tambor_impacto`, `3108_cristal_chime`, `2350_sparkle_whoosh`,
  `3062_magic_sparkle`, `1492_cinematic_whoosh_fast`, `1489_aire_woosh`, `167_sweep_largo_aire`, `2378_tesoura_corta`,
  `2385_papel_arruga`, `1061_relogio_tick`, `1069_sino_hora`, `3076_casco_rangido`, `1178_afundar_no_mar`,
  `783_impacto_metal`, `2945_galho_quebra`, `2943_ramo_quebra`, `759_vidro_quebra`, `498_heartbeat_impact`,
  `2604_deep_air_woosh` y `2632_whoosh_vento` (todos `.mp3`).

La numeración y el nombre descriptivo son los del CDN de Mixkit; si alguno cambia de nombre, ajústalo en
`plano_sfx()` / `plano_camas()` de `ferramentas/som_titanic.py`. La tabla de qué hace cada uno está en
[`referencias/titanic/CREDITOS.md`](referencias/titanic/CREDITOS.md).

### Verificación del archivo final (`entrega/titanic.mp4`)

- 1080×1920, 28 fps, 1344 cuadros, 48,000 s; 91,49 MB (87,25 MiB), vídeo H.264 High yuv420p a 14,98 Mb/s + audio
  AAC-LC 48 kHz estéreo 256 kb/s, 15,25 Mb/s totales; `faststart` (`moov` delante de `mdat`).
- Sonido (ebur128 sobre el AAC del MP4): **I −16,0 LUFS**, LRA 3,1 LU, **TP −1,8 dBTP**; `som_titanic.py --final`
  reporta I −16,00 LUFS / TP −1,80 dBTP, dentro del objetivo (−16 LUFS, TP ≤ −1,2 dBTP). El WAV maestro `som/mix.wav`
  mide I −16,00 LUFS / TP −1,80 dBFS.
- `cena_titanic.py --margens`: 100 capas (9 mundo + 91 tela), `ajustes_texto: []`, ningún objeto del mundo cortado
  o fuera de la zona segura Reels; 89 eventos en `previa/_tit_cena.json` (que `som_titanic.py` expande a 144
  disparos de efectos + 6 camas).
- Hoja de contacto del máster (1 cuadro por segundo): [`previa/_tit_contato_final.jpg`](previa/_tit_contato_final.jpg).
- Hojas de revisión de cuadros sueltos: [`previa/folhas_revisao/`](previa/folhas_revisao/) (`S5-S8_folha1.jpg`,
  11 cuadros de control de la travesía, la noche del 14 de abril y el hundimiento).

## Cómo regenerar

**Requisitos**

1. Python 3 con: `numpy`, `scipy`, `soundfile`, `opencv-python`, `Pillow` (motor de colagem y audio), `edge-tts`
   (solo para regrabar la voz) y `ffmpeg`/`ffprobe` en el `PATH`.
2. El motor de colagem: clona [`paullabs/edit-labs-ai`](https://github.com/paullabs/edit-labs-ai) y apunta
   `EDITLABS_MOTOR` a `<plugin>/motor/colagem`. Si clonas este repo dentro de un directorio que contenga
   `plugins/edit-labs-ai/motor/colagem`, los scripts lo encuentran solos.
3. (Solo para el audio) las fuentes de Mixkit del apartado anterior.

```powershell
$env:PYTHONUTF8 = '1'
$env:EDITLABS_MOTOR = 'C:/ruta/a/edit-labs-ai/plugins/edit-labs-ai/motor/colagem'   # ajusta la ruta
$py = 'python'   # o la ruta del Python con las dependencias

# (opcional) mapa de papel -> cachés en previa/
& $py ferramentas/mapa_titanic.py

# (opcional) regrabar la voz y los tiempos por palabra
& $py narracion/narrar_titanic.py

# escena: comprobación de márgenes y cuadros de inspección
& $py ferramentas/cena_titanic.py --margens
& $py ferramentas/cena_titanic.py --quadros 430,520,560,600,668,675,790,820,850,900,915
& $py ferramentas/folha_quadros.py previa/quadros_tit 10

# vídeo mudo (672 dibujos a 14 fps; tardó ~36 min en esta máquina) -> previa/sem_som.mp4
& $py ferramentas/cena_titanic.py --video

# audio -> som/mix.wav + som/som.json, y mux final -> entrega/titanic.mp4
& $py ferramentas/som_titanic.py --mix --final
```

`cena_titanic.py --quadros` y `--margens` reescriben `previa/_tit_cena.json` con los mismos 89 eventos y
transiciones; `som_titanic.py` lee ese archivo. Si se cambia el guion o los tiempos de la voz, hay que regenerar la
voz, la escena y el audio en ese orden. Las fotos usadas por `pecas_titanic.py` y `cena_titanic.py` están en
`referencias/titanic/_final/` (dentro del episodio, 12 fotos); si no existen ahí, los scripts buscan en
`../referencias/titanic/_final/` de la carpeta del canal.

## Créditos y licencias

La tabla completa (archivo, autor, fuente, licencia y plano en que aparece) está en
[`referencias/titanic/CREDITOS.md`](referencias/titanic/CREDITOS.md).

- **Fotos reales (blanco y negro en el vídeo, 12):** Southampton en 1912 (Spaarnestad Photo, autor desconocido, PD;
  National Maritime Museum, sin restricciones; muelle, autor desconocido, PD; perfil, autor desconocido, PD), bote
  salvavidas con supervivientes (Louis Ogden / NARA 278338, PD), Cherburgo (autor desconocido, PD), Queenstown
  (Spaarnestad Photo / Nationaal Archief, PD; Francis Browne, PD), el iceberg (jefe de camareros del Prinz Adalbert,
  PD), el capitán Edward J. Smith (*The New York Times*, PD), *The Evening World* del 15 de abril de 1912 (PD) y la
  proa del pecio (NOAA / Institute for Exploration / University of Rhode Island, PD). NOAA no patrocina ni avala
  este vídeo.
- **Música:** «Silent Descent» (Mixkit, pista 614, Eugenio Mininni) — Mixkit Stock Music Free License.
- **Efectos y camas:** 29 efectos + 6 camas de Mixkit — Sound Effects Free License (la licencia no exige
  atribución; se acredita igual).
- **Datos y tipografías:** Natural Earth 10m (dominio público); Archivo Black e IBM Plex Mono (SIL OFL), incluidas
  en el kit del motor.
- **Motor y voz:** motor de colagem y texturas de papel [`edit-labs-ai`](https://github.com/paullabs/edit-labs-ai)
  (kit propio); voz sintetizada con Microsoft Edge TTS (`es-MX-JorgeNeural`), guion propio en
  `narracion/narrar_titanic.py`.
