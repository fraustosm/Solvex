"""Árbol de expansión mínima con el algoritmo de Kruskal.

Las aristas se ordenan por peso (los empates conservan el orden en que se capturaron) y se
evalúan en ese orden: una arista se **acepta** si une dos componentes distintos y se **descarta**
si sus extremos ya están conectados (cerraría un ciclo). Termina al aceptar ``n − 1`` aristas o al
agotar la lista (grafo no conexo: se obtiene un bosque).
"""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.arbol import ArbolExpansion, Arista3
from plataforma_io.motor.modelos import Paso, Solucion, formatear


class Kruskal(ArbolExpansion):
    nombre = "Árbol de expansión mínima (Kruskal)"

    def resolver(self) -> Solucion:
        self._exigir_valido()
        g = self.problema
        n = len(g.nodos)
        orden_nodo = {v: i for i, v in enumerate(g.nodos)}
        # Orden estable: por peso y, a igualdad, por posición original
        ordenadas: list[Arista3] = [
            (a.origen, a.destino, a.peso)
            for a in sorted(g.aristas, key=lambda a: a.peso)  # sorted es estable
        ]
        comp: dict[str, int] = {v: i for i, v in enumerate(g.nodos)}  # nodo → componente
        arbol: list[Arista3] = []
        estados: list[str] = ["pendiente"] * len(ordenadas)
        acumulado = Fraction(0)

        def componentes() -> list[frozenset[str]]:
            grupos: dict[int, set[str]] = {}
            for v in g.nodos:
                grupos.setdefault(comp[v], set()).add(v)
            return sorted(
                (frozenset(s) for s in grupos.values()), key=lambda s: min(orden_nodo[v] for v in s)
            )

        def estado(**extra: object) -> dict[str, object]:
            return self.estado_grafo(
                g,
                aristas_arbol=tuple((a, b) for a, b, _ in arbol),
                aristas_descartadas=tuple(
                    (u, v)
                    for (u, v, _), e in zip(ordenadas, estados, strict=True)
                    if e == "descartada"
                ),
                lista_aristas=tuple(
                    (u, v, w, e) for (u, v, w), e in zip(ordenadas, estados, strict=True)
                ),
                componentes=tuple(componentes()),
                peso_acumulado=acumulado,
                **extra,
            )

        lista = ", ".join(f"{self.etiqueta(u, v)} ({formatear(w)})" for u, v, w in ordenadas)
        pasos: list[Paso] = [
            Paso(
                indice=1,
                titulo="Datos y aristas ordenadas",
                explicacion=(
                    f"Red con {n} nodos y {len(g.aristas)} aristas. Un árbol de expansión "
                    f"mínima tiene n − 1 = {n - 1} aristas.\n"
                    "Kruskal: se ordenan las aristas por peso y se evalúan en ese orden; una "
                    "arista se acepta si une dos componentes distintos (no cierra un ciclo) y se "
                    "descarta si sus extremos ya están en el mismo componente.\n"
                    f"Orden por peso (los empates, por el orden de captura): {lista or '—'}.\n"
                    "Inicialmente cada nodo es su propio componente."
                ),
                estado=estado(),
            )
        ]

        for k, (u, v, w) in enumerate(ordenadas):
            if len(arbol) == n - 1:
                break
            antes = componentes()
            cu = next(c for c in antes if u in c)
            cv = next(c for c in antes if v in c)
            partes = [
                f"Se evalúa la arista {self.etiqueta(u, v)} (peso {formatear(w)}), la "
                f"{k + 1}.ª de {len(ordenadas)} en el orden.",
                "Componentes: " + ", ".join(self.conjunto(c) for c in antes) + ".",
            ]
            if u == v:
                estados[k] = "descartada"
                partes.append(f"Es un lazo ({u} con {u}): siempre cierra un ciclo → se descarta.")
                titulo = f"Arista {self.etiqueta(u, v)}: descartada"
            elif cu == cv:
                estados[k] = "descartada"
                partes.append(
                    f"{u} y {v} ya pertenecen al mismo componente {self.conjunto(cu)}: agregarla "
                    "cerraría un ciclo → se descarta."
                )
                titulo = f"Arista {self.etiqueta(u, v)}: descartada (ciclo)"
            else:
                estados[k] = "aceptada"
                arbol.append((u, v, w))
                previo = acumulado
                acumulado += w
                destino_id = comp[u]
                for x in cv:
                    comp[x] = destino_id
                partes.append(
                    f"{u} está en {self.conjunto(cu)} y {v} en {self.conjunto(cv)}: componentes "
                    f"distintos, no hay ciclo → se acepta. Se unen en {self.conjunto(cu | cv)}."
                )
                partes.append(
                    f"Peso acumulado = {formatear(previo)} + {formatear(w)} = "
                    f"{formatear(acumulado)}. Aristas aceptadas: {len(arbol)} de {n - 1}."
                )
                titulo = f"Arista {self.etiqueta(u, v)}: aceptada"
                if len(arbol) == n - 1:
                    partes.append(
                        f"Se completaron las n − 1 = {n - 1} aristas: el árbol está terminado y "
                        "las aristas restantes ya no se evalúan."
                    )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=titulo,
                    explicacion="\n".join(partes),
                    estado=estado(aristas_evaluadas=((u, v),), actual=None),
                    resaltados=((u, v),),
                )
            )
        return self.cerrar(pasos, arbol, componentes(), estado())
