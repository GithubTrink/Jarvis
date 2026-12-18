"""Einfache Formeln im Fließtext (``$x^2 - 5x + 6 = 0$``) als Unicode; Anzeigeformeln setzt ``formel.py``."""

from __future__ import annotations

import re

_INLINE = re.compile(r"(?<![\\$])\$(?=\S)([^$\n]{1,200}?)(?<=\S)\$(?![\d$])")
_SYMBOLE = {
    "pm": "±", "mp": "∓", "neq": "≠", "ne": "≠", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "approx": "≈",
    "cdot": "·", "times": "×", "div": "÷", "infty": "∞", "to": "→", "rightarrow": "→", "Rightarrow": "⇒",
    "in": "∈", "sum": "∑", "int": "∫", "pi": "π", "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ",
    "Delta": "Δ", "epsilon": "ε", "theta": "θ", "lambda": "λ", "mu": "μ", "sigma": "σ", "phi": "φ", "omega": "ω",
    "Omega": "Ω", "ldots": "…", "dots": "…", "degree": "°", "circ": "°",
}
_HOCH = str.maketrans("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")
_TIEF = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")


def _gruppe(text: str, i: int) -> tuple[str, int]:
    """Ein Argument ab ``i``: ``{…}`` (ohne Klammern) oder ein einzelnes Zeichen."""
    if i < len(text) and text[i] == "{":
        tiefe = 0
        for j in range(i, len(text)):
            tiefe += (text[j] == "{") - (text[j] == "}")
            if tiefe == 0:
                return text[i + 1:j], j + 1
        return text[i + 1:], len(text)
    return text[i:i + 1], i + 1


def _umsetzen(text: str) -> str:
    aus: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+)", text[i:])
            if not m:
                aus.append(text[i + 1:i + 2])  # \, \; \% …
                i += 2
                continue
            name, i = m.group(1), i + m.end()
            if name == "frac":
                a, i = _gruppe(text, i)
                b, i = _gruppe(text, i)
                a, b = _umsetzen(a), _umsetzen(b)
                aus.append(f"{a}/{b}" if len(a) + len(b) <= 3 else f"({a})/({b})")
            elif name == "sqrt":
                a, i = _gruppe(text, i)
                a = _umsetzen(a)
                aus.append("√" + (a if len(a) == 1 else f"({a})"))
            elif name in ("text", "mathrm", "mathbf", "operatorname"):
                a, i = _gruppe(text, i)
                aus.append(_umsetzen(a))
            elif name in ("left", "right", "quad", "qquad"):
                aus.append(" " if name.endswith("quad") else "")
            else:
                aus.append(_SYMBOLE.get(name, name))
        elif c in "^_":
            a, i = _gruppe(text, i + 1)
            a = _umsetzen(a)
            tabelle = _HOCH if c == "^" else _TIEF
            if a and all(ord(z) in tabelle for z in a):
                aus.append(a.translate(tabelle))
            else:
                aus.append(f"{c}{a}" if len(a) <= 1 else f"{c}({a})")
        elif c in "{}":
            i += 1
        else:
            aus.append(c)
            i += 1
    return "".join(aus)


def inline_formeln(text: str) -> str:
    """Ersetzt ``$…$`` im Text durch lesbares Unicode; Text ohne Formeln bleibt unverändert."""
    if "$" not in text:
        return text
    return _INLINE.sub(lambda m: _umsetzen(m.group(1)).strip(), text)
