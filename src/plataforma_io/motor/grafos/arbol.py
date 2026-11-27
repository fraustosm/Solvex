"""Base común de los algoritmos de árbol de expansión mínima (Kruskal y Prim)."""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.base import MetodoGrafo
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, TipoSolucion, formatear

Arista3 = tuple[str, str, Fraction]


class ArbolExpansion(MetodoGrafo):
    """Validación y cierre comunes: el árbol se define sobre grafos **no dirigidos**."""

    def validar(self) -> list[ErrorValidacion]:
        errores = super().validar()
        if self.problema.dirigido:
            errores.append(
                ErrorValidacion(
                    "dirigido",
                    "El árbol de expansión mínima se define sobre grafos no dirigidos: "
                    "desmarque «Dirigido».",
                )
            )
        return errores

    @staticmethod
    def etiqueta(a: str, b: str) -> str:
        return f"{a}-{b}"

    def conjunto(self, nodos: set[str] | frozenset[str]) -> str:
        """``{A, C}`` con los nodos en el orden de la lista del grafo."""
        orden = {v: i for i, v in enumerate(self.problema.nodos)}
        return "{" + ", ".join(sorted(nodos, key=lambda v: orden[v])) + "}"

    def cerrar(
        self,
        pasos: list[Paso],
        arbol: list[Arista3],
        componentes: list[frozenset[str]],
        estado: dict[str, object],
    ) -> Solucion:
        """Paso final y ``Solucion``: aristas, peso total y aviso si el grafo no es conexo."""
        g = self.problema
        n = len(g.nodos)
        total = sum((w for _, _, w in arbol), Fraction(0))
        conexo = len(componentes) == 1
        lista = ", ".join(f"{self.etiqueta(a, b)} ({formatear(w)})" for a, b, w in arbol) or "—"
        suma = " + ".join(formatear(w) for _, _, w in arbol) or "0"
        if conexo:
            texto = (
                f"Árbol de expansión mínima: {lista}.\n"
                f"Contiene {len(arbol)} aristas (n − 1 = {n} − 1 = {n - 1}) y conecta los {n} "
                "nodos sin ciclos.\n"
                f"Peso total = {suma} = {formatear(total)}."
            )
            mensajes: list[str] = []
        else:
            partes = ", ".join(self.conjunto(c) for c in componentes)
            texto = (
                f"El grafo no es conexo: tiene {len(componentes)} componentes ({partes}), por lo "
                f"que no existe un árbol de expansión.\nSe obtuvo un bosque de expansión mínima "
                f"con {len(arbol)} aristas: {lista}.\nPeso total = {suma} = {formatear(total)}."
            )
            mensajes = [
                f"El grafo no es conexo ({len(componentes)} componentes): no existe un árbol de "
                "expansión; se muestra el bosque de expansión mínima."
            ]
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Árbol de expansión mínima" if conexo else "Bosque de expansión mínima",
                explicacion=texto,
                estado={**estado, "final": True},
            )
        )
        return Solucion(
            tipo=TipoSolucion.ARBOL,
            valores={
                "aristas": tuple(arbol),
                "peso_total": total,
                "conexo": conexo,
                "componentes": tuple(tuple(sorted(c, key=g.nodos.index)) for c in componentes),
            },
            objetivo=total,
            pasos=pasos,
            mensajes=mensajes,
        )
