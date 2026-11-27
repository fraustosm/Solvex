"""Ejemplos predefinidos (RF-03). También sirven como casos de referencia en las pruebas."""

from __future__ import annotations

from collections.abc import Callable

from plataforma_io.motor.base import Metodo
from plataforma_io.motor.lineal.dos_fases import DosFases
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.lineal.simplex import Simplex
from plataforma_io.motor.transporte.noroeste import EsquinaNoroeste
from plataforma_io.motor.transporte.problema import ProblemaTransporte
from plataforma_io.motor.transporte.vogel import Vogel


def transporte_clasico() -> ProblemaTransporte:
    """3 orígenes y 4 destinos, balanceado (oferta y demanda suman 50)."""
    return ProblemaTransporte.desde_numeros(
        oferta=[15, 25, 10],
        demanda=[5, 15, 15, 15],
        costos=[[10, 0, 20, 11], [12, 7, 9, 20], [0, 14, 16, 18]],
    )


def lineal_clasico() -> ProblemaLineal:
    """Problema de Wyndor Glass (Hillier): óptimo x = (2, 6), Z = 36."""
    return ProblemaLineal.desde_numeros(
        True,
        [3, 5],
        [([1, 0], "<=", 4), ([0, 2], "<=", 12), ([3, 2], "<=", 18)],
    )


def lineal_dos_fases() -> ProblemaLineal:
    """Terapia de radiación (Hillier): restricciones ≤, = y ≥; óptimo x = (15/2, 9/2), Z = 21/4."""
    return ProblemaLineal.desde_numeros(
        False,
        ["0.4", "0.5"],
        [(["0.3", "0.1"], "<=", "2.7"), (["0.5", "0.5"], "=", 6), (["0.6", "0.4"], ">=", 6)],
    )


EJEMPLOS: dict[str, Callable[[], Metodo]] = {
    "noroeste": lambda: EsquinaNoroeste(transporte_clasico()),
    "vogel": lambda: Vogel(transporte_clasico()),
    "simplex": lambda: Simplex(lineal_clasico()),
    "dos_fases": lambda: DosFases(lineal_dos_fases()),
}
