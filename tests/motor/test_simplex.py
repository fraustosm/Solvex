"""Pruebas del Simplex: casos de referencia, casos especiales y comparación con SciPy."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.ejemplos import lineal_clasico
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.lineal.region import calcular_region
from plataforma_io.motor.lineal.simplex import Simplex
from plataforma_io.motor.modelos import TipoSolucion


def _p(maximizar, objetivo, restricciones):
    return ProblemaLineal.desde_numeros(maximizar, objetivo, restricciones)


def test_wyndor_optimo_precios_sombra_y_holguras():
    sol = Simplex(lineal_clasico()).resolver()
    assert sol.tipo == TipoSolucion.OPTIMA
    assert sol.objetivo == 36
    assert sol.valores["x"] == (2, 6)
    assert sol.valores["holguras"] == (2, 0, 0)
    assert sol.valores["precios_sombra"] == (0, Fraction(3, 2), 1)
    assert sol.valores["iteraciones"] == 2
    assert sol.valores["degenerada"] is False
    assert not sol.mensajes


def test_pasos_de_wyndor_dos_por_iteracion_con_pivote_resaltado():
    pasos = Simplex(lineal_clasico()).resolver().pasos
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))
    assert [p.titulo.split(":")[0] for p in pasos[:3]] == [
        "Problema y forma estándar",
        "Iteración 1",
        "Iteración 1",
    ]
    assert pasos[-1].titulo == "Solución óptima"
    seleccion = pasos[1]
    assert seleccion.resaltados == ((2, 1),)  # fila de s₂ (tabla fila 2), columna x₂
    assert seleccion.estado["razones"] == (None, 6, 9)
    assert seleccion.estado["columna_pivote"] == 1 and seleccion.estado["fila_pivote"] == 1
    assert "2) Razón mínima" in seleccion.explicacion
    assert pasos[0].estado["tabla"][0][:2] == (-3, -5)  # fila Z = −c
    assert pasos[-1].estado["tabla"][0][-1] == 36
    assert pasos[1].estado["recorrido"] == ((0, 0),)
    assert pasos[-1].estado["recorrido"] == ((0, 0), (0, 6), (2, 6))


def test_minimizacion_se_convierte_a_maximizar_el_negativo():
    p = _p(False, [-1, -1], [([1, 2], "<=", 4), ([3, 1], "<=", 6)])
    sol = Simplex(p).resolver()
    assert sol.objetivo == Fraction(-14, 5)
    assert sol.valores["x"] == (Fraction(8, 5), Fraction(6, 5))
    assert "Z′ = −Z" in sol.pasos[0].explicacion
    assert sol.pasos[0].estado["etiqueta_z"] == "Z′"


def test_no_acotado():
    sol = Simplex(_p(True, [1, 1], [([1, -1], "<=", 4)])).resolver()
    assert sol.tipo == TipoSolucion.NO_ACOTADA
    assert sol.objetivo is None
    assert sol.pasos[-1].titulo == "Solución no acotada"
    assert "no acotado" in sol.pasos[-1].explicacion
    assert any("no acotada" in m for m in sol.mensajes)


def test_optimos_alternativos():
    sol = Simplex(_p(True, [1, 1], [([1, 1], "<=", 4), ([1, 0], "<=", 3)])).resolver()
    assert sol.objetivo == 4
    assert sol.valores["optimos_alternativos"]
    assert any("alternativos" in m for m in sol.mensajes)
    assert "Óptimos alternativos" in sol.pasos[-1].explicacion


def test_degeneracion_por_empate_en_la_razon_minima():
    sol = Simplex(_p(True, [2, 1], [([1, 1], "<=", 4), ([1, 0], "<=", 4)])).resolver()
    assert sol.valores["degenerada"] is True
    assert sol.objetivo == 8
    assert any("degeneración" in m for m in sol.mensajes)
    assert "Empate en la razón mínima" in sol.pasos[1].explicacion


def test_ejemplo_de_beale_no_cicla():
    # Ejemplo clásico de ciclado con Dantzig puro; el óptimo (verificado con SciPy) es Z = 5/4.
    p = _p(
        True,
        ["3/4", -20, "1/2", -6],
        [
            (["1/4", -8, -1, 9], "<=", 0),
            (["1/2", -12, "-1/2", 3], "<=", 0),
            ([0, 0, 1, 0], "<=", 1),
        ],
    )
    sol = Simplex(p).resolver()
    assert sol.objetivo == Fraction(5, 4)
    assert sol.valores["x"] == (1, 0, 1, 0)
    assert any("Bland" in paso.explicacion for paso in sol.pasos)


def test_regla_de_bland_da_el_mismo_optimo():
    a = Simplex(lineal_clasico()).resolver()
    b = Simplex(lineal_clasico(), regla="bland").resolver()
    assert a.objetivo == b.objetivo == 36
    assert "regla de Bland" in b.pasos[1].explicacion
    with pytest.raises(ValueError):
        Simplex(lineal_clasico(), regla="otra")


def test_restriccion_mayor_igual_con_lado_derecho_cero_se_normaliza():
    # x₁ − x₂ ≥ 0 equivale a −x₁ + x₂ ≤ 0 y no necesita artificial.
    p = _p(True, [1, 2], [([1, -1], ">=", 0), ([1, 1], "<=", 4)])
    sol = Simplex(p).resolver()
    assert sol.objetivo == 6 and sol.valores["x"] == (2, 2)
    assert "multiplicó por −1" in sol.pasos[0].explicacion
    # precio sombra en el sentido de la restricción ORIGINAL: con x₁ − x₂ ≥ δ, Z = 6 − δ/2
    assert sol.valores["precios_sombra"][0] == Fraction(-1, 2)


@pytest.mark.parametrize("restriccion", [([1, 1], ">=", 2), ([1, 1], "=", 2), ([1, 1], "<=", -1)])
def test_restricciones_que_requieren_artificiales_se_rechazan_con_mensaje(restriccion):
    metodo = Simplex(_p(True, [1, 1], [restriccion]))
    errores = metodo.validar()
    assert [e.campo for e in errores] == ["restriccion_1"]
    assert "Dos Fases" in errores[0].mensaje
    with pytest.raises(ProblemaInvalido):
        metodo.resolver()


def test_validacion_sin_variables_ni_restricciones():
    assert {e.campo for e in Simplex(_p(True, [], [])).validar()} == {"objetivo", "restricciones"}


def test_con_fracciones_y_decimales():
    p = _p(True, ["1/2", "0.25"], [(["1/3", 1], "<=", "7/2"), ([1, "0.5"], "<=", 3)])
    sol = Simplex(p).resolver()
    x = sol.valores["x"]
    assert sol.objetivo == Fraction(1, 2) * x[0] + Fraction(1, 4) * x[1]


def test_pasos_no_comparten_estado_mutable():
    pasos = Simplex(lineal_clasico()).resolver().pasos
    assert pasos[0].estado["tabla"] != pasos[-1].estado["tabla"]
    assert pasos[0].estado["base"] == (2, 3, 4)


def test_region_factible_de_wyndor():
    r = calcular_region(lineal_clasico())
    vertices = {(float(x), float(y)) for x, y in r["vertices"]}
    assert vertices == {(0, 0), (4, 0), (4, 3), (2, 6), (0, 6)}
    assert r["acotada"] is True
    assert calcular_region(_p(True, [1, 1, 1], [([1, 1, 1], "<=", 1)])) is None
    no_acotada = calcular_region(_p(True, [1, 1], [([1, -1], "<=", 4)]))
    assert no_acotada["acotada"] is False


def test_problema_a_dict_y_desde_dict():
    p = _p(False, ["1/2", -3], [([1, "2/3"], "<=", 5), ([0, 1], ">=", 1), ([1, 1], "=", 2)])
    assert ProblemaLineal.desde_dict(p.a_dict()) == p


def _aleatorio(rng):
    n, m = rng.randint(1, 5), rng.randint(1, 5)
    return (
        rng.random() < 0.5,
        [rng.randint(-4, 9) for _ in range(n)],
        [([rng.randint(-3, 9) for _ in range(n)], "<=", rng.randint(0, 30)) for _ in range(m)],
    )


def test_simplex_coincide_con_scipy_en_cuatrocientos_problemas():
    linprog = pytest.importorskip("scipy.optimize").linprog
    rng = random.Random(2026)
    comparados = 0
    for _ in range(400):
        maximizar, c, restricciones = _aleatorio(rng)
        p = _p(maximizar, c, restricciones)
        sol = Simplex(p).resolver()
        a = [[float(x) for x in r.coeficientes] for r in p.restricciones]
        b = [float(r.lado_derecho) for r in p.restricciones]
        c_min = [-float(x) if maximizar else float(x) for x in c]
        ref = linprog(c_min, A_ub=a, b_ub=b, bounds=(0, None), method="highs")
        if ref.status == 3:  # no acotado
            assert sol.tipo == TipoSolucion.NO_ACOTADA
            continue
        assert ref.status == 0 and sol.tipo == TipoSolucion.OPTIMA
        esperado = -ref.fun if maximizar else ref.fun
        assert float(sol.objetivo) == pytest.approx(esperado, abs=1e-7)
        # la solución es factible y su objetivo coincide con c·x
        x = sol.valores["x"]
        assert all(v >= 0 for v in x)
        for r in p.restricciones:
            assert sum(co * v for co, v in zip(r.coeficientes, x, strict=True)) <= r.lado_derecho
        assert sol.objetivo == sum(co * v for co, v in zip(p.objetivo, x, strict=True))
        # precios sombra: solo comparables si el dual es único (sin degeneración ni alternativos)
        if not sol.valores["degenerada"] and not sol.valores["optimos_alternativos"]:
            marginales = ref.ineqlin.marginals
            for y, marginal in zip(sol.valores["precios_sombra"], marginales, strict=True):
                esperado_y = -marginal if maximizar else marginal
                assert float(y) == pytest.approx(esperado_y, abs=1e-7)
        comparados += 1
    assert comparados > 150


def test_dualidad_fuerte_y_holguras_complementarias():
    rng = random.Random(3)
    for _ in range(300):
        maximizar, c, restricciones = _aleatorio(rng)
        p = _p(maximizar, c, restricciones)
        sol = Simplex(p).resolver()
        if sol.tipo != TipoSolucion.OPTIMA:
            continue
        # Σ yᵢ·bᵢ = Z (dualidad fuerte; todas las variables x ≥ 0 y restricciones ≤)
        y = sol.valores["precios_sombra"]
        assert (
            sum(yi * r.lado_derecho for yi, r in zip(y, p.restricciones, strict=True))
            == sol.objetivo
        )
        # holgura complementaria: yᵢ·sᵢ = 0
        assert all(yi * si == 0 for yi, si in zip(y, sol.valores["holguras"], strict=True))
