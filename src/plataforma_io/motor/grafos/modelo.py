"""Modelo de grafo: nodos, aristas con peso, dirección y datos de partida/llegada."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from plataforma_io.motor.modelos import a_fraccion

ANCHO_ESCENA = 1000.0  # el dibujo y el editor usan una escena de 1000 × 600 unidades
ALTO_ESCENA = 600.0
MAX_NODOS = 30  # límite del documento de diseño (sección 5.3)

Posicion = tuple[float, float]


def nombre_nodo(i: int) -> str:
    """Nombre automático del nodo ``i`` (base 0): A, B, …, Z, AA, AB, …"""
    texto = ""
    i += 1
    while i > 0:
        i, resto = divmod(i - 1, 26)
        texto = chr(65 + resto) + texto
    return texto


def disposicion_circular(n: int) -> tuple[Posicion, ...]:
    """Posiciones de ``n`` nodos sobre una elipse centrada en la escena (el primero, arriba)."""
    cx, cy = ANCHO_ESCENA / 2, ALTO_ESCENA / 2
    rx, ry = ANCHO_ESCENA * 0.38, ALTO_ESCENA * 0.38
    if n == 1:
        return ((cx, cy),)
    return tuple(
        (cx + rx * math.sin(2 * math.pi * k / n), cy - ry * math.cos(2 * math.pi * k / n))
        for k in range(n)
    )


@dataclass(frozen=True)
class Arista:
    origen: str
    destino: str
    peso: Fraction  # peso, distancia o capacidad según el método


@dataclass(frozen=True)
class Grafo:
    """Red ponderada.

    ``origen`` y ``destino`` son los nodos de partida y llegada que piden algunos métodos
    (camino más corto, fuente y sumidero del flujo máximo, nodo inicial de Prim).
    ``posiciones`` (una por nodo, en la escena de 1000 × 600) solo sirve para dibujar: no
    interviene en la igualdad ni en ningún cálculo.
    """

    nodos: tuple[str, ...]
    aristas: tuple[Arista, ...]
    dirigido: bool = False
    origen: str | None = None
    destino: str | None = None
    posiciones: tuple[Posicion, ...] = field(default=(), compare=False)

    def posiciones_o_circulares(self) -> tuple[Posicion, ...]:
        if len(self.posiciones) == len(self.nodos):
            return self.posiciones
        return disposicion_circular(len(self.nodos))

    def adyacencia(self) -> dict[str, list[tuple[str, Fraction]]]:
        """Para cada nodo, sus ``(vecino, peso)`` salientes (ambos sentidos si no es dirigido).

        Las aristas conservan el orden en que se declararon, de modo que los recorridos y los
        desempates de los algoritmos son reproducibles.
        """
        ady: dict[str, list[tuple[str, Fraction]]] = {v: [] for v in self.nodos}
        for a in self.aristas:
            if a.origen not in ady or a.destino not in ady:
                continue
            ady[a.origen].append((a.destino, a.peso))
            if not self.dirigido and a.origen != a.destino:
                ady[a.destino].append((a.origen, a.peso))
        return ady

    # ------------------------------------------------------------------ matriz de adyacencia
    @classmethod
    def desde_matriz(
        cls,
        matriz: Sequence[Sequence[Any]],
        nombres: Sequence[str] | None = None,
        dirigido: bool = False,
    ) -> Grafo:
        """Grafo equivalente a una matriz de adyacencia con pesos (RF-22).

        Una entrada ``None`` o ``""`` significa «sin arista»; cualquier número fuera de la
        diagonal (incluido 0) es el peso de la arista; la diagonal se ignora. En un grafo no
        dirigido la matriz debe ser simétrica. Lanza ``ValueError`` si no es cuadrada o si no
        cumple esa simetría.
        """
        n = len(matriz)
        if n == 0 or any(len(fila) != n for fila in matriz):
            raise ValueError("La matriz de adyacencia debe ser cuadrada y no estar vacía.")
        if nombres is None:
            nombres = [nombre_nodo(i) for i in range(n)]
        if len(nombres) != n or len(set(nombres)) != n:
            raise ValueError("Los nombres de los nodos deben ser únicos y uno por fila.")

        def valor(x: Any) -> Fraction | None:
            if x is None or (isinstance(x, str) and x.strip() in ("", "∞", "inf", "-")):
                return None
            return a_fraccion(x)

        pesos = [[valor(x) for x in fila] for fila in matriz]
        aristas: list[Arista] = []
        for i in range(n):
            for j in range(n):
                w = pesos[i][j]
                if i == j or w is None:
                    continue
                if not dirigido:
                    if pesos[j][i] != w:
                        raise ValueError(
                            f"La matriz no es simétrica en ({nombres[i]}, {nombres[j]}): un grafo "
                            "no dirigido necesita el mismo peso en ambos sentidos."
                        )
                    if j < i:
                        continue
                aristas.append(Arista(nombres[i], nombres[j], w))
        return cls(tuple(nombres), tuple(aristas), dirigido, posiciones=disposicion_circular(n))

    def a_matriz(self) -> list[list[Fraction | None]]:
        """Matriz de adyacencia con pesos (``None`` = sin arista; la diagonal queda en ``None``)."""
        indice = {v: i for i, v in enumerate(self.nodos)}
        n = len(self.nodos)
        m: list[list[Fraction | None]] = [[None] * n for _ in range(n)]
        for a in self.aristas:
            i, j = indice[a.origen], indice[a.destino]
            if m[i][j] is None or a.peso < m[i][j]:  # type: ignore[operator]
                m[i][j] = a.peso
            if not self.dirigido and (m[j][i] is None or a.peso < m[j][i]):  # type: ignore[operator]
                m[j][i] = a.peso
        return m

    # ------------------------------------------------------------------ persistencia
    def a_dict(self) -> dict[str, Any]:
        """Representación serializable (fracciones como texto) para guardar en JSON."""
        return {
            "nodos": list(self.nodos),
            "aristas": [[a.origen, a.destino, str(a.peso)] for a in self.aristas],
            "dirigido": self.dirigido,
            "origen": self.origen,
            "destino": self.destino,
            "posiciones": [list(p) for p in self.posiciones],
        }

    @classmethod
    def desde_dict(cls, datos: dict[str, Any]) -> Grafo:
        nodos = tuple(str(v) for v in datos["nodos"])
        return cls(
            nodos=nodos,
            aristas=tuple(Arista(str(o), str(d), a_fraccion(w)) for o, d, w in datos["aristas"]),
            dirigido=bool(datos.get("dirigido", False)),
            origen=datos.get("origen"),
            destino=datos.get("destino"),
            posiciones=tuple((float(x), float(y)) for x, y in datos.get("posiciones", [])),
        )
