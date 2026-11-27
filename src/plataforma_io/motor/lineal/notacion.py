"""Notación matemática común a los métodos de programación lineal (textos de los pasos)."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from plataforma_io.motor.modelos import formatear
from plataforma_io.motor.transporte.notacion import sub

MENOS = "−"


def nombre_x(j: int) -> str:
    """Variable de decisión, índice base 0: ``x₁``."""
    return f"x{sub(j + 1)}"


def nombre_s(k: int) -> str:
    """Variable de holgura de la restricción ``k`` (base 0): ``s₁``."""
    return f"s{sub(k + 1)}"


def nombre_e(k: int) -> str:
    """Variable de exceso de la restricción ``k`` (base 0) de tipo ≥: ``e₁``."""
    return f"e{sub(k + 1)}"


def nombre_a(k: int) -> str:
    """Variable artificial de la restricción ``k`` (base 0): ``a₁``."""
    return f"a{sub(k + 1)}"


def numero(valor: Fraction) -> str:
    """Número con el signo matemático ``−``; las fracciones se muestran como ``3/2``."""
    return formatear(valor).replace("-", MENOS)


def numero_p(valor: Fraction) -> str:
    """Como ``numero`` pero entre paréntesis si es una fracción (para divisiones: ``(3/10)``)."""
    texto = numero(valor)
    return f"({texto})" if "/" in texto else texto


def polinomio(coeficientes: Sequence[Fraction], nombres: Sequence[str]) -> str:
    """``3x₁ − x₂ + 5/2x₃``; devuelve ``0`` si todos los coeficientes son nulos."""
    texto = ""
    for c, nombre in zip(coeficientes, nombres, strict=True):
        if c == 0:
            continue
        magnitud = abs(c)
        cuerpo = nombre if magnitud == 1 else f"{formatear(magnitud)}{nombre}"
        if not texto:
            texto = cuerpo if c > 0 else f"{MENOS}{cuerpo}"
        else:
            texto += f" + {cuerpo}" if c > 0 else f" {MENOS} {cuerpo}"
    return texto or "0"
