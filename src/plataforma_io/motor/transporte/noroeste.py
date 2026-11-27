"""Método de la Esquina Noroeste.

Solución básica factible inicial que ignora los costos: se asigna desde la celda superior
izquierda, avanzando a la derecha o hacia abajo. Cada paso avanza exactamente una posición del
camino que va de (O1, D1) a (Om, Dn), por lo que el resultado siempre tiene ``m + n − 1`` celdas
básicas (las asignaciones nulas se conservan: solución degenerada) y esas celdas forman un camino
escalonado, es decir, un árbol: una base válida para un método de optimización.
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction

from plataforma_io.motor.modelos import Paso, Solucion, TipoSolucion, formatear
from plataforma_io.motor.transporte.base import (
    Asignaciones,
    MetodoTransporte,
    estado_transporte,
)
from plataforma_io.motor.transporte.notacion import (
    MODELO_TRANSPORTE,
    nombre_destino,
    nombre_origen,
    nota_ficticio,
    var,
)
from plataforma_io.motor.transporte.problema import ProblemaTransporte


class EsquinaNoroeste(MetodoTransporte):
    """Solución básica factible inicial: se asigna desde la celda superior izquierda."""

    nombre = "Esquina Noroeste"

    def resolver(self) -> Solucion:
        self._exigir_valido()
        original = self.problema
        prob = original.balancear()
        m, n = len(prob.oferta), len(prob.demanda)
        oferta, demanda = list(prob.oferta), list(prob.demanda)
        asignaciones: Asignaciones = {}
        filas_agotadas: set[int] = set()
        columnas_agotadas: set[int] = set()
        pasos: list[Paso] = [self._paso_inicial(original, prob)]

        def estado() -> dict[str, object]:
            return estado_transporte(
                prob, asignaciones, oferta, demanda, filas_agotadas, columnas_agotadas
            )

        i = j = 0
        while i < m and j < n:
            o, d = nombre_origen(prob, i), nombre_destino(prob, j)
            disponible, requerido = oferta[i], demanda[j]
            cantidad = min(disponible, requerido)
            asignaciones[(i, j)] = cantidad
            oferta[i] -= cantidad
            demanda[j] -= cantidad
            agota_fila, agota_columna = oferta[i] == 0, demanda[j] == 0

            explicacion = (
                f"Esquina noroeste vigente: celda ({o}, {d}).\n"
                f"Asignación: {var('x', i + 1, j + 1)} = min({var('a', i + 1)}′, "
                f"{var('b', j + 1)}′) = min({formatear(disponible)}, {formatear(requerido)}) = "
                f"{formatear(cantidad)}.\n"
                f"Actualización: {var('a', i + 1)}′ = {formatear(disponible)} − "
                f"{formatear(cantidad)} = {formatear(oferta[i])};  {var('b', j + 1)}′ = "
                f"{formatear(requerido)} − {formatear(cantidad)} = {formatear(demanda[j])}."
            )
            if cantidad == 0:
                explicacion += (
                    " La asignación es 0 (hay una oferta o una demanda igual a 0): se conserva "
                    "como celda básica (degeneración)."
                )
            if agota_fila and agota_columna:
                filas_agotadas.add(i)
                if i < m - 1:
                    # Solo se elimina la fila: la columna conserva demanda 0 y la siguiente
                    # asignación será 0, lo que mantiene m + n − 1 celdas básicas.
                    explicacion += (
                        f"\nSe agotan a la vez la oferta de {o} y la demanda de {d}; se elimina "
                        "solo la fila y la columna conserva demanda 0, por lo que la siguiente "
                        "asignación será 0 (solución degenerada)."
                    )
                    i += 1
                else:
                    columnas_agotadas.add(j)
                    if j == n - 1:
                        explicacion += (
                            f"\nSe agotan la última oferta ({o}) y la última demanda ({d})."
                        )
                    else:
                        explicacion += (
                            f"\nSe agotan la última oferta ({o}) y la demanda de {d}; las "
                            "columnas restantes tienen demanda 0 y recibirán asignaciones 0 "
                            "(solución degenerada)."
                        )
                    j += 1
            elif agota_fila:
                filas_agotadas.add(i)
                explicacion += f"\nSe agota la oferta de {o}: se pasa a la fila siguiente."
                i += 1
            else:
                columnas_agotadas.add(j)
                explicacion += f"\nSe satisface la demanda de {d}: se pasa a la columna siguiente."
                j += 1

            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo=f"Asignar en ({o}, {d})",
                    explicacion=explicacion,
                    estado=estado(),
                    resaltados=(next(reversed(asignaciones)),),
                )
            )

        costo = self.costo_total(asignaciones, prob.costos)
        degenerada = any(cant == 0 for cant in asignaciones.values())
        ordenadas = sorted(asignaciones.items())
        terminos = " + ".join(
            f"{formatear(cant)}×{formatear(prob.costos[a][b])}" for (a, b), cant in ordenadas
        )
        detalle = "\n".join(
            f"   {var('x', a + 1, b + 1)} = {formatear(cant)},  {var('c', a + 1, b + 1)} = "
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
                    "demandas, pero como el método no considera los costos no se garantiza que "
                    "sea óptima."
                ),
                estado={**estado(), "costo_total": costo},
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

    def _paso_inicial(self, original: ProblemaTransporte, prob: ProblemaTransporte) -> Paso:
        base = self.paso_datos(1, original, prob)
        m, n = len(prob.oferta), len(prob.demanda)
        explicacion = (
            f"{base.explicacion}{nota_ficticio(prob)}\n"
            f"{MODELO_TRANSPORTE}\n"
            "Esquina Noroeste construye una solución básica factible inicial sin considerar los "
            "costos: parte de la celda (O1, D1), asigna xᵢⱼ = min(aᵢ′, bⱼ′) (aᵢ′ y bⱼ′ son la "
            "oferta y la demanda restantes), elimina la fila o columna agotada y avanza a la "
            f"derecha o hacia abajo. Resultado esperado: {m} + {n} − 1 = {m + n - 1} celdas "
            "básicas."
        )
        return replace(base, explicacion=explicacion)
