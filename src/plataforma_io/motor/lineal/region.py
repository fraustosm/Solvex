"""Región factible de un problema de dos variables (RF-16), con aritmética exacta."""

from __future__ import annotations

from fractions import Fraction
from functools import cmp_to_key
from itertools import combinations

from plataforma_io.motor.lineal.problema import ProblemaLineal, Relacion

Punto = tuple[Fraction, Fraction]
Recta = tuple[Fraction, Fraction, Fraction]  # a·x + b·y = c


def _factible(
    x: Fraction, y: Fraction, restricciones: list[tuple[Fraction, Fraction, Relacion, Fraction]]
) -> bool:
    for a, b, rel, c in restricciones:
        valor = a * x + b * y
        if rel is Relacion.MENOR_IGUAL and valor > c:
            return False
        if rel is Relacion.MAYOR_IGUAL and valor < c:
            return False
        if rel is Relacion.IGUAL and valor != c:
            return False
    return True


def _vertices(
    restricciones: list[tuple[Fraction, Fraction, Relacion, Fraction]],
) -> list[Punto]:
    rectas: list[Recta] = [(a, b, c) for a, b, _, c in restricciones]
    encontrados: set[Punto] = set()
    for (a1, b1, c1), (a2, b2, c2) in combinations(rectas, 2):
        det = a1 * b2 - a2 * b1
        if det == 0:
            continue
        x, y = (c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det
        if _factible(x, y, restricciones):
            encontrados.add((x, y))
    return list(encontrados)


def _ordenar(vertices: list[Punto]) -> list[Punto]:
    """Orden antihorario alrededor del centroide, con productos cruzados exactos."""
    if len(vertices) < 3:
        return sorted(vertices)
    cx = sum((v[0] for v in vertices), Fraction(0)) / len(vertices)
    cy = sum((v[1] for v in vertices), Fraction(0)) / len(vertices)

    def mitad(v: Punto) -> int:
        dx, dy = v[0] - cx, v[1] - cy
        return 0 if (dy > 0 or (dy == 0 and dx > 0)) else 1

    def comparar(u: Punto, v: Punto) -> int:
        if mitad(u) != mitad(v):
            return mitad(u) - mitad(v)
        cruz = (u[0] - cx) * (v[1] - cy) - (u[1] - cy) * (v[0] - cx)
        return -1 if cruz > 0 else (1 if cruz < 0 else 0)

    return sorted(vertices, key=cmp_to_key(comparar))


def calcular_region(problema: ProblemaLineal) -> dict[str, object] | None:
    """Polígono factible (recortado si no está acotado) y rectas de las restricciones.

    Devuelve ``None`` si el problema no tiene exactamente dos variables. Las claves son
    ``vertices`` (en orden antihorario), ``rectas`` (``a, b, relación, c`` de cada restricción) y
    ``acotada`` (``False`` si hubo que recortar la región con una caja).
    """
    if problema.n_variables != 2:
        return None
    uno, cero = Fraction(1), Fraction(0)
    rectas = [
        (r.coeficientes[0], r.coeficientes[1], r.relacion, r.lado_derecho)
        for r in problema.restricciones
    ]
    base = [
        *rectas,
        (uno, cero, Relacion.MAYOR_IGUAL, cero),
        (cero, uno, Relacion.MAYOR_IGUAL, cero),
    ]
    vertices = _vertices(base)
    acotada = True
    if vertices:
        limite = 2 * max(uno, *(abs(c) for v in vertices for c in v))
        caja = [
            *base,
            (uno, cero, Relacion.MENOR_IGUAL, limite),
            (cero, uno, Relacion.MENOR_IGUAL, limite),
        ]
        con_caja = _vertices(caja)
        # Si la caja agrega vértices, la región original se extiende al infinito.
        acotada = set(con_caja) == set(vertices)
        vertices = con_caja
    return {
        "vertices": tuple(_ordenar(vertices)),
        "rectas": tuple(rectas),
        "acotada": acotada,
    }
