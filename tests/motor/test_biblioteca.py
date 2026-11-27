"""Cada ejemplo precargado debe resolverse y dar exactamente el resultado que anuncia."""

import pytest

from plataforma_io.motor.biblioteca import EJEMPLOS_DE, ejemplos_de
from plataforma_io.motor.ejemplos import (
    grafo_arbol,
    grafo_dijkstra,
    grafo_floyd,
    grafo_flujo,
    lineal_clasico,
    lineal_dos_fases,
    transporte_clasico,
)
from plataforma_io.motor.registro import METODOS

CASOS = [(clave, i) for clave, lista in EJEMPLOS_DE.items() for i in range(len(lista))]


def test_todos_los_metodos_tienen_varios_ejemplos():
    assert set(EJEMPLOS_DE) == set(METODOS)
    assert all(len(lista) >= 4 for lista in EJEMPLOS_DE.values())
    assert ejemplos_de("no_existe") == ()


def test_los_nombres_de_cada_metodo_son_unicos_y_hay_texto():
    for lista in EJEMPLOS_DE.values():
        assert len({e.nombre for e in lista}) == len(lista)
        assert all(e.descripcion and e.esperado for e in lista)


def test_el_primer_ejemplo_es_el_clasico_que_carga_el_boton_por_omision():
    primero = {c: ejemplos_de(c)[0].problema for c in EJEMPLOS_DE}
    assert primero["noroeste"] == primero["vogel"] == transporte_clasico()
    assert primero["simplex"] == lineal_clasico()
    assert primero["dos_fases"] == lineal_dos_fases()
    assert primero["dijkstra"] == grafo_dijkstra()
    assert primero["floyd_warshall"] == grafo_floyd()
    assert primero["kruskal"] == primero["prim"] == grafo_arbol()
    assert primero["flujo_maximo"] == grafo_flujo()


@pytest.mark.parametrize(("clave", "i"), CASOS)
def test_cada_ejemplo_da_el_resultado_anunciado(clave, i):
    ejemplo = ejemplos_de(clave)[i]
    solucion = METODOS[clave].clase(ejemplo.problema).resolver()
    assert solucion.tipo == ejemplo.tipo, ejemplo.nombre
    assert solucion.objetivo == ejemplo.objetivo, ejemplo.nombre
    assert solucion.pasos and all(p.explicacion for p in solucion.pasos)
