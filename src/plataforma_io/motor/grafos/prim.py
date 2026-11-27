"""Árbol de expansión mínima con el algoritmo de Prim.

Parte de un nodo inicial (el ``origen`` del grafo o, si no se eligió, el primero de la lista) y en
cada paso agrega la arista de menor peso que conecta el árbol con un nodo exterior. Los empates se
resuelven con la primera arista capturada. Si el grafo no es conexo solo se cubre la componente del
nodo inicial y se informa.
"""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.arbol import ArbolExpansion, Arista3
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, formatear


class Prim(ArbolExpansion):
    nombre = "Árbol de expansión mínima (Prim)"

    def validar(self) -> list[ErrorValidacion]:
        errores = super().validar()
        if self.problema.origen is not None:
            errores += self._validar_extremo("origen", self.problema.origen, "nodo inicial")
        return errores

    def resolver(self) -> Solucion:
        self._exigir_valido()
        g = self.problema
        n = len(g.nodos)
        inicio = g.origen if g.origen is not None else g.nodos[0]
        en_arbol: set[str] = {inicio}
        arbol: list[Arista3] = []
        acumulado = Fraction(0)
        todas: list[Arista3] = [(a.origen, a.destino, a.peso) for a in g.aristas]

        def estado(**extra: object) -> dict[str, object]:
            return self.estado_grafo(
                g,
                nodos_arbol=frozenset(en_arbol),
                aristas_arbol=tuple((a, b) for a, b, _ in arbol),
                peso_acumulado=acumulado,
                **extra,
            )

        pasos: list[Paso] = [
            Paso(
                indice=1,
                titulo=f"Datos y nodo inicial {inicio}",
                explicacion=(
                    f"Red con {n} nodos y {len(g.aristas)} aristas. Un árbol de expansión mínima "
                    f"tiene n − 1 = {n - 1} aristas.\n"
                    "Prim: se parte de un nodo y, en cada paso, se agrega la arista de menor peso "
                    "que une el árbol con un nodo que todavía no está en él (arista candidata).\n"
                    f"Nodo inicial: {inicio}"
                    + (" (elegido por el usuario)." if g.origen is not None else " (el primero).")
                    + " Desempate: con pesos iguales se toma la primera arista capturada.\n"
                    f"Árbol inicial: {self.conjunto(en_arbol)}."
                ),
                estado=estado(actual=inicio),
                resaltados=(inicio,),
            )
        ]

        while len(en_arbol) < n:
            candidatas = [(u, v, w) for u, v, w in todas if (u in en_arbol) != (v in en_arbol)]
            if not candidatas:
                break  # grafo no conexo
            minimo = min(w for _, _, w in candidatas)
            empatadas = [c for c in candidatas if c[2] == minimo]
            u, v, w = empatadas[0]
            nuevo = v if u in en_arbol else u
            previo = acumulado
            acumulado += w
            partes = [
                f"Iteración {len(arbol) + 1}. Árbol actual: {self.conjunto(en_arbol)}.",
                "Aristas candidatas (un extremo en el árbol y el otro fuera):",
                *(
                    f"   {self.etiqueta(a, b)} (peso {formatear(c)})"
                    + ("  ← menor" if (a, b, c) == (u, v, w) else "")
                    for a, b, c in candidatas
                ),
                f"Menor peso: {formatear(minimo)}, arista {self.etiqueta(u, v)}"
                + (
                    f". Empate entre {', '.join(self.etiqueta(a, b) for a, b, _ in empatadas)}: "
                    "se toma la primera capturada."
                    if len(empatadas) > 1
                    else "."
                ),
                f"Se agrega {nuevo} al árbol. Peso acumulado = {formatear(previo)} + "
                f"{formatear(w)} = {formatear(acumulado)}.",
            ]
            arbol.append((u, v, w))
            en_arbol.add(nuevo)
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=f"Agregar {nuevo} con la arista {self.etiqueta(u, v)}",
                    explicacion="\n".join(partes),
                    estado=estado(
                        candidatas=tuple(candidatas),
                        aristas_evaluadas=tuple((a, b) for a, b, _ in candidatas),
                        elegida=(u, v),
                        actual=nuevo,
                    ),
                    resaltados=(nuevo,),
                )
            )

        componentes = [frozenset(en_arbol)]
        fuera = [v for v in g.nodos if v not in en_arbol]
        if fuera:
            # Los nodos fuera del árbol forman otras componentes (se calculan para informar).
            restantes = set(fuera)
            while restantes:
                inicio_c = min(restantes, key=g.nodos.index)
                comp = {inicio_c}
                pila = [inicio_c]
                while pila:
                    x = pila.pop()
                    for u, v, _ in todas:
                        for a, b in ((u, v), (v, u)):
                            if a == x and b not in comp:
                                comp.add(b)
                                pila.append(b)
                componentes.append(frozenset(comp))
                restantes -= comp
        return self.cerrar(pasos, arbol, componentes, estado())
