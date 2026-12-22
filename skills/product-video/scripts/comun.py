"""Lo que comparten voz.py, grabador.py y montaje.py: proyecto, guion y claves.

Un proyecto es una carpeta de HyperFrames (`videos/<proyecto>/`, con
`hyperframes.json`) cuyo STORYBOARD.md tiene un bloque por escena:

    ## Frame 27 — Promociones
    - src: compositions/frames/27-promociones.html
    - voiceover: "Creas promociones con fecha de inicio y de fin, …"
    - section: Promociones      (opcional: texto de la barra de la ventana)
    - lead: 1.5                 (opcional: segundos antes de que hable la voz)

Una escena muda lleva `duration: 4` (segundos de contenido) en vez de `voiceover`.

El STORYBOARD es la única fuente del texto, del `lead` y de la sección: el
grabador y el montaje leen lo mismo, así que la voz, el vídeo y la cámara
cuadran sin copiar números entre archivos.
"""

import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEAD, TAIL = 0.35, 0.75  # silencio antes de la voz y después, en cada escena


def norm(t: str) -> str:
    """Palabra sin tildes, mayúsculas ni puntuación, para casar con la locución.
    ElevenLabs pega los signos a la palabra: «¿Sabes», «pedido?», «"tarifa"»."""
    t = unicodedata.normalize("NFD", t.lower())
    return re.sub(
        r"[^a-z0-9ñ]", "", "".join(c for c in t if unicodedata.category(c) != "Mn")
    )


def proyecto(arg: str) -> Path:
    root = Path(arg).resolve()
    if not (root / "hyperframes.json").exists():
        sys.exit(f"{root} no es un proyecto de HyperFrames (falta hyperframes.json)")
    return root


def duracion_muda(sid: str, voice: str | None, seconds: str | None) -> float | None:
    """Segundos de una escena muda; None si la escena lleva voz."""
    if (voice is None) == (seconds is None):
        raise ValueError(f"{sid}: indica voiceover o, si es muda, duration")
    if voice is not None:
        if not voice.strip('" '):
            raise ValueError(f"{sid}: voiceover vacío; para una muda usa duration")
        return None
    if not 0 < float(seconds) < math.inf:
        raise ValueError(f"{sid}: duration debe ser finito y positivo")
    return float(seconds)


def escenas(root: Path) -> dict[str, dict]:
    """{id: {title, src, voiceover, duration, section, lead}}, en orden de guion."""
    text = (root / "STORYBOARD.md").read_text()
    out = {}
    for m in re.finditer(
        r"^## Frame (\d+) — (.+?)\n(.*?)(?=^## |\Z)", text, re.S | re.M
    ):
        sid, body = f"{int(m.group(1)):02d}", m.group(3)

        def field(name: str, body: str = body) -> str | None:
            f = re.search(rf"^- {name}: (.+)$", body, re.M)
            return f.group(1).strip() if f else None

        if sid in out:
            raise ValueError(f"Frame duplicado: {sid}")
        src = field("src")
        path = Path(src or "")
        if (
            not src
            or path.is_absolute()
            or ".." in path.parts
            or path.parts[:2] != ("compositions", "frames")
            or path.suffix != ".html"
        ):
            raise ValueError(
                f"{sid}: src debe ser un .html dentro de compositions/frames/"
            )
        if any(v["src"] == src for v in out.values()):
            raise ValueError(f"src duplicado: {src}")
        voice = field("voiceover")
        duration = duracion_muda(sid, voice, field("duration"))
        lead = float(field("lead") or LEAD)
        if not math.isfinite(lead) or lead < 0:
            raise ValueError(f"{sid}: lead debe ser finito y no negativo")
        out[sid] = {
            "title": m.group(2).strip(),
            "src": field("src"),
            "voiceover": voice.strip('"') if voice else None,
            "duration": duration,
            "section": field("section"),
            "lead": lead,
        }
    if len(out) != len(re.findall(r"^## Frame\b", text, re.M)):
        raise ValueError("Hay un encabezado Frame no válido: usa ## Frame N — Título")
    if not out:
        raise ValueError("STORYBOARD.md no contiene frames válidos")
    return out


def locucion(root: Path) -> dict[str, dict]:
    """Tiempos de cada escena: los de `vo.json` y, en las mudas, su `duration`."""
    path = root / "assets" / "vo" / "vo.json"
    vo = json.loads(path.read_text()) if path.exists() else {}
    for sid, scene in escenas(root).items():
        if scene["duration"]:
            vo[sid] = {"text": None, "duration_s": scene["duration"], "words": []}
    return vo


def firma_voz(vo: dict, lead: float) -> str:
    """Huella de lo que fija el tiempo de una toma: las palabras de la voz y el
    `lead`. El grabador la guarda en el JSON de la toma y el montaje la compara:
    una toma grabada con otra voz (texto o velocidad) no se monta."""
    data = {
        "words": vo.get("words", []),
        "lead": lead,
        "provider": vo.get("provider"),
        "speed": vo.get("speed"),
        "duration_s": vo.get("duration_s"),
        "text": vo.get("text"),
    }
    return hashlib.sha1(json.dumps(data).encode()).hexdigest()[:10]


def credenciales(root: Path) -> None:
    """Variables del entorno o, si faltan, de `<proyecto>/.env.local` (fuera de
    git según la configuración del repo). `CLAVE=valor` o `export CLAVE=valor`, una por
    línea; el entorno manda."""
    path = root / ".env.local"
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Z_][A-Z0-9_]*)=(.*)$", line)
            if m:
                os.environ.setdefault(m.group(1), m.group(2).strip().strip("'\""))
