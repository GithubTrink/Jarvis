"""Einrichtung der Erkennungsmodelle (model-setup §1.2): U8U8-Quantisierung und SHA-256-Prüfsummen.

Parakeet TDT 0.6B v3 kommt als fp32-ONNX (``istupakov/parakeet-tdt-0.6b-v3-onnx``) und wird hier selbst nach int8
mit U8U8 quantisiert – die veröffentlichten int8-Dateien (U8S8) liefern auf AVX2-CPUs ohne VNNI leeren Text.
Die Prüfsummen werden bei der Einrichtung festgehalten und beim Laden geprüft; zur Laufzeit gibt es keinen Download.
Die Quantisierung braucht das Extra ``einrichtung`` (Paket ``onnx``).
"""

from __future__ import annotations

import hashlib
import json
import shutil
from collections.abc import Callable
from pathlib import Path

PRUEFSUMMEN = "sha256.json"
BEGLEITDATEIEN = ("config.json", "vocab.txt")
MODELLTEILE = ("decoder_joint-model", "encoder-model")


class ModellFehler(RuntimeError):
    """Modelldateien fehlen, sind verändert oder die Einrichtung ist unvollständig."""


def standard_quantisierung() -> Callable[..., None]:
    try:
        from onnxruntime.quantization import quantize_dynamic
    except ImportError as fehler:
        raise ModellFehler("Quantisierung braucht das Extra 'einrichtung' (pip install jarvis[einrichtung])") \
            from fehler
    return quantize_dynamic


def quantisieren(quelle: Path, ziel: Path, quantize: Callable[..., None] | None = None) -> dict[str, str]:
    """fp32-Modell aus ``quelle`` nach ``ziel`` als int8 U8U8; liefert und speichert die Prüfsummen."""
    from onnxruntime.quantization import QuantType

    quantize = quantize or standard_quantisierung()
    ziel.mkdir(parents=True, exist_ok=True)
    for name in BEGLEITDATEIEN:
        shutil.copy(quelle / name, ziel / name)
    for teil in MODELLTEILE:
        quantize(str(quelle / f"{teil}.onnx"), str(ziel / f"{teil}.int8.onnx"), weight_type=QuantType.QUInt8,
                 per_channel=False, op_types_to_quantize=["MatMul", "Gemm"])
    return pruefsummen_schreiben(ziel)


def _sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for stueck in iter(lambda: f.read(1 << 20), b""):
            h.update(stueck)
    return h.hexdigest()


def pruefsummen_schreiben(ordner: Path) -> dict[str, str]:
    summen = {p.name: _sha256(p) for p in sorted(ordner.iterdir()) if p.is_file() and p.name != PRUEFSUMMEN}
    (ordner / PRUEFSUMMEN).write_text(json.dumps(summen, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return summen


def pruefe_modell(ordner: Path) -> None:
    """Wirft ``ModellFehler``, wenn eine bei der Einrichtung festgehaltene Datei fehlt oder abweicht."""
    liste = ordner / PRUEFSUMMEN
    if not liste.is_file():
        raise ModellFehler(f"Prüfsummen fehlen in {ordner} – Einrichtung ausführen")
    summen = json.loads(liste.read_text(encoding="utf-8"))
    for name in (*BEGLEITDATEIEN, *(f"{teil}.int8.onnx" for teil in MODELLTEILE)):
        if name not in summen:  # ein nicht erfasster Teil würde sonst ungeprüft geladen
            raise ModellFehler(f"Prüfsumme fehlt für {name} in {liste} – Einrichtung ausführen")
    for name, erwartet in summen.items():
        pfad = ordner / name
        if not pfad.is_file():
            raise ModellFehler(f"Modelldatei fehlt: {pfad}")
        if _sha256(pfad) != erwartet:
            raise ModellFehler(f"Prüfsumme weicht ab: {pfad}")
