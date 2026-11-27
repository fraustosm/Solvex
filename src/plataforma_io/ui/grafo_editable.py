"""Grafo editable por el usuario (sin Qt): nodos con posición, aristas con peso y dirección."""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.modelo import (
    ALTO_ESCENA,
    ANCHO_ESCENA,
    MAX_NODOS,
    Arista,
    Grafo,
    Posicion,
    nombre_nodo,
)


class GrafoEditable:
    """Modelo del editor: crea, mueve y elimina nodos y aristas (RF-21).

    Las aristas no se duplican: en un grafo dirigido ``A→B`` y ``B→A`` son distintas; en uno no
    dirigido ``A-B`` y ``B-A`` son la misma. Agregar una arista que ya existe cambia su peso.
    No se admiten lazos (una arista de un nodo a sí mismo).
    """

    def __init__(self, dirigido: bool = False) -> None:
        self.nodos: dict[str, Posicion] = {}
        self.aristas: list[tuple[str, str, Fraction]] = []
        self.dirigido = dirigido

    # ------------------------------------------------------------------ nodos
    def nombre_libre(self) -> str:
        i = 0
        while nombre_nodo(i) in self.nodos:
            i += 1
        return nombre_nodo(i)

    def agregar_nodo(self, x: float, y: float, nombre: str | None = None) -> str:
        if len(self.nodos) >= MAX_NODOS:
            raise ValueError(f"El grafo admite hasta {MAX_NODOS} nodos.")
        nombre = self.nombre_libre() if nombre is None else nombre.strip()
        self._validar_nombre(nombre)
        self.nodos[nombre] = self._acotar(x, y)
        return nombre

    def mover_nodo(self, nombre: str, x: float, y: float) -> None:
        self.nodos[nombre] = self._acotar(x, y)

    def renombrar_nodo(self, viejo: str, nuevo: str) -> None:
        nuevo = nuevo.strip()
        if nuevo == viejo:
            return
        self._validar_nombre(nuevo)
        self.nodos = {(nuevo if v == viejo else v): pos for v, pos in self.nodos.items()}
        self.aristas = [
            (nuevo if o == viejo else o, nuevo if d == viejo else d, w) for o, d, w in self.aristas
        ]

    def eliminar_nodo(self, nombre: str) -> None:
        del self.nodos[nombre]
        self.aristas = [(o, d, w) for o, d, w in self.aristas if nombre not in (o, d)]

    # ------------------------------------------------------------------ aristas
    def buscar_arista(self, a: str, b: str) -> int | None:
        for i, (o, d, _) in enumerate(self.aristas):
            if (o, d) == (a, b) or (not self.dirigido and (o, d) == (b, a)):
                return i
        return None

    def agregar_arista(self, a: str, b: str, peso: Fraction) -> bool:
        """Crea ``a → b``; devuelve ``False`` si ya existía y solo se actualizó su peso."""
        if a == b:
            raise ValueError("No se admiten aristas de un nodo a sí mismo.")
        if a not in self.nodos or b not in self.nodos:
            raise ValueError("Los dos extremos de la arista deben ser nodos del grafo.")
        existente = self.buscar_arista(a, b)
        if existente is not None:
            o, d, _ = self.aristas[existente]
            self.aristas[existente] = (o, d, peso)
            return False
        self.aristas.append((a, b, peso))
        return True

    def cambiar_peso(self, indice: int, peso: Fraction) -> None:
        o, d, _ = self.aristas[indice]
        self.aristas[indice] = (o, d, peso)

    def eliminar_arista(self, indice: int) -> None:
        del self.aristas[indice]

    def establecer_dirigido(self, dirigido: bool) -> None:
        """Cambia la dirección del grafo conservando su significado.

        Al volverlo dirigido, cada arista ``A-B`` pasa a ser las dos aristas ``A→B`` y ``B→A`` con
        el mismo peso; al volverlo no dirigido se unen las aristas opuestas (se conserva la de
        menor peso).
        """
        if dirigido == self.dirigido:
            return
        self.dirigido = dirigido
        if dirigido:
            self.aristas = [par for o, d, w in self.aristas for par in ((o, d, w), (d, o, w))]
            return
        unicas: list[tuple[str, str, Fraction]] = []
        for o, d, w in self.aristas:
            previa = next(
                (k for k, (o2, d2, _) in enumerate(unicas) if (o2, d2) in ((o, d), (d, o))), None
            )
            if previa is None:
                unicas.append((o, d, w))
            elif w < unicas[previa][2]:
                unicas[previa] = (unicas[previa][0], unicas[previa][1], w)
        self.aristas = unicas

    # ------------------------------------------------------------------ conversión
    def limpiar(self) -> None:
        self.nodos.clear()
        self.aristas.clear()

    def a_grafo(self, origen: str | None = None, destino: str | None = None) -> Grafo:
        return Grafo(
            nodos=tuple(self.nodos),
            aristas=tuple(Arista(o, d, w) for o, d, w in self.aristas),
            dirigido=self.dirigido,
            origen=origen if origen in self.nodos else None,
            destino=destino if destino in self.nodos else None,
            posiciones=tuple(self.nodos.values()),
        )

    @classmethod
    def desde_grafo(cls, g: Grafo) -> GrafoEditable:
        e = cls(g.dirigido)
        for nombre, pos in zip(g.nodos, g.posiciones_o_circulares(), strict=True):
            e.nodos[nombre] = pos
        e.aristas = [(a.origen, a.destino, a.peso) for a in g.aristas]
        return e

    # ------------------------------------------------------------------ internos
    def _validar_nombre(self, nombre: str) -> None:
        if not nombre:
            raise ValueError("El nombre del nodo no puede estar vacío.")
        if len(nombre) > 8:
            raise ValueError("El nombre del nodo admite hasta 8 caracteres.")
        if nombre in self.nodos:
            raise ValueError(f"Ya existe un nodo llamado «{nombre}».")

    @staticmethod
    def _acotar(x: float, y: float) -> Posicion:
        return (min(max(x, 0.0), ANCHO_ESCENA), min(max(y, 0.0), ALTO_ESCENA))
