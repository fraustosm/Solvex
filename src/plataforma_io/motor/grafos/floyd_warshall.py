"""Distancias mínimas entre todos los pares de nodos con Floyd-Warshall.

Se parte de la matriz ``D⁰`` (0 en la diagonal, el menor peso de las aristas entre cada par y ``∞``
si no hay arista). En la iteración ``k`` se permite pasar por el nodo ``k`` como intermedio:
``d(i,j) ← mín(d(i,j), d(i,k) + d(k,j))``. Admite pesos negativos mientras no exista un ciclo de
peso negativo; si alguna ``d(i,i)`` se vuelve negativa se detiene e informa el ciclo.
"""

from __future__ import annotations

from fractions import Fraction

from plataforma_io.motor.grafos.base import MetodoGrafo, distancia
from plataforma_io.motor.grafos.modelo import MAX_NODOS
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, TipoSolucion, formatear

Matriz = list[list[Fraction | None]]
MAX_LINEAS_CAMBIOS = 25  # cambios listados por iteración en la explicación


def _suma(valor: Fraction) -> str:
    """Sumando con paréntesis si es negativo: ``4 + (-2)``."""
    return f"({formatear(valor)})" if valor < 0 else formatear(valor)


class FloydWarshall(MetodoGrafo):
    """Todas las distancias mínimas; si se indican origen y destino, también esa ruta."""

    nombre = "Camino más corto (Floyd-Warshall)"

    def validar(self) -> list[ErrorValidacion]:
        errores = super().validar()
        g = self.problema
        if len(g.nodos) > MAX_NODOS:
            errores.append(ErrorValidacion("nodos", f"El grafo admite hasta {MAX_NODOS} nodos."))
        if g.origen is not None or g.destino is not None:
            errores += self._validar_extremo("origen", g.origen, "nodo de origen")
            errores += self._validar_extremo("destino", g.destino, "nodo de destino")
        return errores

    def resolver(self) -> Solucion:
        self._exigir_valido()
        g = self.problema
        nodos = g.nodos
        n = len(nodos)
        indice = {v: i for i, v in enumerate(nodos)}
        cero = Fraction(0)

        d: Matriz = [[cero if i == j else None for j in range(n)] for i in range(n)]
        sig: list[list[int | None]] = [[j if i == j else None for j in range(n)] for i in range(n)]
        for a in g.aristas:
            i, j = indice[a.origen], indice[a.destino]
            self._mejorar(d, sig, i, j, a.peso)
            if not g.dirigido:
                self._mejorar(d, sig, j, i, a.peso)

        def instantanea() -> tuple[tuple[Fraction | None, ...], ...]:
            return tuple(tuple(fila) for fila in d)

        def estado(**extra: object) -> dict[str, object]:
            return self.estado_grafo(g, matriz=instantanea(), **extra)

        tipo = "dirigida" if g.dirigido else "no dirigida"
        pasos: list[Paso] = [
            Paso(
                indice=1,
                titulo="Matriz inicial D⁰",
                explicacion=(
                    f"Red {tipo} con {n} nodos y {len(g.aristas)} aristas. Se calculan las "
                    "distancias mínimas entre todos los pares de nodos.\n"
                    "D⁰: d(i,i) = 0; d(i,j) = peso de la arista i→j (el menor si hay varias) y ∞ "
                    "si no hay arista.\n"
                    "Iteración k: se permite usar el nodo k como intermedio, "
                    "d(i,j) ← mín(d(i,j), d(i,k) + d(k,j)). Admite pesos negativos si no hay "
                    "ciclos de peso negativo."
                ),
                estado=estado(),
            )
        ]

        ciclo: list[str] = []
        for k in range(n):
            cambios: list[tuple[int, int]] = []
            lineas: list[str] = []
            for i in range(n):
                dik = d[i][k]
                if dik is None or i == k:
                    continue
                for j in range(n):
                    dkj = d[k][j]
                    if dkj is None or j == k:
                        continue
                    candidato = dik + dkj
                    actual = d[i][j]
                    if actual is None or candidato < actual:
                        lineas.append(
                            f"   d({nodos[i]},{nodos[j]}) = mín({distancia(actual)}, "
                            f"d({nodos[i]},{nodos[k]}) + d({nodos[k]},{nodos[j]})) = "
                            f"mín({distancia(actual)}, {_suma(dik)} + {_suma(dkj)}) = "
                            f"{formatear(candidato)}"
                        )
                        d[i][j] = candidato
                        sig[i][j] = sig[i][k]
                        cambios.append((i, j))
            partes = [
                f"Iteración {k + 1}: se permite el nodo {nodos[k]} como intermedio (D^{k + 1})."
            ]
            if lineas:
                partes.append(f"Distancias que mejoran al pasar por {nodos[k]}:")
                partes.extend(lineas[:MAX_LINEAS_CAMBIOS])
                if len(lineas) > MAX_LINEAS_CAMBIOS:
                    partes.append(f"   … y {len(lineas) - MAX_LINEAS_CAMBIOS} más.")
            else:
                partes.append(f"Ninguna distancia mejora al pasar por {nodos[k]}; D no cambia.")
            ciclo = [nodos[i] for i in range(n) if (d[i][i] or cero) < 0]
            if ciclo:
                c = indice[ciclo[0]]
                partes.append(
                    f"d({ciclo[0]},{ciclo[0]}) = {formatear(d[c][c] or cero)} < 0: hay un ciclo "
                    "de peso negativo."
                )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=f"Iteración {k + 1}: intermedio {nodos[k]}",
                    explicacion="\n".join(partes),
                    estado=estado(k=k, cambios=tuple(cambios), actual=nodos[k]),
                    resaltados=((k, k),),
                )
            )
            if ciclo:
                break

        if ciclo:
            texto = (
                f"Ciclo de peso negativo detectado en {', '.join(ciclo)}: se puede recorrer el "
                "ciclo indefinidamente reduciendo la distancia, por lo que las distancias mínimas "
                "no están definidas. Floyd-Warshall se detiene."
            )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo="Ciclo de peso negativo",
                    explicacion=texto,
                    estado=estado(final=True),
                )
            )
            return Solucion(
                tipo=TipoSolucion.NO_ACOTADA,
                valores={"ciclo_negativo": True, "nodos_en_ciclo": tuple(ciclo)},
                objetivo=None,
                pasos=pasos,
                mensajes=["Ciclo de peso negativo: las distancias mínimas no están definidas."],
            )

        # ---- Resultado y ruta consultada
        camino: list[str] = []
        total: Fraction | None = None
        aristas_camino: tuple[tuple[str, str], ...] = ()
        consulta = ""
        mensajes: list[str] = []
        if g.origen is not None and g.destino is not None:
            i, j = indice[g.origen], indice[g.destino]
            total = d[i][j]
            if total is None:
                consulta = f"\nNo existe camino de {g.origen} a {g.destino}: d = ∞."
                mensajes.append(f"No existe camino de {g.origen} a {g.destino}.")
            else:
                camino = [nodos[v] for v in self._ruta(sig, i, j)]
                aristas_camino = tuple(zip(camino, camino[1:], strict=False))
                consulta = (
                    f"\nRuta de {g.origen} a {g.destino}: {' → '.join(camino)}, "
                    f"distancia {formatear(total)}."
                )
        inalcanzables = [
            (nodos[i], nodos[j]) for i in range(n) for j in range(n) if d[i][j] is None
        ]
        resumen = (
            f"Matriz final D^{n}: d(i,j) es la distancia mínima de i a j."
            + (
                f" Hay {len(inalcanzables)} pares sin camino (∞)."
                if inalcanzables
                else " Todos los pares tienen camino."
            )
            + consulta
        )
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Resultado: matriz de distancias mínimas",
                explicacion=resumen,
                estado=estado(
                    camino=tuple(camino),
                    aristas_camino=aristas_camino,
                    final=True,
                    actual=g.destino,
                ),
                resaltados=tuple(camino),
            )
        )
        return Solucion(
            tipo=TipoSolucion.CAMINO,
            valores={
                "nodos": nodos,
                "distancias": instantanea(),
                "siguiente": tuple(tuple(f) for f in sig),
                "ciclo_negativo": False,
                "camino": tuple(camino),
                "distancia": total,
                "sin_camino": tuple(inalcanzables),
            },
            objetivo=total,
            pasos=pasos,
            mensajes=mensajes,
        )

    # ------------------------------------------------------------------ auxiliares
    @staticmethod
    def _mejorar(d: Matriz, sig: list[list[int | None]], i: int, j: int, peso: Fraction) -> None:
        actual = d[i][j]
        if actual is None or peso < actual:
            d[i][j] = peso
            sig[i][j] = j

    @staticmethod
    def _ruta(sig: list[list[int | None]], i: int, j: int) -> list[int]:
        ruta = [i]
        while i != j:
            siguiente = sig[i][j]
            assert siguiente is not None
            i = siguiente
            ruta.append(i)
        return ruta
