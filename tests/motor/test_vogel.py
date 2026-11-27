"""Pruebas del método de Vogel: casos de referencia, empates, degeneración y propiedades."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.ejemplos import transporte_clasico
from plataforma_io.motor.modelos import TipoSolucion
from plataforma_io.motor.transporte.noroeste import EsquinaNoroeste
from plataforma_io.motor.transporte.problema import ProblemaTransporte
from plataforma_io.motor.transporte.vogel import Vogel


def _taha() -> ProblemaTransporte:
    """Ejemplo 5.3-1 de Taha (Investigación de operaciones): Vogel da Z = 475."""
    return ProblemaTransporte.desde_numeros(
        [15, 25, 10], [5, 15, 15, 15], [[10, 2, 20, 11], [12, 7, 9, 20], [4, 14, 16, 18]]
    )


def _es_arbol(celdas, m: int, n: int) -> bool:
    """Las celdas básicas deben formar un árbol generador del grafo bipartito (sin ciclos)."""
    padre = list(range(m + n))

    def raiz(x: int) -> int:
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for i, j in celdas:
        a, b = raiz(i), raiz(m + j)
        if a == b:
            return False
        padre[a] = b
    return len({raiz(x) for x in range(m + n)}) == 1


def _verificar_factible(prob: ProblemaTransporte, asig) -> None:
    for i, oferta in enumerate(prob.oferta):
        assert sum(c for (a, _), c in asig.items() if a == i) == oferta
    for j, demanda in enumerate(prob.demanda):
        assert sum(c for (_, b), c in asig.items() if b == j) == demanda
    assert all(c >= 0 for c in asig.values())


def test_vogel_taha_coincide_con_la_referencia():
    sol = Vogel(_taha()).resolver()
    assert sol.tipo == TipoSolucion.BASICA_FACTIBLE
    assert sol.objetivo == 475
    assert sol.valores["asignaciones"] == {
        (2, 0): 5,
        (0, 1): 15,
        (1, 1): 0,
        (1, 2): 15,
        (1, 3): 10,
        (2, 3): 5,
    }


def test_vogel_ejemplo_clasico_calculado_a_mano():
    # Iter. 1: p(O3)=14 es la mayor -> x31=5. Iter. 2: p(O1)=11 -> x12=15 (degenera: se
    # elimina O1 y D2 queda en 0). Resto: O2 y O3 contra D2, D3, D4.
    sol = Vogel(transporte_clasico()).resolver()
    assert sol.objetivo == 425
    assert sol.objetivo < EsquinaNoroeste(transporte_clasico()).resolver().objetivo
    assert sol.valores["degenerada"] is True
    assert sol.mensajes


def test_vogel_primera_iteracion_expone_penalizaciones():
    pasos = Vogel(transporte_clasico()).resolver().pasos
    e = pasos[1].estado
    assert e["penalizaciones_filas"] == (10, 2, 14)
    assert e["penalizaciones_columnas"] == (10, 7, 7, 7)
    assert e["linea_seleccionada"] == ("fila", 2)
    assert pasos[1].resaltados == ((2, 0),)
    assert e["asignaciones"] == {(2, 0): 5}
    # Las líneas eliminadas aparecen como None en las iteraciones siguientes.
    assert pasos[2].estado["penalizaciones_columnas"][0] is None


def test_vogel_empate_de_penalizacion_se_resuelve_y_se_explica():
    # Penalizaciones: O1=1, O2=1, D1=1, D2=1; todas empatadas. Costo mínimo: O1/D1 (1 en c11).
    p = ProblemaTransporte.desde_numeros([5, 5], [5, 5], [[1, 2], [2, 3]])
    sol = Vogel(p).resolver()
    it1 = sol.pasos[1]
    assert it1.resaltados == ((0, 0),)
    assert "Empate de penalización" in it1.explicacion
    assert sol.objetivo == 1 * 5 + 3 * 5


def test_vogel_desempate_por_mayor_cantidad_y_luego_por_tipo_e_indice():
    # Las cuatro líneas tienen penalización 2 y costo mínimo 1; la celda (O2, D2) permite asignar
    # 8 (> 2), y como O2 y D2 vuelven a empatar, se elige la fila (filas antes que columnas).
    p = ProblemaTransporte.desde_numeros([2, 8], [2, 8], [[1, 3], [3, 1]])
    it1 = Vogel(p).resolver().pasos[1]
    assert "Desempate 2" in it1.explicacion and "Desempate 3" in it1.explicacion
    assert "Desempate 1" not in it1.explicacion  # el costo mínimo no separó a ninguna línea
    assert it1.estado["linea_seleccionada"] == ("fila", 1)
    assert it1.resaltados == ((1, 1),)


def test_vogel_empate_de_costo_dentro_de_la_linea():
    # Con todos los costos iguales las penalizaciones son 0 y hay empates por todos lados.
    p = ProblemaTransporte.desde_numeros([4, 6], [3, 7], [[2, 2], [2, 2]])
    sol = Vogel(p).resolver()
    it1 = sol.pasos[1]
    assert "Empate de costo" in it1.explicacion
    assert it1.resaltados == ((1, 1),)  # la mayor cantidad asignable (6) está en (O2, D2)
    assert sol.objetivo == 2 * 10


def test_vogel_desbalanceado_destino_ficticio():
    p = ProblemaTransporte.desde_numeros([20, 30], [10, 10, 10], [[1, 2, 3], [4, 5, 6]])
    sol = Vogel(p).resolver()
    assert sol.valores["ficticio_destino"] is True
    assert sol.valores["celdas_basicas"] == 2 + 4 - 1
    _verificar_factible(p.balancear(), sol.valores["asignaciones"])
    assert "destino ficticio" in sol.pasos[0].explicacion
    assert sol.objetivo == 90  # el ficticio absorbe 20 unidades a costo 0


def test_vogel_desbalanceado_origen_ficticio():
    p = ProblemaTransporte.desde_numeros([10], [6, 8], [[1, 2]])
    sol = Vogel(p).resolver()
    assert sol.valores["ficticio_origen"] is True
    _verificar_factible(p.balancear(), sol.valores["asignaciones"])
    assert sol.objetivo == 6 * 1 + 4 * 2 + 4 * 0


@pytest.mark.parametrize(
    ("oferta", "demanda", "costos", "esperado"),
    [
        ([7], [3, 4], [[2, 5]], 2 * 3 + 5 * 4),  # una sola fila: todo es remanente
        ([3, 4], [7], [[2], [5]], 2 * 3 + 5 * 4),  # una sola columna
        ([6], [6], [[4]], 24),  # 1×1
    ],
)
def test_vogel_dimensiones_degeneradas_sin_iteraciones_con_penalizacion(
    oferta, demanda, costos, esperado
):
    sol = Vogel(ProblemaTransporte.desde_numeros(oferta, demanda, costos)).resolver()
    assert sol.objetivo == esperado
    assert all(p.estado["penalizaciones_filas"] == (None,) * len(oferta) for p in sol.pasos)


def test_vogel_con_fracciones_y_decimales_es_exacto():
    p = ProblemaTransporte.desde_numeros(["5/2", "5/2"], [3, 2], [["1/3", "0.5"], ["2/3", 1]])
    sol = Vogel(p).resolver()
    _verificar_factible(p, sol.valores["asignaciones"])
    assert isinstance(sol.objetivo, Fraction)
    assert sol.objetivo == sum(
        c * p.costos[i][j] for (i, j), c in sol.valores["asignaciones"].items()
    )


def test_vogel_pasos_consecutivos_inicio_y_resumen():
    pasos = Vogel(transporte_clasico()).resolver().pasos
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))
    assert pasos[0].titulo == "Datos del problema"
    assert pasos[-1].titulo == "Resumen"
    assert pasos[-1].estado["costo_total"] == 425
    assert all(p.explicacion for p in pasos)
    assert all(len(p.resaltados) == 1 for p in pasos[1:-1])
    # cada paso incluye las claves de Vogel exigidas por el contrato
    assert all("penalizaciones_filas" in p.estado for p in pasos)
    assert len(pasos) == len(pasos[-1].estado["asignaciones"]) + 2


def test_vogel_pasos_no_comparten_estado_mutable():
    pasos = Vogel(transporte_clasico()).resolver().pasos
    assert len(pasos[1].estado["asignaciones"]) == 1
    assert len(pasos[2].estado["asignaciones"]) == 2


def test_vogel_es_determinista():
    a = Vogel(_taha()).resolver()
    b = Vogel(_taha()).resolver()
    assert a.valores["asignaciones"] == b.valores["asignaciones"]
    assert [p.explicacion for p in a.pasos] == [p.explicacion for p in b.pasos]


@pytest.mark.parametrize(
    ("oferta", "demanda", "costos", "campo"),
    [
        ([], [1], [], "problema"),
        ([1], [1], [[1, 2]], "costos"),
        ([-1], [1], [[1]], "oferta"),
        ([1], [-1], [[1]], "demanda"),
    ],
)
def test_vogel_validacion(oferta, demanda, costos, campo):
    metodo = Vogel(ProblemaTransporte.desde_numeros(oferta, demanda, costos))
    assert campo in {e.campo for e in metodo.validar()}
    with pytest.raises(ProblemaInvalido):
        metodo.resolver()


def test_vogel_propiedades_en_dos_mil_problemas_aleatorios():
    rng = random.Random(7)
    for _ in range(2000):
        m, n = rng.randint(1, 7), rng.randint(1, 7)
        original = ProblemaTransporte.desde_numeros(
            [rng.randint(0, 25) for _ in range(m)],
            [rng.randint(0, 25) for _ in range(n)],
            [[rng.randint(0, 9) for _ in range(n)] for _ in range(m)],
        )
        prob = original.balancear()
        mm, nn = len(prob.oferta), len(prob.demanda)
        sol = Vogel(original).resolver()
        asig = sol.valores["asignaciones"]
        _verificar_factible(prob, asig)
        assert len(asig) == mm + nn - 1
        assert _es_arbol(asig.keys(), mm, nn), "las celdas básicas forman un ciclo"
        assert sol.objetivo == sum(c * prob.costos[i][j] for (i, j), c in asig.items())
        assert len(sol.pasos) == len(asig) + 2


def test_vogel_nunca_es_mejor_que_el_optimo_de_scipy():
    linprog = pytest.importorskip("scipy.optimize").linprog
    rng = random.Random(11)
    for _ in range(150):
        m, n = rng.randint(2, 5), rng.randint(2, 5)
        total = rng.randint(10, 40)
        cortes_o = sorted(rng.randint(0, total) for _ in range(m - 1))
        cortes_d = sorted(rng.randint(0, total) for _ in range(n - 1))
        oferta = [b - a for a, b in zip([0, *cortes_o], [*cortes_o, total], strict=True)]
        demanda = [b - a for a, b in zip([0, *cortes_d], [*cortes_d, total], strict=True)]
        costos = [[rng.randint(1, 15) for _ in range(n)] for _ in range(m)]
        p = ProblemaTransporte.desde_numeros(oferta, demanda, costos)
        a_eq = [[1 if k // n == i else 0 for k in range(m * n)] for i in range(m)]
        a_eq += [[1 if k % n == j else 0 for k in range(m * n)] for j in range(n)]
        res = linprog(
            [c for fila in costos for c in fila],
            A_eq=a_eq,
            b_eq=[*oferta, *demanda],
            bounds=(0, None),
            method="highs",
        )
        assert res.success
        assert Vogel(p).resolver().objetivo >= round(res.fun) - 1e-9
