"""Base común de los métodos sobre grafos."""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from plataforma_io.motor.base import Metodo
from plataforma_io.motor.grafos.modelo import Grafo
from plataforma_io.motor.modelos import ErrorValidacion, formatear

INFINITO = "∞"


def distancia(valor: Fraction | None) -> str:
    """Texto de una distancia: el número o ``∞`` si aún no hay camino."""
    return INFINITO if valor is None else formatear(valor)


class MetodoGrafo(Metodo):
    problema: Grafo

    def validar(self) -> list[ErrorValidacion]:
        g = self.problema
        errores: list[ErrorValidacion] = []
        if not g.nodos:
            errores.append(ErrorValidacion("nodos", "El grafo debe tener al menos un nodo."))
        if len(set(g.nodos)) != len(g.nodos):
            errores.append(ErrorValidacion("nodos", "Los nombres de los nodos deben ser únicos."))
        conocidos = set(g.nodos)
        for a in g.aristas:
            if a.origen not in conocidos or a.destino not in conocidos:
                errores.append(
                    ErrorValidacion(
                        "aristas", f"La arista {a.origen}-{a.destino} usa un nodo inexistente."
                    )
                )
        return errores

    def _validar_extremo(
        self, campo: str, valor: str | None, etiqueta: str
    ) -> list[ErrorValidacion]:
        if valor is None:
            return [ErrorValidacion(campo, f"Elija el {etiqueta}.")]
        if valor not in self.problema.nodos:
            return [ErrorValidacion(campo, f"El {etiqueta} «{valor}» no es un nodo del grafo.")]
        return []

    @staticmethod
    def estado_grafo(g: Grafo, **extra: Any) -> dict[str, Any]:
        """``Paso.estado`` de grafos: la red más lo que cada método agrega.

        Claves comunes: ``nodos``, ``aristas`` (``(origen, destino, peso)``), ``dirigido``,
        ``posiciones``, ``origen``, ``destino``. Claves de resaltado que usa el visor:
        ``etiquetas``, ``previos``, ``permanentes``, ``actual``, ``aristas_evaluadas``,
        ``aristas_camino``, ``camino``, ``matriz``, ``k`` y ``cambios``.
        """
        base: dict[str, Any] = {
            "nodos": g.nodos,
            "aristas": tuple((a.origen, a.destino, a.peso) for a in g.aristas),
            "dirigido": g.dirigido,
            "posiciones": g.posiciones_o_circulares(),
            "origen": g.origen,
            "destino": g.destino,
            "etiquetas": None,
            "previos": None,
            "permanentes": frozenset(),
            "actual": None,
            "aristas_evaluadas": (),
            "aristas_camino": (),
            "camino": (),
            "matriz": None,
            "k": None,
            "cambios": (),
        }
        return {**base, **extra}
