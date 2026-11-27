"""Notación y nombres comunes de los métodos de transporte (textos de los pasos)."""

from __future__ import annotations

from plataforma_io.motor.transporte.problema import ProblemaTransporte

_SUBINDICES = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

MODELO_TRANSPORTE = (
    "Modelo: minimizar Z = Σᵢ Σⱼ cᵢⱼ·xᵢⱼ  sujeto a  Σⱼ xᵢⱼ = aᵢ (i = 1…m),  "
    "Σᵢ xᵢⱼ = bⱼ (j = 1…n),  xᵢⱼ ≥ 0."
)


def sub(n: int) -> str:
    """Subíndice Unicode de un entero: ``12`` → ``₁₂``."""
    return str(n).translate(_SUBINDICES)


def var(letra: str, i: int, j: int | None = None) -> str:
    """Variable con subíndices base 1: ``x₂₃``; con índices de dos cifras, ``x(10,2)``."""
    if j is None:
        return f"{letra}{sub(i)}"
    if i < 10 and j < 10:
        return f"{letra}{sub(i)}{sub(j)}"
    return f"{letra}({i},{j})"


def nombre_origen(prob: ProblemaTransporte, i: int) -> str:
    """``O3``; con ``*`` si es el origen ficticio agregado al balancear."""
    return f"O{i + 1}" + ("*" if prob.ficticio_origen and i == len(prob.oferta) - 1 else "")


def nombre_destino(prob: ProblemaTransporte, j: int) -> str:
    """``D2``; con ``*`` si es el destino ficticio agregado al balancear."""
    return f"D{j + 1}" + ("*" if prob.ficticio_destino and j == len(prob.demanda) - 1 else "")


def nota_ficticio(prob: ProblemaTransporte) -> str:
    return (
        " Los orígenes o destinos ficticios se marcan con *."
        if (prob.ficticio_origen or prob.ficticio_destino)
        else ""
    )
