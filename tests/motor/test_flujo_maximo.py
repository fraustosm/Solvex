"""Pruebas de Edmonds-Karp: referencia (CLRS), casos especiales y comparación con NetworkX."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.ejemplos import grafo_flujo
from plataforma_io.motor.grafos.flujo_maximo import FlujoMaximo
from plataforma_io.motor.grafos.modelo import Arista, Grafo, nombre_nodo
from plataforma_io.motor.modelos import TipoSolucion


def _red(nodos, aristas, s=None, t=None, dirigido=True):
    return Grafo(
        tuple(nodos),
        tuple(Arista(o, d, Fraction(c)) for o, d, c in aristas),
        dirigido,
        s,
        t,
    )


def _verificar(g, sol):
    """Capacidades, conservación del flujo y teorema flujo máximo–corte mínimo."""
    flujos = sol.valores["flujos"]
    assert all(0 <= f <= c for _, _, f, c in flujos)
    s, t = g.origen, g.destino
    for v in g.nodos:
        entra = sum((f for o, d, f, _ in flujos if d == v and o != d), Fraction(0))
        sale = sum((f for o, d, f, _ in flujos if o == v and o != d), Fraction(0))
        if v == s:
            assert sale - entra == sol.valores["valor"]
        elif v == t:
            assert entra - sale == sol.valores["valor"]
        else:
            assert entra == sale
    assert sol.valores["capacidad_corte"] == sol.valores["valor"] == sol.objetivo
    s_set, t_set = set(sol.valores["corte_s"]), set(sol.valores["corte_t"])
    assert s in s_set and t in t_set and s_set | t_set == set(g.nodos) and not s_set & t_set
    # todas las aristas del corte están saturadas y las contrarias sin flujo
    for o, d, f, c in flujos:
        if o in s_set and d in t_set:
            assert f == c
        if o in t_set and d in s_set:
            assert f == 0


def test_ejemplo_clasico_de_clrs():
    g = grafo_flujo()
    sol = FlujoMaximo(g).resolver()
    assert sol.tipo == TipoSolucion.FLUJO
    assert sol.objetivo == sol.valores["valor"] == 23
    assert set(sol.valores["corte_s"]) == {"S", "A", "B", "D"}
    assert set(sol.valores["aristas_corte"]) == {("A", "C", 12), ("D", "C", 7), ("D", "T", 4)}
    assert not sol.mensajes
    _verificar(g, sol)


def test_pasos_camino_aumentante_residual_flujo_y_corte():
    pasos = FlujoMaximo(grafo_flujo()).resolver().pasos
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))
    assert pasos[0].titulo == "Datos y flujo inicial"
    busqueda, aumento = pasos[1], pasos[2]
    assert busqueda.estado["camino"] == ("S", "A", "C", "T") and busqueda.estado["delta"] == 12
    assert busqueda.resaltados == ("S", "A", "C", "T")
    assert (
        "Nivel 3: T" in busqueda.explicacion and "δ = mín{16, 12, 20} = 12" in busqueda.explicacion
    )
    assert busqueda.estado["flujos"] == (0,) * 9 and aumento.estado["valor_flujo"] == 12
    assert aumento.estado["flujos"][:3] == (12, 0, 12)
    assert "A→C: f = 0 → 12 de 12" in aumento.explicacion and "saturada" in aumento.explicacion
    # la red residual refleja la capacidad remanente y los arcos de cancelación
    arcos = {(u, v): (c, adelante) for u, v, c, adelante in aumento.estado["residual"]}
    assert arcos[("S", "A")] == (4, True) and arcos[("A", "S")] == (12, False)
    assert ("A", "C") not in arcos and arcos[("C", "A")] == (12, False)
    ultimo = pasos[-1]
    assert ultimo.titulo == "Flujo máximo y corte mínimo" and ultimo.estado["final"] is True
    assert ultimo.estado["corte_s"] == frozenset("SABD") and ultimo.estado["capacidad_corte"] == 23
    assert "12 + 7 + 4 = 23" in ultimo.explicacion
    assert len(pasos) == 1 + 2 * 3 + 1  # datos + 3 iteraciones de 2 pasos + resultado


def test_camino_con_arco_hacia_atras_cancela_flujo_previo():
    # Red donde un camino aumentante usa un arco de cancelación (flujo previo que se retira).
    g = _red(
        ["S", "A", "B", "C", "D", "T"],
        [
            ("S", "A", 2), ("S", "D", 2), ("S", "T", 2), ("A", "B", 2), ("A", "C", 2),
            ("A", "D", 1), ("B", "T", 2), ("C", "B", 2), ("C", "T", 2), ("D", "B", 2),
            ("D", "C", 1),
        ],
        "S",
        "T",
    )  # fmt: skip
    sol = FlujoMaximo(g).resolver()
    assert sol.objetivo == 6
    _verificar(g, sol)
    con_atras = [p for p in sol.pasos if p.estado.get("indices_atras")]
    assert con_atras, "debía haber un camino con arco hacia atrás"
    busqueda = next(
        p for p in con_atras if p.titulo.startswith("Iteración") and "camino" in p.titulo
    )
    assert "arco hacia atrás" in busqueda.explicacion
    aumento = con_atras[1]
    assert "cancelan" in aumento.explicacion


def test_sin_camino_flujo_cero():
    g = _red("STX", [("S", "X", 5)], "S", "T")
    sol = FlujoMaximo(g).resolver()
    assert sol.objetivo == 0 and sol.valores["iteraciones"] == 0 and len(sol.pasos) == 2
    assert any("no es alcanzable" in m for m in sol.mensajes)
    _verificar(g, sol)


def test_aristas_paralelas_antiparalelas_y_lazos():
    g = _red(
        "STA",
        [("S", "T", 2), ("S", "T", 3), ("S", "A", 4), ("A", "S", 1), ("A", "T", 4), ("A", "A", 9)],
        "S",
        "T",
    )
    sol = FlujoMaximo(g).resolver()
    assert sol.objetivo == 9  # 2 + 3 directos y 4 por A
    _verificar(g, sol)


def test_capacidades_fraccionarias_y_cero():
    g = Grafo(
        ("S", "A", "T"),
        (
            Arista("S", "A", Fraction(5, 2)),
            Arista("A", "T", Fraction(3, 2)),
            Arista("S", "T", Fraction(0)),
        ),
        True,
        "S",
        "T",
    )
    sol = FlujoMaximo(g).resolver()
    assert sol.objetivo == Fraction(3, 2)
    _verificar(g, sol)


def test_validacion():
    no_dirigido = _red("ST", [("S", "T", 1)], "S", "T", dirigido=False)
    assert any("dirigidas" in e.mensaje for e in FlujoMaximo(no_dirigido).validar())
    with pytest.raises(ProblemaInvalido):
        FlujoMaximo(no_dirigido).resolver()
    assert {e.campo for e in FlujoMaximo(_red("ST", [("S", "T", 1)])).validar()} == {
        "origen",
        "destino",
    }
    assert any("distintos" in e.mensaje for e in FlujoMaximo(_red("ST", [], "S", "S")).validar())
    assert any(
        "negativa" in e.mensaje
        for e in FlujoMaximo(_red("ST", [("S", "T", -1)], "S", "T")).validar()
    )


def _aleatoria(rng):
    n = rng.randint(2, 8)
    nodos = [nombre_nodo(i) for i in range(n)]
    aristas = []
    for _ in range(rng.randint(0, 3 * n)):
        a, b = rng.choice(nodos), rng.choice(nodos)
        aristas.append((a, b, rng.randint(0, 15)))
    return _red(nodos, aristas, nodos[0], nodos[-1])


def test_coincide_con_networkx_y_cumple_las_propiedades_en_mil_redes():
    nx = pytest.importorskip("networkx")
    rng = random.Random(14)
    positivos = 0
    for _ in range(1000):
        g = _aleatoria(rng)
        sol = FlujoMaximo(g).resolver()
        red = nx.DiGraph()
        red.add_nodes_from(g.nodos)
        for a in g.aristas:
            if a.origen == a.destino:
                continue
            if red.has_edge(a.origen, a.destino):
                red[a.origen][a.destino]["capacity"] += a.peso
            else:
                red.add_edge(a.origen, a.destino, capacity=a.peso)
        esperado, _ = nx.maximum_flow(red, g.origen, g.destino)
        assert sol.objetivo == esperado
        _verificar(g, sol)
        positivos += esperado > 0
    assert positivos > 300
