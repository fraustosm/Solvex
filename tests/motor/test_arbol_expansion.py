"""Pruebas de Kruskal y Prim: referencias, casos especiales y comparación con NetworkX."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.ejemplos import grafo_arbol
from plataforma_io.motor.grafos.kruskal import Kruskal
from plataforma_io.motor.grafos.modelo import Arista, Grafo, nombre_nodo
from plataforma_io.motor.grafos.prim import Prim
from plataforma_io.motor.modelos import TipoSolucion

METODOS = [Kruskal, Prim]


def _g(nodos, aristas, dirigido=False, origen=None):
    return Grafo(
        tuple(nodos),
        tuple(Arista(o, d, Fraction(w)) for o, d, w in aristas),
        dirigido,
        origen,
    )


def _es_arbol(nodos, aristas):
    """Conexo, sin ciclos y con n − 1 aristas (verificado con unión-búsqueda)."""
    padre = {v: v for v in nodos}

    def raiz(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    for u, v, _ in aristas:
        a, b = raiz(u), raiz(v)
        if a == b:
            return False
        padre[a] = b
    return len(aristas) == len(nodos) - 1 and len({raiz(v) for v in nodos}) == 1


@pytest.mark.parametrize("metodo", METODOS)
def test_ejemplo_clasico_pesa_39(metodo):
    sol = metodo(grafo_arbol()).resolver()
    assert sol.tipo == TipoSolucion.ARBOL
    assert sol.objetivo == sol.valores["peso_total"] == 39
    assert sol.valores["conexo"] is True and not sol.mensajes
    assert _es_arbol(grafo_arbol().nodos, sol.valores["aristas"])
    assert {frozenset((u, v)) for u, v, _ in sol.valores["aristas"]} == {
        frozenset(par) for par in ("AD", "CE", "DF", "AB", "BE", "EG")
    }


def test_kruskal_distingue_evaluadas_aceptadas_y_descartadas():
    sol = Kruskal(grafo_arbol()).resolver()
    pasos = sol.pasos
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))
    assert pasos[0].titulo == "Datos y aristas ordenadas"
    assert pasos[1].titulo == "Arista A-D: aceptada" and pasos[1].resaltados == (("A", "D"),)
    assert pasos[1].estado["aristas_evaluadas"] == (("A", "D"),)
    # B-D se evalúa después de aceptar A-B y B-E: A, B, D ya están conectados → descartada
    descartadas = [p for p in pasos if "descartada" in p.titulo]
    assert any(p.titulo.startswith("Arista B-D") for p in descartadas)
    assert "mismo componente" in descartadas[0].explicacion
    # el peso acumulado crece solo con las aceptadas
    assert pasos[1].estado["peso_acumulado"] == 5 and pasos[2].estado["peso_acumulado"] == 10
    assert pasos[-1].estado["peso_acumulado"] == 39
    # lista ordenada con el estado de cada arista (RF-25)
    lista = pasos[-1].estado["lista_aristas"]
    assert [e for *_, e in lista].count("aceptada") == 6
    assert [e for *_, e in lista].count("pendiente") >= 1  # se detiene al completar n − 1
    assert lista[0] == ("A", "D", 5, "aceptada")
    assert pasos[-1].titulo == "Árbol de expansión mínima"


def test_kruskal_orden_estable_en_los_empates():
    g = _g("ABC", [("B", "C", 1), ("A", "B", 1), ("A", "C", 1)])
    sol = Kruskal(g).resolver()
    assert [(u, v) for u, v, _ in sol.valores["aristas"]] == [("B", "C"), ("A", "B")]
    assert "A-C" in sol.pasos[0].explicacion


def test_kruskal_lazos_y_aristas_paralelas():
    g = _g("AB", [("A", "A", 0), ("A", "B", 5), ("A", "B", 2)])
    sol = Kruskal(g).resolver()
    assert sol.objetivo == 2 and sol.valores["aristas"] == (("A", "B", 2),)
    g2 = _g("ABC", [("A", "A", 1), ("A", "B", 2), ("B", "C", 3)])
    textos = "\n".join(p.explicacion for p in Kruskal(g2).resolver().pasos)
    assert "lazo" in textos


@pytest.mark.parametrize("metodo", METODOS)
def test_grafo_no_conexo_da_un_bosque_con_aviso(metodo):
    g = _g("ABCD", [("A", "B", 1), ("C", "D", 2)])
    sol = metodo(g).resolver()
    assert sol.valores["conexo"] is False and len(sol.valores["componentes"]) == 2
    assert any("no es conexo" in m for m in sol.mensajes)
    assert sol.pasos[-1].titulo == "Bosque de expansión mínima"
    if metodo is Kruskal:
        assert sol.objetivo == 3
    else:
        assert sol.objetivo == 1  # Prim solo cubre la componente del nodo inicial


@pytest.mark.parametrize("metodo", METODOS)
def test_un_solo_nodo_y_pesos_negativos(metodo):
    sol = metodo(_g("A", [])).resolver()
    assert sol.objetivo == 0 and sol.valores["conexo"] is True and sol.valores["aristas"] == ()
    g = _g("ABC", [("A", "B", -2), ("B", "C", 3), ("A", "C", -1)])
    assert metodo(g).resolver().objetivo == -3


@pytest.mark.parametrize("metodo", METODOS)
def test_fracciones(metodo):
    g = Grafo(
        ("A", "B", "C"),
        (
            Arista("A", "B", Fraction(1, 3)),
            Arista("B", "C", Fraction(1, 2)),
            Arista("A", "C", Fraction(1, 4)),
        ),
    )
    assert metodo(g).resolver().objetivo == Fraction(7, 12)


@pytest.mark.parametrize("metodo", METODOS)
def test_validacion(metodo):
    dirigido = _g("AB", [("A", "B", 1)], dirigido=True)
    assert any("no dirigidos" in e.mensaje for e in metodo(dirigido).validar())
    with pytest.raises(ProblemaInvalido):
        metodo(dirigido).resolver()
    assert metodo(_g((), [])).validar()


def test_prim_nodo_inicial_y_validacion_del_origen():
    g = _g("ABC", [("A", "B", 1), ("B", "C", 2)], origen="C")
    sol = Prim(g).resolver()
    assert sol.pasos[0].titulo == "Datos y nodo inicial C"
    assert sol.pasos[1].titulo == "Agregar B con la arista B-C"
    assert Prim(_g("AB", [("A", "B", 1)], origen="Z")).validar()
    assert "el primero" in Prim(_g("AB", [("A", "B", 1)])).resolver().pasos[0].explicacion


def test_prim_muestra_candidatas_y_arista_elegida():
    pasos = Prim(grafo_arbol()).resolver().pasos
    p = pasos[1]
    assert p.estado["elegida"] == ("A", "D")
    assert p.estado["candidatas"] == (("A", "B", 7), ("A", "D", 5))
    assert p.estado["nodos_arbol"] == frozenset("AD")  # el paso muestra el árbol ya con D
    assert pasos[-3].estado["nodos_arbol"] == frozenset("ABCDEF")
    assert pasos[-2].estado["nodos_arbol"] == frozenset("ABCDEFG")
    assert "← menor" in p.explicacion


def test_prim_empates_se_explican():
    g = _g("ABC", [("A", "B", 1), ("A", "C", 1), ("B", "C", 1)])
    sol = Prim(g).resolver()
    assert "Empate entre A-B, A-C" in sol.pasos[1].explicacion
    assert sol.valores["aristas"][0][:2] == ("A", "B")


def _aleatorio(rng, conexo=True):
    n = rng.randint(1, 9)
    nodos = [nombre_nodo(i) for i in range(n)]
    aristas = []
    if conexo:
        for i in range(1, n):
            aristas.append((nodos[rng.randrange(i)], nodos[i], rng.randint(-3, 12)))
    for _ in range(rng.randint(0, 2 * n)):
        if n > 1:
            a, b = rng.sample(nodos, 2)
            aristas.append((a, b, rng.randint(-3, 12)))
    rng.shuffle(aristas)
    return _g(nodos, aristas, origen=rng.choice(nodos) if rng.random() < 0.5 else None)


def test_kruskal_y_prim_coinciden_con_networkx_en_mil_grafos():
    nx = pytest.importorskip("networkx")
    rng = random.Random(8)
    for i in range(1000):
        g = _aleatorio(rng, conexo=i % 4 != 0)
        red = nx.Graph()
        red.add_nodes_from(g.nodos)
        for a in g.aristas:
            if red.has_edge(a.origen, a.destino):
                red[a.origen][a.destino]["weight"] = min(red[a.origen][a.destino]["weight"], a.peso)
            else:
                red.add_edge(a.origen, a.destino, weight=a.peso)
        bosque = nx.minimum_spanning_tree(red)
        esperado = sum(d["weight"] for *_, d in bosque.edges(data=True))
        k = Kruskal(g).resolver()
        assert k.objetivo == esperado
        assert k.valores["conexo"] == nx.is_connected(red)
        if k.valores["conexo"]:
            assert _es_arbol(g.nodos, k.valores["aristas"])
            p = Prim(g).resolver()
            assert p.objetivo == esperado and _es_arbol(g.nodos, p.valores["aristas"])
        else:
            assert len(k.valores["componentes"]) == nx.number_connected_components(red)
            p = Prim(g).resolver()
            componente = nx.node_connected_component(red, g.origen or g.nodos[0])
            sub = nx.minimum_spanning_tree(red.subgraph(componente))
            assert p.objetivo == sum(d["weight"] for *_, d in sub.edges(data=True))
