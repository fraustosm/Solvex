"""Flujo máximo con el algoritmo de Edmonds-Karp (Ford-Fulkerson con búsqueda en anchura).

Red dirigida con capacidades (el peso de cada arista), una fuente ``s`` (el ``origen`` del grafo) y
un sumidero ``t`` (el ``destino``). Se parte de flujo 0 y, mientras exista, se envía flujo por el
camino aumentante **con menos aristas** de la red residual (búsqueda en anchura, vecinos en el
orden de la lista de nodos). La red residual tiene, por cada arista ``u→v`` con flujo ``f`` y
capacidad ``c``, un arco ``u→v`` con ``c − f`` (capacidad remanente) y un arco ``v→u`` con ``f``
(posibilidad de cancelar flujo). Al terminar, los nodos alcanzables desde ``s`` en la red residual
forman el lado ``S*`` del corte mínimo, cuya capacidad es igual al flujo máximo.
"""

from __future__ import annotations

from collections import deque
from fractions import Fraction

from plataforma_io.motor.grafos.base import MetodoGrafo
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, TipoSolucion, formatear

Arco = tuple[str, str]


class FlujoMaximo(MetodoGrafo):
    nombre = "Flujo máximo (Edmonds-Karp)"

    def validar(self) -> list[ErrorValidacion]:
        errores = super().validar()
        g = self.problema
        if not g.dirigido:
            errores.append(
                ErrorValidacion(
                    "dirigido",
                    "El flujo máximo se define sobre redes dirigidas: marque «Dirigido» (una "
                    "arista no dirigida equivale a dos aristas dirigidas opuestas).",
                )
            )
        errores += self._validar_extremo("origen", g.origen, "nodo fuente")
        errores += self._validar_extremo("destino", g.destino, "nodo sumidero")
        if g.origen is not None and g.origen == g.destino:
            errores.append(
                ErrorValidacion("destino", "La fuente y el sumidero deben ser distintos.")
            )
        for a in g.aristas:
            if a.peso < 0:
                errores.append(
                    ErrorValidacion(
                        "aristas",
                        f"La arista {a.origen}→{a.destino} tiene capacidad negativa "
                        f"({formatear(a.peso)}).",
                    )
                )
        return errores

    # ------------------------------------------------------------------ resolución
    def resolver(self) -> Solucion:
        self._exigir_valido()
        g = self.problema
        s, t = str(g.origen), str(g.destino)
        m = len(g.aristas)
        orden = {v: i for i, v in enumerate(g.nodos)}
        cap = [a.peso for a in g.aristas]
        flujo = [Fraction(0)] * m
        valor = Fraction(0)
        caminos: list[tuple[tuple[str, ...], Fraction]] = []

        def residual() -> dict[Arco, tuple[Fraction, Fraction]]:
            """Arco → (capacidad residual total, parte de capacidad remanente hacia adelante)."""
            r: dict[Arco, list[Fraction]] = {}
            for i, a in enumerate(g.aristas):
                if a.origen == a.destino:
                    continue
                adelante = r.setdefault((a.origen, a.destino), [Fraction(0), Fraction(0)])
                adelante[0] += cap[i] - flujo[i]
                adelante[1] += cap[i] - flujo[i]
                atras = r.setdefault((a.destino, a.origen), [Fraction(0), Fraction(0)])
                atras[0] += flujo[i]
            return {k: (v[0], v[1]) for k, v in r.items() if v[0] > 0}

        def anchura(
            res: dict[Arco, tuple[Fraction, Fraction]],
        ) -> tuple[dict[str, str | None], list[list[str]]]:
            """Búsqueda en anchura desde ``s``: padres y nodos descubiertos por nivel."""
            vecinos: dict[str, list[str]] = {v: [] for v in g.nodos}
            for u, v in res:
                vecinos[u].append(v)
            for lista in vecinos.values():
                lista.sort(key=lambda v: orden[v])
            padre: dict[str, str | None] = {s: None}
            niveles: list[list[str]] = [[s]]
            cola = deque([s])
            while cola and t not in padre:
                actual_nivel: list[str] = []
                for _ in range(len(cola)):
                    u = cola.popleft()
                    for v in vecinos[u]:
                        if v not in padre:
                            padre[v] = u
                            actual_nivel.append(v)
                            cola.append(v)
                            if v == t:
                                break
                    if t in padre:
                        break
                if actual_nivel:
                    niveles.append(actual_nivel)
            return padre, niveles

        def plan(camino: list[str], delta: Fraction) -> list[tuple[int, Fraction]]:
            """Reparte ``delta`` en cambios de flujo por arista (positivo: enviar; negativo:
            cancelar), primero con la capacidad remanente y luego cancelando flujo opuesto."""
            cambios: list[tuple[int, Fraction]] = []
            usado = list(flujo)
            for u, v in zip(camino, camino[1:], strict=False):
                resto = delta
                for i, a in enumerate(g.aristas):
                    if resto == 0:
                        break
                    if (a.origen, a.destino) == (u, v):
                        envio = min(resto, cap[i] - usado[i])
                        if envio > 0:
                            usado[i] += envio
                            cambios.append((i, envio))
                            resto -= envio
                for i, a in enumerate(g.aristas):
                    if resto == 0:
                        break
                    if (a.origen, a.destino) == (v, u):
                        cancel = min(resto, usado[i])
                        if cancel > 0:
                            usado[i] -= cancel
                            cambios.append((i, -cancel))
                            resto -= cancel
            return cambios

        def lado_flujo(i: int) -> str:
            return f"{formatear(flujo[i])}/{formatear(cap[i])}"

        def estado(**extra: object) -> dict[str, object]:
            res = residual()
            return self.estado_grafo(
                g,
                flujos=tuple(flujo),
                capacidades=tuple(cap),
                residual=tuple(
                    (u, v, c, adelante > 0)
                    for (u, v), (c, adelante) in sorted(
                        res.items(), key=lambda kv: (orden[kv[0][0]], orden[kv[0][1]])
                    )
                ),
                valor_flujo=valor,
                **extra,
            )

        pasos: list[Paso] = [
            Paso(
                indice=1,
                titulo="Datos y flujo inicial",
                explicacion=(
                    f"Red dirigida con {len(g.nodos)} nodos y {m} aristas. Fuente s = {s}, "
                    f"sumidero t = {t}. El peso de cada arista es su capacidad c(u,v).\n"
                    "Se busca el mayor flujo de s a t que respete 0 ≤ f(u,v) ≤ c(u,v) y la "
                    "conservación del flujo en los nodos intermedios.\n"
                    "Edmonds-Karp: mientras exista, se envía flujo por el camino aumentante con "
                    "menos aristas de la red residual (búsqueda en anchura; los vecinos se "
                    "exploran en el orden de la lista de nodos). La red residual tiene, por cada "
                    "arista u→v, un arco u→v con c − f (capacidad remanente) y un arco v→u con f "
                    "(permite cancelar flujo).\n"
                    "Flujo inicial: f = 0 en todas las aristas; la red residual coincide con las "
                    "capacidades. Valor del flujo = 0."
                ),
                estado=estado(actual=s),
            )
        ]

        iteracion = 0
        while True:
            res = residual()
            padre, niveles = anchura(res)
            if t not in padre:
                break
            iteracion += 1
            camino = [t]
            while padre[camino[-1]] is not None:
                camino.append(str(padre[camino[-1]]))
            camino.reverse()
            arcos = list(zip(camino, camino[1:], strict=False))
            delta = min(res[a][0] for a in arcos)
            cambios = plan(camino, delta)
            adelante = tuple(i for i, d in cambios if d > 0)
            atras = tuple(i for i, d in cambios if d < 0)

            lineas = [
                f"Iteración {iteracion}. Búsqueda en anchura en la red residual desde {s} "
                "(se detiene al alcanzar el sumidero):"
            ]
            for nivel, nodos_nivel in enumerate(niveles):
                if nivel == 0:
                    lineas.append(f"   Nivel 0: {s}")
                    continue
                detalle = ", ".join(
                    f"{v} (por {padre[v]}→{v}, residual {formatear(res[(str(padre[v]), v)][0])})"
                    for v in nodos_nivel
                )
                marca = "   ← sumidero alcanzado" if t in nodos_nivel else ""
                lineas.append(f"   Nivel {nivel}: {detalle}{marca}")
            lineas.append(
                f"Camino aumentante más corto ({len(arcos)} aristas): {' → '.join(camino)}"
            )
            lineas.append(
                "Capacidades residuales: "
                + ", ".join(f"{u}→{v} = {formatear(res[(u, v)][0])}" for u, v in arcos)
            )
            minimos = ", ".join(formatear(res[a][0]) for a in arcos)
            lineas.append(f"Cuello de botella δ = mín{{{minimos}}} = {formatear(delta)}")
            if atras:
                lineas.append(
                    "Algún tramo del camino usa un arco hacia atrás: se cancela flujo previo "
                    "en la arista opuesta."
                )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=(
                        f"Iteración {iteracion}: camino {' → '.join(camino)} "
                        f"(δ = {formatear(delta)})"
                    ),
                    explicacion="\n".join(lineas),
                    estado=estado(
                        camino=tuple(camino),
                        aristas_camino=tuple(arcos),
                        indices_adelante=adelante,
                        indices_atras=atras,
                        delta=delta,
                    ),
                    resaltados=tuple(camino),
                )
            )

            antes = list(flujo)
            for i, d in cambios:
                flujo[i] += d
            previo = valor
            valor += delta
            cambios_txt: list[str] = []
            for i in sorted({i for i, _ in cambios}):
                a = g.aristas[i]
                accion = "cancelan" if flujo[i] < antes[i] else "se envían"
                cambios_txt.append(
                    f"   {a.origen}→{a.destino}: f = {formatear(antes[i])} → {formatear(flujo[i])} "
                    f"de {formatear(cap[i])} ({accion} {formatear(abs(flujo[i] - antes[i]))})"
                    + ("  saturada" if flujo[i] == cap[i] else "")
                )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=f"Iteración {iteracion}: aumentar el flujo en {formatear(delta)}",
                    explicacion=(
                        f"Se aumentan δ = {formatear(delta)} unidades a lo largo de "
                        f"{' → '.join(camino)}:\n"
                        + "\n".join(cambios_txt)
                        + f"\nValor del flujo = {formatear(previo)} + {formatear(delta)} = "
                        f"{formatear(valor)}.\nSe actualiza la red residual."
                    ),
                    estado=estado(
                        camino=tuple(camino),
                        aristas_camino=tuple(arcos),
                        indices_adelante=adelante,
                        indices_atras=atras,
                        delta=delta,
                    ),
                    resaltados=tuple(camino),
                )
            )
            caminos.append((tuple(camino), delta))

        # ---- Corte mínimo
        alcanzables = frozenset(padre)
        resto = frozenset(v for v in g.nodos if v not in alcanzables)
        corte = tuple(
            i for i, a in enumerate(g.aristas) if a.origen in alcanzables and a.destino in resto
        )
        capacidad_corte = sum((cap[i] for i in corte), Fraction(0))
        conjunto_s = "{" + ", ".join(sorted(alcanzables, key=lambda v: orden[v])) + "}"
        conjunto_t = "{" + ", ".join(sorted(resto, key=lambda v: orden[v])) + "}"
        aristas_corte = ", ".join(
            f"{g.aristas[i].origen}→{g.aristas[i].destino} ({formatear(cap[i])})" for i in corte
        )
        suma = " + ".join(formatear(cap[i]) for i in corte) or "0"
        por_arista = "; ".join(
            f"{a.origen}→{a.destino}: {lado_flujo(i)}" for i, a in enumerate(g.aristas)
        )
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Flujo máximo y corte mínimo",
                explicacion=(
                    f"Búsqueda en anchura final: desde {s} solo se alcanzan {conjunto_s} en la "
                    f"red residual; el sumidero {t} no es alcanzable, así que no existe ningún "
                    "camino aumentante y el flujo es máximo.\n"
                    f"Valor del flujo máximo = {formatear(valor)}.\n"
                    f"Corte mínimo: S* = {conjunto_s} (alcanzables desde {s}), "
                    f"T* = {conjunto_t}.\n"
                    f"Aristas del corte (de S* a T*): {aristas_corte or '—'}. Capacidad del corte "
                    f"= {suma} = {formatear(capacidad_corte)}.\n"
                    "Teorema del flujo máximo y corte mínimo: el valor del flujo es igual a la "
                    "capacidad del corte mínimo.\n"
                    f"Flujo por arista (f/c): {por_arista}."
                ),
                estado=estado(
                    corte_s=alcanzables,
                    aristas_corte=corte,
                    capacidad_corte=capacidad_corte,
                    final=True,
                ),
            )
        )
        return Solucion(
            tipo=TipoSolucion.FLUJO,
            valores={
                "valor": valor,
                "flujos": tuple(
                    (a.origen, a.destino, flujo[i], cap[i]) for i, a in enumerate(g.aristas)
                ),
                "caminos": tuple(caminos),
                "corte_s": tuple(sorted(alcanzables, key=lambda v: orden[v])),
                "corte_t": tuple(sorted(resto, key=lambda v: orden[v])),
                "aristas_corte": tuple(
                    (g.aristas[i].origen, g.aristas[i].destino, cap[i]) for i in corte
                ),
                "capacidad_corte": capacidad_corte,
                "iteraciones": iteracion,
            },
            objetivo=valor,
            pasos=pasos,
            mensajes=[f"El sumidero {t} no es alcanzable desde {s}: el flujo máximo es 0."]
            if valor == 0
            else [],
        )
