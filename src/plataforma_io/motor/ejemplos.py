"""Ejemplos predefinidos (RF-03). También sirven como casos de referencia en las pruebas."""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

from plataforma_io.motor.base import Metodo
from plataforma_io.motor.grafos.dijkstra import CaminoMasCorto
from plataforma_io.motor.grafos.floyd_warshall import FloydWarshall
from plataforma_io.motor.grafos.flujo_maximo import FlujoMaximo
from plataforma_io.motor.grafos.kruskal import Kruskal
from plataforma_io.motor.grafos.modelo import Arista, Grafo
from plataforma_io.motor.grafos.prim import Prim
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


def grafo_dijkstra() -> Grafo:
    """Red no dirigida de seis nodos (ejemplo clásico): la ruta A→E más corta mide 20."""
    pesos = [
        ("A", "B", 7), ("A", "C", 9), ("A", "F", 14), ("B", "C", 10), ("B", "D", 15),
        ("C", "D", 11), ("C", "F", 2), ("D", "E", 6), ("E", "F", 9),
    ]  # fmt: skip
    return Grafo(
        nodos=("A", "B", "C", "D", "E", "F"),
        aristas=tuple(Arista(o, d, Fraction(w)) for o, d, w in pesos),
        origen="A",
        destino="E",
        posiciones=((100, 300), (300, 120), (330, 330), (620, 130), (880, 300), (560, 480)),
    )


def grafo_floyd() -> Grafo:
    """Red dirigida de cuatro nodos con una arista negativa y sin ciclos negativos."""
    pesos = [("A", "C", -2), ("C", "D", 2), ("D", "B", -1), ("B", "A", 4), ("B", "C", 3)]
    return Grafo(
        nodos=("A", "B", "C", "D"),
        aristas=tuple(Arista(o, d, Fraction(w)) for o, d, w in pesos),
        dirigido=True,
        origen="B",
        destino="D",
        posiciones=((150, 150), (150, 450), (800, 150), (800, 450)),
    )


def grafo_arbol() -> Grafo:
    """Red no dirigida de siete nodos (ejemplo clásico): el árbol de expansión mínima pesa 39."""
    pesos = [
        ("A", "B", 7), ("A", "D", 5), ("B", "C", 8), ("B", "D", 9), ("B", "E", 7), ("C", "E", 5),
        ("D", "E", 15), ("D", "F", 6), ("E", "F", 8), ("E", "G", 9), ("F", "G", 11),
    ]  # fmt: skip
    return Grafo(
        nodos=tuple("ABCDEFG"),
        aristas=tuple(Arista(o, d, Fraction(w)) for o, d, w in pesos),
        origen="A",
        posiciones=(
            (120, 200),
            (350, 90),
            (680, 90),
            (230, 360),
            (520, 250),
            (400, 520),
            (780, 430),
        ),
    )


def grafo_flujo() -> Grafo:
    """Red de CLRS (seis nodos): el flujo máximo de S a T es 23."""
    capacidades = [
        ("S", "A", 16), ("S", "B", 13), ("A", "C", 12), ("B", "A", 4), ("B", "D", 14),
        ("C", "B", 9), ("C", "T", 20), ("D", "C", 7), ("D", "T", 4),
    ]  # fmt: skip
    return Grafo(
        nodos=("S", "A", "B", "C", "D", "T"),
        aristas=tuple(Arista(o, d, Fraction(c)) for o, d, c in capacidades),
        dirigido=True,
        origen="S",
        destino="T",
        posiciones=((80, 300), (330, 130), (330, 470), (650, 130), (650, 470), (920, 300)),
    )


EJEMPLOS: dict[str, Callable[[], Metodo]] = {
    "noroeste": lambda: EsquinaNoroeste(transporte_clasico()),
    "vogel": lambda: Vogel(transporte_clasico()),
    "dijkstra": lambda: CaminoMasCorto(grafo_dijkstra()),
    "floyd_warshall": lambda: FloydWarshall(grafo_floyd()),
    "flujo_maximo": lambda: FlujoMaximo(grafo_flujo()),
    "kruskal": lambda: Kruskal(grafo_arbol()),
    "prim": lambda: Prim(grafo_arbol()),
    "simplex": lambda: Simplex(lineal_clasico()),
    "dos_fases": lambda: DosFases(lineal_dos_fases()),
}
