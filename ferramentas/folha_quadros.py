"""Monta folhas de contato a partir dos PNGs de previa/quadros_sib (revisão visual da cena)."""
import sys
from pathlib import Path
from PIL import Image

p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "previa" / "quadros_sib"
fs = sorted(p.glob("*.png"))
print([f.name for f in fs])


def sheet(files, out, cols=5, w=432):
    ims = [Image.open(f).convert("RGB") for f in files]
    h = int(w * 16 / 9)
    rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (cols * w, rows * h), (30, 30, 30))
    for i, im in enumerate(ims):
        im = im.resize((w, h), Image.LANCZOS)
        S.paste(im, ((i % cols) * w, (i // cols) * h))
    S.save(out, quality=88)
    print(out, S.size)


n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
for k in range(0, len(fs), n):
    sheet(fs[k:k + n], p / f"_folha{k // n + 1}.jpg")
