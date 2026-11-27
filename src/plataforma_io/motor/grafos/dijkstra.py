"""Camino más corto con el algoritmo de Dijkstra (pesos no negativos).

Cada nodo ``v`` tiene una etiqueta provisional ``d(v)`` (mejor distancia conocida desde el origen,
``∞`` al inicio) y un previo ``p(v)``. En cada iteración se hace permanente el nodo no permanente de
menor etiqueta y se relajan sus aristas salientes: ``d(w) ← mín(d(w), d(u) + w(u, w))``. El proceso
termina al hacer permanente el destino (su etiqueta ya es la distancia mínima) o cuando todas las
etiquetas restantes son ``∞`` (no hay camino).

Desempates (visibles en los pasos): entre nodos con la misma etiqueta mínima se toma el que aparece
primero en la lista de nodos; si una arista da una distancia igual a la actual no se cambia el
previo (se informa que existe otra ruta de igual longitud).
"""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.base import MetodoGrafo, distancia
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, TipoSolucion, formatear


class CaminoMasCorto(MetodoGrafo):
    """Dijkstra: ruta de menor longitud entre ``origen`` y ``destino`` del grafo."""

    nombre = "Camino más corto (Dijkstra)"

    def validar(self) -> list[ErrorValidacion]:
        errores = super().validar()
        g = self.problema
        errores += self._validar_extremo("origen", g.origen, "nodo de origen")
        errores += self._validar_extremo("destino", g.destino, "nodo de destino")
        for a in g.aristas:
            if a.peso < 0:
                errores.append(
                    ErrorValidacion(
                        "aristas",
                        f"La arista {a.origen}-{a.destino} tiene peso negativo "
                        f"({formatear(a.peso)}): Dijkstra exige pesos no negativos; use "
                        "Floyd-Warshall.",
                    )
                )
        return errores

    def resolver(self) -> Solucion:
        self._exigir_valido()
        g = self.problema
        origen, destino = str(g.origen), str(g.destino)
        orden = {v: i for i, v in enumerate(g.nodos)}
        ady = g.adyacencia()
        etiquetas: dict[str, Fraction | None] = {v: None for v in g.nodos}
        previos: dict[str, str | None] = {v: None for v in g.nodos}
        etiquetas[origen] = Fraction(0)
        permanentes: list[str] = []

        def estado(**extra: object) -> dict[str, object]:
            return self.estado_grafo(
                g,
                etiquetas=dict(etiquetas),
                previos=dict(previos),
                permanentes=frozenset(permanentes),
                **extra,
            )

        tipo_red = "dirigida" if g.dirigido else "no dirigida"
        pasos: list[Paso] = [
            Paso(
                indice=1,
                titulo="Datos y etiquetas iniciales",
                explicacion=(
                    f"Red {tipo_red} con {len(g.nodos)} nodos y {len(g.aristas)} aristas. Se busca "
                    f"la ruta más corta de {origen} a {destino}.\n"
                    "Dijkstra (pesos ≥ 0): cada nodo v lleva una etiqueta provisional d(v), la "
                    "mejor distancia conocida desde el origen, y un previo p(v), el nodo desde el "
                    "que se llega. En cada iteración se hace permanente el nodo no permanente de "
                    "menor d(v) y se relajan sus aristas: d(w) ← mín(d(w), d(u) + w(u, w)).\n"
                    f"Etiquetas iniciales: d({origen}) = 0 y d(v) = ∞ para los demás nodos; "
                    "ninguno es permanente.\n"
                    "Desempate: con etiquetas iguales se elige el nodo que aparece primero en la "
                    "lista de nodos."
                ),
                estado=estado(actual=origen),
                resaltados=(origen,),
            )
        ]

        iteracion = 0
        while True:
            pendientes = [v for v in g.nodos if v not in permanentes and etiquetas[v] is not None]
            if not pendientes:
                break
            minima = min(etiquetas[v] for v in pendientes)  # type: ignore[type-var]
            empatados = [v for v in pendientes if etiquetas[v] == minima]
            u = min(empatados, key=lambda v: orden[v])
            iteracion += 1
            permanentes.append(u)
            du = etiquetas[u]
            assert du is not None
            partes = [
                f"Iteración {iteracion}. Entre los nodos no permanentes con etiqueta finita, el de "
                f"menor etiqueta es {u} con d({u}) = {formatear(du)}: se hace permanente."
            ]
            if len(empatados) > 1:
                partes.append(
                    f"Empate de etiqueta {formatear(du)} entre {', '.join(empatados)}: se toma "
                    f"{u}, el primero en la lista de nodos."
                )
            if u == destino:
                partes.append(
                    f"{u} es el destino: su etiqueta ya es la distancia mínima, no hace falta "
                    "seguir."
                )
                pasos.append(
                    Paso(
                        indice=len(pasos) + 1,
                        titulo=f"Iteración {iteracion}: {u} permanente (destino)",
                        explicacion="\n".join(partes),
                        estado=estado(actual=u),
                        resaltados=(u,),
                    )
                )
                break
            evaluadas: list[tuple[str, str]] = []
            vistas: set[str] = set()
            lineas: list[str] = []
            for w, peso in ady[u]:
                if w in permanentes or w == u:
                    continue
                evaluadas.append((u, w))
                nuevo = du + peso
                actual = etiquetas[w]
                formula = (
                    f"   {w}: d({w}) = mín({distancia(actual)}, d({u}) + w({u},{w})) = "
                    f"mín({distancia(actual)}, {formatear(du)} + {formatear(peso)}) = "
                    f"mín({distancia(actual)}, {formatear(nuevo)})"
                )
                if actual is None or nuevo < actual:
                    etiquetas[w], previos[w] = nuevo, u
                    lineas.append(f"{formula} = {formatear(nuevo)} → mejora; p({w}) = {u}")
                elif nuevo == actual:
                    lineas.append(
                        f"{formula} = {formatear(actual)} → igual: se conserva p({w}) = "
                        f"{previos[w]} (existe otra ruta de la misma longitud por {u})"
                    )
                else:
                    lineas.append(f"{formula} = {formatear(actual)} → no mejora")
                vistas.add(w)
            if lineas:
                partes.append(
                    f"Relajación de las aristas salientes de {u} hacia nodos no permanentes:"
                )
                partes.extend(lineas)
            else:
                partes.append(
                    f"{u} no tiene aristas hacia nodos no permanentes: no hay etiquetas "
                    "que actualizar."
                )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=f"Iteración {iteracion}: {u} permanente (d = {formatear(du)})",
                    explicacion="\n".join(partes),
                    estado=estado(actual=u, aristas_evaluadas=tuple(evaluadas)),
                    resaltados=(u,),
                )
            )

        # ---- Resultado
        alcanzable = destino in permanentes
        camino: list[str] = []
        if alcanzable:
            v: str | None = destino
            while v is not None:
                camino.append(v)
                v = previos[v]
            camino.reverse()
        aristas_camino = tuple(zip(camino, camino[1:], strict=False))
        total = etiquetas[destino] if alcanzable else None
        total_f = total if total is not None else Fraction(0)
        mensajes: list[str] = []
        if alcanzable:
            tramos = [self._peso_tramo(ady, a, b) for a, b in aristas_camino]
            ruta = " → ".join(camino)
            suma = " + ".join(formatear(t) for t in tramos) if tramos else "0"
            explicacion = (
                f"El destino {destino} es permanente con d({destino}) = {formatear(total_f)}.\n"
                f"Ruta (siguiendo los previos desde {destino}): "
                + " ← ".join(reversed(camino))
                + f", es decir {ruta}.\nDistancia total = {suma} = {formatear(total_f)}."
            )
        else:
            explicacion = (
                f"Se agotaron los nodos con etiqueta finita y {destino} no es alcanzable desde "
                f"{origen}: d({destino}) = ∞. No existe camino."
            )
            mensajes.append(f"No existe camino de {origen} a {destino}.")
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Ruta más corta" if alcanzable else "Sin camino",
                explicacion=explicacion,
                estado=estado(
                    actual=destino,
                    camino=tuple(camino),
                    aristas_camino=aristas_camino,
                    final=True,
                ),
                resaltados=tuple(camino),
            )
        )
        return Solucion(
            tipo=TipoSolucion.CAMINO,
            valores={
                "camino": tuple(camino),
                "distancia": total,
                "distancias": dict(etiquetas),
                "previos": dict(previos),
                "permanentes": tuple(permanentes),
                "iteraciones": len(permanentes),
            },
            objetivo=total,
            pasos=pasos,
            mensajes=mensajes,
        )

    @staticmethod
    def _peso_tramo(ady: dict[str, list[tuple[str, Fraction]]], a: str, b: str) -> Fraction:
        """Menor peso de las aristas ``a → b`` (puede haber aristas paralelas)."""
        return min(peso for vecino, peso in ady[a] if vecino == b)
