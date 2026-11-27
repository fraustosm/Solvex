"""Notación matemática tipográfica: convierte el texto de los pasos en HTML enriquecido de Qt.

Los métodos escriben sus explicaciones en texto con símbolos Unicode (``x₁₂``, ``aᵢ′``, ``3/2``,
``Σᵢ``). Para mostrarlas con tipografía matemática (variables en cursiva, subíndices y
superíndices reales, fracciones con numerador y denominador y espaciado de los operadores) se
transforman aquí en el subconjunto de HTML que entiende Qt, tanto para la pantalla como para el
PDF exportado. Este módulo no depende de Qt, por lo que se prueba sin interfaz.

Reglas (solo se tocan patrones matemáticos inequívocos, nunca palabras del texto):

* una letra seguida de subíndices (``x₁``, ``cᵢⱼ``) → ``<i>x</i><sub>1</sub>``; ``Σ`` queda recta;
* una letra seguida de superíndices (``D⁰``) o de ``^n`` → ``<i>D</i><sup>0</sup>``;
* ``p(``, ``d(``, ``w(``, ``f(``, ``c(`` → la letra en cursiva, como símbolo de función;
* ``θ`` y ``δ`` en cursiva; ``Z`` y ``W`` (función objetivo) en cursiva en programación lineal;
* ``n/d`` entre números → fracción con numerador elevado y denominador bajado (no en redes,
  donde ``12/16`` es «flujo/capacidad» y no un cociente);
* los saltos de línea y la sangría se conservan.
"""

from __future__ import annotations

import html
import re

FAMILIA_LINEAL = "Programación lineal"
FAMILIA_TRANSPORTE = "Transporte"
FAMILIA_GRAFOS = "Redes y grafos"

_SUBINDICES = {
    **{c: str(i) for i, c in enumerate("₀₁₂₃₄₅₆₇₈₉")},
    "ᵢ": "i", "ⱼ": "j", "ₖ": "k", "ₙ": "n", "ₘ": "m",
}  # fmt: skip
_SUPERINDICES = {c: str(i) for i, c in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")}
_LETRAS_SUB = "ᵢⱼₖₙₘ"

_RE_SUB = re.compile(r"(?<![A-Za-zÁ-ú])([A-Za-zΣαβγδθλμπσφ])([₀-₉ᵢⱼₖₙₘ]+)")
_RE_SUP = re.compile(r"(?<![A-Za-zÁ-ú])([A-Za-z])([⁰¹²³⁴⁵⁶⁷⁸⁹]+)")
_RE_CARET = re.compile(r"(?<![A-Za-zÁ-ú])([A-Za-z])\^(\d+)")
_RE_FUNCION = re.compile(r"(?<![\w>])([dpwfc])\(")
_RE_GRIEGAS = re.compile(r"([θδ])")
_RE_OBJETIVO = re.compile(r"(?<![\w>])([ZW])(?![\w])")
_RE_FRACCION = re.compile(r"(?<![\w/.,])(\d+)/(\d+)(?![\w/])")


def _subindice(m: re.Match[str]) -> str:
    letra, indices = m.group(1), m.group(2)
    base = letra if letra == "Σ" else f"<i>{letra}</i>"
    texto = "".join(_SUBINDICES[c] for c in indices)
    if indices[0] in _LETRAS_SUB:
        texto = f"<i>{texto}</i>"
    return f"{base}<sub>{texto}</sub>"


def _superindice(m: re.Match[str]) -> str:
    return f"<i>{m.group(1)}</i><sup>{''.join(_SUPERINDICES[c] for c in m.group(2))}</sup>"


def _fraccion(m: re.Match[str]) -> str:
    return f"<sup>{m.group(1)}</sup>&#8260;<sub>{m.group(2)}</sub>"


def _linea(linea: str, familia: str) -> str:
    sangria = len(linea) - len(linea.lstrip(" "))
    t = html.escape(linea.lstrip(" "), quote=False)
    t = _RE_SUB.sub(_subindice, t)
    t = _RE_SUP.sub(_superindice, t)
    t = _RE_CARET.sub(lambda m: f"<i>{m.group(1)}</i><sup>{m.group(2)}</sup>", t)
    t = _RE_FUNCION.sub(lambda m: f"<i>{m.group(1)}</i>(", t)
    t = _RE_GRIEGAS.sub(lambda m: f"<i>{m.group(1)}</i>", t)
    if familia == FAMILIA_LINEAL:
        t = _RE_OBJETIVO.sub(lambda m: f"<i>{m.group(1)}</i>", t)
    if familia != FAMILIA_GRAFOS:
        t = _RE_FRACCION.sub(_fraccion, t)
    return "&nbsp;" * sangria + t


def a_html(texto: str, familia: str = "") -> str:
    """HTML (subconjunto de Qt) con la tipografía matemática de ``texto``.

    ``familia`` es una de las constantes ``FAMILIA_*`` (o vacío): cambia qué patrones se tratan
    como matemáticos (por ejemplo, ``Z`` solo es la función objetivo en programación lineal y las
    barras de ``12/16`` solo son fracciones fuera de las redes).
    """
    return "<br>".join(_linea(linea, familia) for linea in texto.split("\n"))
