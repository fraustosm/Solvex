"""Pruebas de Dos Fases: referencia, infactibilidad, redundancia y comparación con SciPy."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.ejemplos import lineal_clasico, lineal_dos_fases
from plataforma_io.motor.lineal.dos_fases import DosFases
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.lineal.simplex import Simplex
from plataforma_io.motor.modelos import TipoSolucion


def _p(maximizar, objetivo, restricciones):
    return ProblemaLineal.desde_numeros(maximizar, objetivo, restricciones)


def test_terapia_de_radiacion_de_hillier():
    sol = DosFases(lineal_dos_fases()).resolver()
    assert sol.tipo == TipoSolucion.OPTIMA
    assert sol.objetivo == Fraction(21, 4)
    assert sol.valores["x"] == (Fraction(15, 2), Fraction(9, 2))
    assert sol.valores["holguras"] == (0, 0, Fraction(3, 10))
    assert sol.valores["iteraciones_fase1"] == 3
    assert sol.valores["w_fase1"] == 0


def test_las_fases_se_muestran_por_separado_con_transicion():
    pasos = DosFases(lineal_dos_fases()).resolver().pasos
    titulos = [p.titulo for p in pasos]
    assert titulos[0] == "Problema y forma estándar"
    assert titulos[1] == "Fase I: preparar la fila W′"
    assert any(t.startswith("Fase I · Iteración") for t in titulos)
    i_fin = titulos.index("Fin de la Fase I: problema factible")
    assert titulos[i_fin + 1] == "Inicio de la Fase II"
    assert all(t.startswith("Fase II · ") for t in titulos[i_fin + 2 : -1])
    assert titulos[-1] == "Solución óptima"
    fases = [p.estado["fase"] for p in pasos]
    assert fases[: i_fin + 1] == [1] * (i_fin + 1) and set(fases[i_fin + 1 :]) == {2}
    # la fase I trabaja con W y tiene las artificiales; la fase II ya no
    assert pasos[2].estado["nombre_obj"] == "W" and pasos[2].estado["artificiales"]
    assert pasos[-1].estado["nombre_obj"] == "Z" and not pasos[-1].estado["artificiales"]
    assert len(pasos[-1].estado["nombres"]) == 2 + 2  # x₁, x₂, s₁, e₃
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))


def test_forma_estandar_lista_holguras_excesos_y_artificiales():
    texto = DosFases(lineal_dos_fases()).resolver().pasos[0].explicacion
    assert "holgura s₁" in texto and "exceso e₃" in texto and "artificial a₂, a₃" in texto
    assert (
        "−e₃ + a₃" in texto.replace(" ", "").replace("−e₃+a₃", "−e₃ + a₃") or "− e₃ + a₃" in texto
    )
    assert "Fase I: minimizar W = a₂ + a₃" in texto


def test_infactible_se_detecta_en_la_fase_I():
    sol = DosFases(_p(True, [1], [([1], "<=", 1), ([1], ">=", 2)])).resolver()
    assert sol.tipo == TipoSolucion.INFACTIBLE
    assert sol.objetivo is None
    assert sol.pasos[-1].titulo == "Fin de la Fase I: problema infactible"
    assert "W* = 1" in sol.pasos[-1].explicacion
    assert any("infactible" in m for m in sol.mensajes)


def test_no_acotado_en_la_fase_II():
    sol = DosFases(_p(True, [1, 1], [([1, -1], ">=", 1)])).resolver()
    assert sol.tipo == TipoSolucion.NO_ACOTADA
    assert sol.pasos[-1].titulo == "Fase II · Solución no acotada"


def test_restriccion_redundante_se_elimina():
    # x₁ + x₂ = 2 y 2x₁ + 2x₂ = 4 son la misma restricción.
    p = _p(True, [1, 2], [([1, 1], "=", 2), ([2, 2], "=", 4)])
    sol = DosFases(p).resolver()
    assert sol.objetivo == 4 and sol.valores["x"] == (0, 2)
    assert sol.valores["redundantes"] == [2]
    assert any("redundantes" in m for m in sol.mensajes)
    assert any("redundante" in paso.titulo for paso in sol.pasos)
    assert sol.valores["precios_sombra"][1] == 0


def test_artificial_degenerada_en_la_base_se_saca_pivoteando():
    # x₁ + x₂ = 0 hace que la artificial quede en la base con valor 0 tras la fase I.
    p = _p(False, [1, 1], [([1, 1], "=", 0), ([1, 0], "<=", 5)])
    sol = DosFases(p).resolver()
    assert sol.tipo == TipoSolucion.OPTIMA and sol.objetivo == 0
    assert sol.valores["degenerada"] is True


def test_sin_artificiales_se_omite_la_fase_I_y_coincide_con_el_simplex():
    a = DosFases(lineal_clasico()).resolver()
    b = Simplex(lineal_clasico()).resolver()
    assert a.objetivo == b.objetivo == 36 and a.valores["x"] == b.valores["x"]
    assert a.valores["precios_sombra"] == b.valores["precios_sombra"]
    assert "Se omite la Fase I" in a.pasos[0].explicacion
    assert a.valores["iteraciones_fase1"] == 0
    assert all(p.estado["fase"] == 2 for p in a.pasos)


def test_lado_derecho_negativo_y_maximizacion_con_igualdad():
    # −x₁ ≤ −2 (x₁ ≥ 2), x₁ + x₂ = 5, maximizar 3x₁ + x₂ → x = (5, 0)
    p = _p(True, [3, 1], [([-1, 0], "<=", -2), ([1, 1], "=", 5)])
    sol = DosFases(p).resolver()
    assert sol.objetivo == 15 and sol.valores["x"] == (5, 0)
    assert "multiplicó por −1" in sol.pasos[0].explicacion


def test_validacion_no_rechaza_mayor_igual_ni_igualdad():
    assert DosFases(lineal_dos_fases()).validar() == []
    assert DosFases(_p(True, [], [])).validar()


def _aleatorio(rng):
    n, m = rng.randint(1, 4), rng.randint(1, 4)
    restricciones = []
    for _ in range(m):
        rel = rng.choice(["<=", "<=", ">=", "="])
        restricciones.append(([rng.randint(-3, 7) for _ in range(n)], rel, rng.randint(-4, 25)))
    return rng.random() < 0.5, [rng.randint(-4, 8) for _ in range(n)], restricciones


def _a_scipy(p):
    a_ub, b_ub, a_eq, b_eq, origen = [], [], [], [], []
    for r in p.restricciones:
        fila = [float(c) for c in r.coeficientes]
        b = float(r.lado_derecho)
        if r.relacion.value == "<=":
            a_ub.append(fila), b_ub.append(b), origen.append(("ub", len(a_ub) - 1, 1))
        elif r.relacion.value == ">=":
            (
                a_ub.append([-c for c in fila]),
                b_ub.append(-b),
                origen.append(("ub", len(a_ub) - 1, -1)),
            )
        else:
            a_eq.append(fila), b_eq.append(b), origen.append(("eq", len(a_eq) - 1, 1))
    return a_ub or None, b_ub or None, a_eq or None, b_eq or None, origen


def test_dos_fases_coincide_con_scipy_en_seiscientos_problemas():
    linprog = pytest.importorskip("scipy.optimize").linprog
    rng = random.Random(77)
    estados = {"optimo": 0, "infactible": 0, "no_acotado": 0}
    for _ in range(600):
        maximizar, c, restricciones = _aleatorio(rng)
        p = _p(maximizar, c, restricciones)
        sol = DosFases(p).resolver()
        a_ub, b_ub, a_eq, b_eq, origen = _a_scipy(p)
        c_min = [-float(x) if maximizar else float(x) for x in c]
        ref = linprog(
            c_min, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=(0, None), method="highs"
        )
        if ref.status == 2:
            assert sol.tipo == TipoSolucion.INFACTIBLE
            estados["infactible"] += 1
            continue
        if ref.status == 3:
            assert sol.tipo == TipoSolucion.NO_ACOTADA
            estados["no_acotado"] += 1
            continue
        assert ref.status == 0 and sol.tipo == TipoSolucion.OPTIMA
        estados["optimo"] += 1
        esperado = -ref.fun if maximizar else ref.fun
        assert float(sol.objetivo) == pytest.approx(esperado, abs=1e-7)
        x = sol.valores["x"]
        assert all(v >= 0 for v in x)
        for r in p.restricciones:
            lado = sum(co * v for co, v in zip(r.coeficientes, x, strict=True))
            if r.relacion.value == "<=":
                assert lado <= r.lado_derecho
            elif r.relacion.value == ">=":
                assert lado >= r.lado_derecho
            else:
                assert lado == r.lado_derecho
        assert sol.objetivo == sum(co * v for co, v in zip(p.objetivo, x, strict=True))
        # dualidad fuerte: Σ yₖ·bₖ = Z
        y = sol.valores["precios_sombra"]
        assert (
            sum(yk * r.lado_derecho for yk, r in zip(y, p.restricciones, strict=True))
            == sol.objetivo
        )
        # precios sombra contra SciPy cuando el dual es único
        if not sol.valores["degenerada"] and not sol.valores["optimos_alternativos"]:
            for yk, (tipo, idx, signo) in zip(y, origen, strict=True):
                marginal = (ref.ineqlin if tipo == "ub" else ref.eqlin).marginals[idx]
                esperado_y = (-marginal if maximizar else marginal) * signo
                assert float(yk) == pytest.approx(esperado_y, abs=1e-7)
    assert min(estados.values()) > 20, estados
