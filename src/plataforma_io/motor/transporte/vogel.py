"""Método de aproximación de Vogel.

Solución básica factible inicial que, a diferencia de la Esquina Noroeste, sí considera los costos.
Cada iteración elimina exactamente una fila o columna y asigna una celda; por eso, en un problema
balanceado de ``m`` orígenes y ``n`` destinos, el resultado siempre tiene ``m + n − 1`` celdas
básicas (las asignaciones nulas se conservan: solución degenerada) y esas celdas nunca forman un
ciclo, es decir, son una base válida para continuar con un método de optimización.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction

from plataforma_io.motor.modelos import Paso, Solucion, TipoSolucion, formatear
from plataforma_io.motor.transporte.base import (
    Asignaciones,
    MetodoTransporte,
    estado_transporte,
)
from plataforma_io.motor.transporte.problema import ProblemaTransporte

_SUBINDICES = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

CRITERIOS_DESEMPATE = (
    "Criterios de desempate (se aplican en este orden): "
    "1) entre líneas con la misma penalización, la que contiene la celda de menor costo; "
    "2) si persiste, la que permite asignar la mayor cantidad; "
    "3) si persiste, las filas antes que las columnas y, dentro de cada tipo, el menor índice. "
    "Dentro de la línea elegida, si varias celdas tienen el menor costo se toma la que permite "
    "asignar más y, en último caso, la de menor índice."
)


def _sub(n: int) -> str:
    return str(n).translate(_SUBINDICES)


def _quedan(grupo: list[_Linea]) -> str:
    if len(grupo) == 1:
        return f"se elige {grupo[0].nombre}"
    return "quedan " + ", ".join(x.nombre for x in grupo)


def _var(letra: str, i: int, j: int | None = None) -> str:
    """Notación matemática con subíndices: ``x₂₃``; con índices de dos cifras, ``x(10,2)``."""
    if j is None:
        return f"{letra}{_sub(i)}"
    if i < 10 and j < 10:
        return f"{letra}{_sub(i)}{_sub(j)}"
    return f"{letra}({i},{j})"


@dataclass(frozen=True)
class _Linea:
    """Una fila o columna vigente con su penalización y su celda de menor costo."""

    tipo: str  # "fila" | "columna"
    indice: int
    nombre: str
    costos: tuple[Fraction, ...]  # costos vigentes de la línea, en el orden de la tabla
    penalizacion: Fraction
    menor: Fraction
    segundo: Fraction
    celda: tuple[int, int]
    cantidad: Fraction  # máximo asignable en ``celda``
    celdas_empatadas: tuple[tuple[int, int], ...]


class Vogel(MetodoTransporte):
    """Se asigna en la línea de mayor penalización (segundo costo menor − costo menor)."""

    nombre = "Método de Vogel"

    # ------------------------------------------------------------------ resolución
    def resolver(self) -> Solucion:
        self._exigir_valido()
        original = self.problema
        prob = original.balancear()
        m, n = len(prob.oferta), len(prob.demanda)
        oferta, demanda = list(prob.oferta), list(prob.demanda)
        filas_vigentes, columnas_vigentes = set(range(m)), set(range(n))
        filas_agotadas: set[int] = set()
        columnas_agotadas: set[int] = set()
        asignaciones: Asignaciones = {}
        pasos: list[Paso] = [self._paso_inicial(original, prob)]
        sin_pen_f: tuple[Fraction | None, ...] = (None,) * m
        sin_pen_c: tuple[Fraction | None, ...] = (None,) * n

        def estado(
            pen_f: tuple[Fraction | None, ...],
            pen_c: tuple[Fraction | None, ...],
            seleccion: tuple[str, int] | None,
            iteracion: int,
        ) -> dict[str, object]:
            return {
                **estado_transporte(
                    prob, asignaciones, oferta, demanda, filas_agotadas, columnas_agotadas
                ),
                "penalizaciones_filas": pen_f,
                "penalizaciones_columnas": pen_c,
                "linea_seleccionada": seleccion,
                "iteracion": iteracion,
            }

        def asignar(i: int, j: int) -> tuple[Fraction, Fraction, Fraction, bool, bool]:
            """Asigna min(oferta, demanda) en (i, j); devuelve datos para la explicación."""
            oferta_antes, demanda_antes = oferta[i], demanda[j]
            cantidad = min(oferta_antes, demanda_antes)
            asignaciones[(i, j)] = cantidad
            oferta[i] -= cantidad
            demanda[j] -= cantidad
            return cantidad, oferta_antes, demanda_antes, oferta[i] == 0, demanda[j] == 0

        # --- Fase 1: iteraciones con penalizaciones (mientras haya al menos 2 filas y 2 columnas)
        iteracion = 0
        while len(filas_vigentes) > 1 and len(columnas_vigentes) > 1:
            iteracion += 1
            lineas = self._lineas(prob, oferta, demanda, filas_vigentes, columnas_vigentes)
            elegida, notas_seleccion = self._elegir(lineas)
            i, j = elegida.celda
            pen_f: tuple[Fraction | None, ...] = tuple(
                next((x.penalizacion for x in lineas if x.tipo == "fila" and x.indice == k), None)
                for k in range(m)
            )
            pen_c: tuple[Fraction | None, ...] = tuple(
                next(
                    (x.penalizacion for x in lineas if x.tipo == "columna" and x.indice == k), None
                )
                for k in range(n)
            )
            vigentes_f = ", ".join(self._o(prob, k) for k in sorted(filas_vigentes))
            vigentes_c = ", ".join(self._d(prob, k) for k in sorted(columnas_vigentes))

            cantidad, a_antes, b_antes, agota_fila, agota_columna = asignar(i, j)
            if agota_fila and agota_columna:
                # Degeneración: solo se elimina la línea elegida; la otra queda con 0 restante.
                if elegida.tipo == "fila":
                    eliminada = f"la fila {self._o(prob, i)}"
                    filas_agotadas.add(i)
                    filas_vigentes.discard(i)
                    conserva = f"la columna {self._d(prob, j)} conserva demanda 0"
                else:
                    eliminada = f"la columna {self._d(prob, j)}"
                    columnas_agotadas.add(j)
                    columnas_vigentes.discard(j)
                    conserva = f"la fila {self._o(prob, i)} conserva oferta 0"
                cierre = (
                    f"Se agotan a la vez la oferta de {self._o(prob, i)} y la demanda de "
                    f"{self._d(prob, j)}. Para conservar m + n − 1 celdas básicas solo se elimina "
                    f"la línea elegida ({eliminada}) y {conserva}: se asignará 0 más adelante "
                    "(solución degenerada)."
                )
            elif agota_fila:
                filas_agotadas.add(i)
                filas_vigentes.discard(i)
                cierre = f"Se agota la oferta de {self._o(prob, i)}: se elimina la fila."
            else:
                columnas_agotadas.add(j)
                columnas_vigentes.discard(j)
                cierre = f"Se satisface la demanda de {self._d(prob, j)}: se elimina la columna."

            explicacion = self._explicar_iteracion(
                prob,
                iteracion,
                vigentes_f,
                vigentes_c,
                lineas,
                elegida,
                notas_seleccion,
                (a_antes, b_antes, cantidad),
                (oferta[i], demanda[j]),
                cierre,
            )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=(
                        f"Iteración {iteracion}: asignar en "
                        f"({self._o(prob, i)}, {self._d(prob, j)})"
                    ),
                    explicacion=explicacion,
                    estado=estado(pen_f, pen_c, (elegida.tipo, elegida.indice), iteracion),
                    resaltados=((i, j),),
                )
            )

        # --- Fase 2: queda una sola fila o una sola columna; el remanente se asigna directo
        if len(filas_vigentes) == 1:
            i_unica = next(iter(filas_vigentes))
            celdas = [(i_unica, j) for j in sorted(columnas_vigentes)]
            seleccion = ("fila", i_unica)
            resto = (
                f"fila {self._o(prob, i_unica)} (columnas vigentes: "
                f"{', '.join(self._d(prob, j) for _, j in celdas)})"
            )
        else:
            j_unica = next(iter(columnas_vigentes))
            celdas = [(i, j_unica) for i in sorted(filas_vigentes)]
            seleccion = ("columna", j_unica)
            resto = (
                f"columna {self._d(prob, j_unica)} (filas vigentes: "
                f"{', '.join(self._o(prob, i) for i, _ in celdas)})"
            )
        for orden, (i, j) in enumerate(celdas, start=1):
            cantidad, a_antes, b_antes, agota_fila, agota_columna = asignar(i, j)
            if agota_fila:
                filas_agotadas.add(i)
            if agota_columna:
                columnas_agotadas.add(j)
            explicacion = (
                f"Queda una sola línea vigente: la {resto}. Ya no hay con qué comparar "
                "penalizaciones (cada celda restante es la única opción de su línea), así que el "
                "remanente se asigna directamente.\n"
                f"Asignación: {_var('x', i + 1, j + 1)} = min({_var('a', i + 1)}′, "
                f"{_var('b', j + 1)}′) = min({formatear(a_antes)}, {formatear(b_antes)}) = "
                f"{formatear(cantidad)}.\n"
                f"Actualización: {_var('a', i + 1)}′ = {formatear(a_antes)} − "
                f"{formatear(cantidad)} = {formatear(oferta[i])}; "
                f"{_var('b', j + 1)}′ = {formatear(b_antes)} − {formatear(cantidad)} = "
                f"{formatear(demanda[j])}."
            )
            if cantidad == 0:
                explicacion += " La asignación es 0: se conserva como celda básica (degeneración)."
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=(
                        f"Remanente {orden} de {len(celdas)}: asignar en "
                        f"({self._o(prob, i)}, {self._d(prob, j)})"
                    ),
                    explicacion=explicacion,
                    estado=estado(sin_pen_f, sin_pen_c, seleccion, iteracion + orden),
                    resaltados=((i, j),),
                )
            )

        return self._cerrar(prob, m, n, asignaciones, pasos, estado(sin_pen_f, sin_pen_c, None, 0))

    # ------------------------------------------------------------------ cálculo de penalizaciones
    @staticmethod
    def _linea(
        prob: ProblemaTransporte,
        tipo: str,
        k: int,
        oferta: list[Fraction],
        demanda: list[Fraction],
        filas: set[int],
        columnas: set[int],
    ) -> _Linea:
        if tipo == "fila":
            celdas = [(k, j) for j in sorted(columnas)]
            nombre = Vogel._o(prob, k)
        else:
            celdas = [(i, k) for i in sorted(filas)]
            nombre = Vogel._d(prob, k)
        costos = tuple(prob.costos[i][j] for i, j in celdas)
        ordenados = sorted(costos)
        menor, segundo = ordenados[0], ordenados[1]
        empatadas = tuple(c for c in celdas if prob.costos[c[0]][c[1]] == menor)
        mejor = max(
            empatadas,
            key=lambda c: (min(oferta[c[0]], demanda[c[1]]), -c[0], -c[1]),
        )
        return _Linea(
            tipo=tipo,
            indice=k,
            nombre=nombre,
            costos=costos,
            penalizacion=segundo - menor,
            menor=menor,
            segundo=segundo,
            celda=mejor,
            cantidad=min(oferta[mejor[0]], demanda[mejor[1]]),
            celdas_empatadas=empatadas,
        )

    @classmethod
    def _lineas(
        cls,
        prob: ProblemaTransporte,
        oferta: list[Fraction],
        demanda: list[Fraction],
        filas: set[int],
        columnas: set[int],
    ) -> list[_Linea]:
        """Penalizaciones de todas las líneas vigentes (filas primero, luego columnas)."""
        return [
            *(cls._linea(prob, "fila", i, oferta, demanda, filas, columnas) for i in sorted(filas)),
            *(
                cls._linea(prob, "columna", j, oferta, demanda, filas, columnas)
                for j in sorted(columnas)
            ),
        ]

    @staticmethod
    def _elegir(lineas: list[_Linea]) -> tuple[_Linea, list[str]]:
        """Elige la línea de mayor penalización aplicando los criterios de desempate."""
        mayor = max(x.penalizacion for x in lineas)
        grupo = [x for x in lineas if x.penalizacion == mayor]
        notas: list[str] = []
        if len(grupo) == 1:
            return grupo[0], notas
        notas.append(
            f"Empate de penalización ({formatear(mayor)}) entre "
            f"{', '.join(x.nombre for x in grupo)}."
        )
        menor_costo = min(x.menor for x in grupo)
        if any(x.menor != menor_costo for x in grupo):
            grupo = [x for x in grupo if x.menor == menor_costo]
            notas.append(
                f"Desempate 1 (celda de menor costo, {formatear(menor_costo)}): {_quedan(grupo)}."
            )
        if len(grupo) > 1:
            mayor_cantidad = max(x.cantidad for x in grupo)
            if any(x.cantidad != mayor_cantidad for x in grupo):
                grupo = [x for x in grupo if x.cantidad == mayor_cantidad]
                notas.append(
                    f"Desempate 2 (mayor cantidad asignable, {formatear(mayor_cantidad)}): "
                    f"{_quedan(grupo)}."
                )
        if len(grupo) > 1:
            grupo.sort(key=lambda x: (x.tipo != "fila", x.indice))
            notas.append(
                f"Desempate 3 (filas antes que columnas, menor índice): se elige {grupo[0].nombre}."
            )
        return grupo[0], notas

    # ------------------------------------------------------------------ textos
    @staticmethod
    def _o(prob: ProblemaTransporte, i: int) -> str:
        return f"O{i + 1}" + ("*" if prob.ficticio_origen and i == len(prob.oferta) - 1 else "")

    @staticmethod
    def _d(prob: ProblemaTransporte, j: int) -> str:
        return f"D{j + 1}" + ("*" if prob.ficticio_destino and j == len(prob.demanda) - 1 else "")

    def _paso_inicial(self, original: ProblemaTransporte, prob: ProblemaTransporte) -> Paso:
        base = self.paso_datos(1, original, prob)
        m, n = len(prob.oferta), len(prob.demanda)
        ficticio = (
            " Los orígenes o destinos ficticios se marcan con *."
            if (prob.ficticio_origen or prob.ficticio_destino)
            else ""
        )
        explicacion = (
            f"{base.explicacion}{ficticio}\n"
            "Modelo: minimizar Z = Σᵢ Σⱼ cᵢⱼ·xᵢⱼ  sujeto a  Σⱼ xᵢⱼ = aᵢ (i = 1…m),  "
            "Σᵢ xᵢⱼ = bⱼ (j = 1…n),  xᵢⱼ ≥ 0.\n"
            "Vogel construye una solución básica factible inicial: en cada iteración calcula, para "
            "cada fila y columna vigente, la penalización p = (segundo costo menor) − "
            "(costo menor); "
            "elige la línea de mayor penalización; asigna xᵢⱼ = min(aᵢ′, bⱼ′) en su celda de menor "
            "costo; y elimina la fila o columna agotada. Cuando queda una sola línea vigente, su "
            f"remanente se asigna directamente. Resultado esperado: {m} + {n} − 1 = {m + n - 1} "
            "celdas básicas.\n"
            f"{CRITERIOS_DESEMPATE}"
        )
        estado = {
            **base.estado,
            "penalizaciones_filas": (None,) * m,
            "penalizaciones_columnas": (None,) * n,
            "linea_seleccionada": None,
            "iteracion": 0,
        }
        return replace(base, explicacion=explicacion, estado=estado)

    def _explicar_iteracion(
        self,
        prob: ProblemaTransporte,
        iteracion: int,
        vigentes_f: str,
        vigentes_c: str,
        lineas: list[_Linea],
        elegida: _Linea,
        notas: list[str],
        asignacion: tuple[Fraction, Fraction, Fraction],
        restantes: tuple[Fraction, Fraction],
        cierre: str,
    ) -> str:
        a_antes, b_antes, cantidad = asignacion
        i, j = elegida.celda
        partes = [
            f"Iteración {iteracion}. Filas vigentes: {vigentes_f}. "
            f"Columnas vigentes: {vigentes_c}.",
            "1) Penalizaciones p = (segundo costo menor) − (costo menor), solo celdas vigentes:",
        ]
        for x in lineas:
            costos = ", ".join(formatear(c) for c in x.costos)
            partes.append(
                f"   p({x.nombre}) = {formatear(x.segundo)} − {formatear(x.menor)} = "
                f"{formatear(x.penalizacion)}    (costos vigentes: {costos})"
            )
        mayor = elegida.penalizacion
        conjunto = ", ".join(formatear(x.penalizacion) for x in lineas)
        partes.append(
            f"2) Selección: máx{{{conjunto}}} = {formatear(mayor)}, línea {elegida.nombre}."
        )
        partes.extend(f"   {nota}" for nota in notas)
        celda_texto = (
            f"3) Celda de menor costo en {elegida.nombre}: {_var('c', i + 1, j + 1)} = "
            f"{formatear(elegida.menor)}, es decir ({self._o(prob, i)}, {self._d(prob, j)})."
        )
        if len(elegida.celdas_empatadas) > 1:
            empatadas = ", ".join(
                f"({self._o(prob, a)}, {self._d(prob, b)})" for a, b in elegida.celdas_empatadas
            )
            celda_texto += (
                f" Empate de costo entre {empatadas}: se toma la que permite asignar más y, si "
                "persiste, la de menor índice."
            )
        partes.append(celda_texto)
        partes.append(
            f"4) Asignación: {_var('x', i + 1, j + 1)} = min({_var('a', i + 1)}′, "
            f"{_var('b', j + 1)}′) = min({formatear(a_antes)}, {formatear(b_antes)}) = "
            f"{formatear(cantidad)}."
        )
        partes.append(
            f"5) Actualización: {_var('a', i + 1)}′ = {formatear(a_antes)} − {formatear(cantidad)} "
            f"= {formatear(restantes[0])};  {_var('b', j + 1)}′ = {formatear(b_antes)} − "
            f"{formatear(cantidad)} = {formatear(restantes[1])}. {cierre}"
        )
        return "\n".join(partes)

    # ------------------------------------------------------------------ cierre
    def _cerrar(
        self,
        prob: ProblemaTransporte,
        m: int,
        n: int,
        asignaciones: Asignaciones,
        pasos: list[Paso],
        estado_final: dict[str, object],
    ) -> Solucion:
        costo = self.costo_total(asignaciones, prob.costos)
        degenerada = any(cant == 0 for cant in asignaciones.values())
        ordenadas = sorted(asignaciones.items())
        terminos = " + ".join(
            f"{formatear(cant)}×{formatear(prob.costos[a][b])}" for (a, b), cant in ordenadas
        )
        detalle = "\n".join(
            f"   {_var('x', a + 1, b + 1)} = {formatear(cant)},  {_var('c', a + 1, b + 1)} = "
            f"{formatear(prob.costos[a][b])}"
            for (a, b), cant in ordenadas
        )
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Resumen",
                explicacion=(
                    f"Costo total: Z = Σ cᵢⱼ·xᵢⱼ = {terminos} = {formatear(costo)}.\n"
                    f"Celdas básicas: {len(asignaciones)} (m + n − 1 = {m} + {n} − 1 = "
                    f"{m + n - 1}).\n"
                    f"{detalle}\n"
                    "Es una solución básica factible inicial: satisface todas las ofertas y "
                    "demandas, pero no se garantiza que sea óptima."
                ),
                estado={**estado_final, "costo_total": costo},
            )
        )
        mensajes = (
            ["La solución es degenerada: incluye una asignación igual a cero."]
            if degenerada
            else []
        )
        return Solucion(
            tipo=TipoSolucion.BASICA_FACTIBLE,
            valores={
                "asignaciones": dict(asignaciones),
                "celdas_basicas": len(asignaciones),
                "degenerada": degenerada,
                "ficticio_origen": prob.ficticio_origen,
                "ficticio_destino": prob.ficticio_destino,
            },
            objetivo=Fraction(costo),
            pasos=pasos,
            mensajes=mensajes,
        )
