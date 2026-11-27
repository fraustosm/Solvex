"""Pruebas de Dijkstra y Floyd-Warshall: referencias, especiales y comparación con NetworkX."""

import random
from fractions import Fraction

import pytest

from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.ejemplos import grafo_dijkstra, grafo_floyd
from plataforma_io.motor.grafos.dijkstra import CaminoMasCorto
from plataforma_io.motor.grafos.floyd_warshall import FloydWarshall
from plataforma_io.motor.grafos.modelo import Arista, Grafo, disposicion_circular, nombre_nodo
from plataforma_io.motor.modelos import TipoSolucion


def _g(nodos, aristas, dirigido=False, origen=None, destino=None):
    return Grafo(
        tuple(nodos),
        tuple(Arista(o, d, Fraction(w)) for o, d, w in aristas),
        dirigido,
        origen,
        destino,
    )


# ---------------------------------------------------------------------------- modelo
def test_nombres_automaticos_de_nodos():
    assert [nombre_nodo(i) for i in (0, 1, 25, 26, 27, 51, 52)] == [
        "A", "B", "Z", "AA", "AB", "AZ", "BA",
    ]  # fmt: skip


def test_desde_matriz_no_dirigida_y_dirigida():
    g = Grafo.desde_matriz([[0, 3, None], [3, 0, "5/2"], ["", "5/2", 0]])
    assert g.nodos == ("A", "B", "C") and not g.dirigido
    assert g.aristas == (Arista("A", "B", 3), Arista("B", "C", Fraction(5, 2)))
    d = Grafo.desde_matriz([[0, 1], [None, 0]], nombres=["X", "Y"], dirigido=True)
    assert d.aristas == (Arista("X", "Y", 1),) and d.dirigido
    assert len(d.posiciones) == 2


def test_desde_matriz_rechaza_matrices_invalidas():
    with pytest.raises(ValueError, match="cuadrada"):
        Grafo.desde_matriz([[0, 1]])
    with pytest.raises(ValueError, match="simétrica"):
        Grafo.desde_matriz([[0, 1], [2, 0]])
    with pytest.raises(ValueError, match="únicos"):
        Grafo.desde_matriz([[0, 1], [1, 0]], nombres=["A", "A"])


def test_a_matriz_y_ida_y_vuelta():
    g = grafo_dijkstra()
    assert Grafo.desde_matriz(g.a_matriz(), g.nodos).aristas != ()
    reconstruido = Grafo.desde_matriz(g.a_matriz(), g.nodos)
    assert {frozenset((a.origen, a.destino)): a.peso for a in reconstruido.aristas} == {
        frozenset((a.origen, a.destino)): a.peso for a in g.aristas
    }


def test_persistencia_del_grafo():
    g = grafo_floyd()
    assert Grafo.desde_dict(g.a_dict()) == g
    assert Grafo.desde_dict(g.a_dict()).posiciones == g.posiciones


def test_disposicion_circular():
    assert len(disposicion_circular(5)) == 5 and len(disposicion_circular(1)) == 1


# ---------------------------------------------------------------------------- Dijkstra
def test_dijkstra_ejemplo_clasico():
    sol = CaminoMasCorto(grafo_dijkstra()).resolver()
    assert sol.tipo == TipoSolucion.CAMINO
    assert sol.valores["camino"] == ("A", "C", "F", "E")
    assert sol.objetivo == 20 and sol.valores["distancia"] == 20
    assert sol.valores["permanentes"][0] == "A" and sol.valores["permanentes"][-1] == "E"
    assert not sol.mensajes


def test_dijkstra_pasos_etiquetas_permanentes_y_ruta_final():
    pasos = CaminoMasCorto(grafo_dijkstra()).resolver().pasos
    assert [p.indice for p in pasos] == list(range(1, len(pasos) + 1))
    assert pasos[0].titulo == "Datos y etiquetas iniciales"
    assert pasos[0].estado["etiquetas"]["A"] == 0 and pasos[0].estado["etiquetas"]["B"] is None
    p1 = pasos[1]
    assert p1.estado["permanentes"] == frozenset({"A"})
    assert p1.estado["etiquetas"] == {"A": 0, "B": 7, "C": 9, "D": None, "E": None, "F": 14}
    assert p1.estado["previos"]["B"] == "A"
    assert p1.estado["aristas_evaluadas"] == (("A", "B"), ("A", "C"), ("A", "F"))
    assert "d(B) = mín(∞, d(A) + w(A,B))" in p1.explicacion
    assert pasos[-1].titulo == "Ruta más corta"
    assert pasos[-1].estado["aristas_camino"] == (("A", "C"), ("C", "F"), ("F", "E"))
    assert "9 + 2 + 9 = 20" in pasos[-1].explicacion
    assert len(pasos[-2].estado["permanentes"]) == len(pasos) - 2


def test_dijkstra_se_detiene_al_hacer_permanente_el_destino():
    g = _g("ABC", [("A", "B", 1), ("B", "C", 1), ("A", "C", 5)], origen="A", destino="B")
    sol = CaminoMasCorto(g).resolver()
    assert sol.valores["permanentes"] == ("A", "B")  # C nunca se hace permanente
    assert "destino" in sol.pasos[-2].titulo


def test_dijkstra_origen_igual_destino():
    sol = CaminoMasCorto(_g("AB", [("A", "B", 3)], origen="A", destino="A")).resolver()
    assert sol.valores["camino"] == ("A",) and sol.objetivo == 0


def test_dijkstra_sin_camino():
    g = _g("ABC", [("A", "B", 1)], dirigido=True, origen="A", destino="C")
    sol = CaminoMasCorto(g).resolver()
    assert sol.objetivo is None and sol.valores["camino"] == ()
    assert sol.pasos[-1].titulo == "Sin camino"
    assert any("No existe camino" in m for m in sol.mensajes)
    # dirigido: no se puede recorrer al revés
    inverso = _g("AB", [("A", "B", 1)], dirigido=True, origen="B", destino="A")
    assert CaminoMasCorto(inverso).resolver().objetivo is None


def test_dijkstra_empates_se_explican():
    g = _g(
        "ABCD",
        [("A", "B", 1), ("A", "C", 1), ("B", "D", 1), ("C", "D", 1)],
        origen="A",
        destino="D",
    )
    sol = CaminoMasCorto(g).resolver()
    assert sol.objetivo == 2 and sol.valores["camino"] == ("A", "B", "D")
    textos = "\n".join(p.explicacion for p in sol.pasos)
    assert "Empate de etiqueta 1 entre B, C" in textos
    assert "se conserva p(D) = B" in textos  # otra ruta de igual longitud por C


def test_dijkstra_arista_paralela_usa_el_menor_peso():
    g = _g("AB", [("A", "B", 5), ("A", "B", 2)], origen="A", destino="B")
    assert CaminoMasCorto(g).resolver().objetivo == 2


def test_dijkstra_con_fracciones_y_pesos_cero():
    g = Grafo(
        ("A", "B", "C"),
        (
            Arista("A", "B", Fraction(1, 3)),
            Arista("B", "C", Fraction(0)),
            Arista("A", "C", Fraction(1, 2)),
        ),
        origen="A",
        destino="C",
    )
    sol = CaminoMasCorto(g).resolver()
    assert sol.objetivo == Fraction(1, 3) and sol.valores["camino"] == ("A", "B", "C")


def test_dijkstra_validacion():
    negativo = _g("AB", [("A", "B", -1)], origen="A", destino="B")
    errores = CaminoMasCorto(negativo).validar()
    assert any("Floyd-Warshall" in e.mensaje for e in errores)
    assert {e.campo for e in CaminoMasCorto(_g("AB", [("A", "B", 1)])).validar()} == {
        "origen",
        "destino",
    }
    assert CaminoMasCorto(_g("AB", [], origen="A", destino="Z")).validar()
    with pytest.raises(ProblemaInvalido):
        CaminoMasCorto(negativo).resolver()


# ---------------------------------------------------------------------------- Floyd-Warshall
def test_floyd_ejemplo_dirigido_con_peso_negativo():
    sol = FloydWarshall(grafo_floyd()).resolver()
    d = sol.valores["distancias"]
    assert d[1][3] == 4  # B → D = B→A→C→D = 4 + (−2) + 2
    assert sol.valores["camino"] == ("B", "A", "C", "D") and sol.objetivo == 4
    assert d[3][2] == 1 and d[0][0] == 0
    assert sol.valores["ciclo_negativo"] is False


def test_floyd_un_paso_por_nodo_intermedio_con_cambios_resaltados():
    pasos = FloydWarshall(grafo_floyd()).resolver().pasos
    assert len(pasos) == 1 + 4 + 1
    assert pasos[0].titulo == "Matriz inicial D⁰"
    assert pasos[1].estado["k"] == 0 and pasos[1].estado["cambios"] == ((1, 2),)
    assert "d(B,C) = mín(3, d(B,A) + d(A,C)) = mín(3, 4 + (−2)" in pasos[1].explicacion.replace(
        "-", "−"
    )
    assert pasos[-1].titulo.startswith("Resultado")
    assert pasos[-1].estado["aristas_camino"] == (("B", "A"), ("A", "C"), ("C", "D"))
    assert pasos[-1].estado["matriz"] == pasos[-2].estado["matriz"]


def test_floyd_detecta_ciclo_negativo():
    g = _g("ABC", [("A", "B", 1), ("B", "C", -3), ("C", "A", 1)], dirigido=True)
    sol = FloydWarshall(g).resolver()
    assert sol.tipo == TipoSolucion.NO_ACOTADA and sol.valores["ciclo_negativo"] is True
    assert sol.pasos[-1].titulo == "Ciclo de peso negativo"
    assert any("negativo" in m for m in sol.mensajes)


def test_floyd_arista_negativa_no_dirigida_es_ciclo_negativo():
    sol = FloydWarshall(_g("AB", [("A", "B", -1)])).resolver()
    assert sol.valores["ciclo_negativo"] is True


def test_floyd_pares_sin_camino_y_consulta_opcional():
    g = _g("ABC", [("A", "B", 2)], dirigido=True, origen="B", destino="A")
    sol = FloydWarshall(g).resolver()
    assert sol.objetivo is None and ("B", "A") in sol.valores["sin_camino"]
    sin_consulta = FloydWarshall(_g("ABC", [("A", "B", 2)], dirigido=True)).resolver()
    assert sin_consulta.valores["camino"] == () and sin_consulta.pasos[-1].titulo.startswith(
        "Resultado"
    )


def test_floyd_validacion():
    assert FloydWarshall(_g("AB", [("A", "B", 1)], origen="A", destino="Z")).validar()
    assert FloydWarshall(_g("AB", [("A", "B", 1)])).validar() == []
    grande = _g([nombre_nodo(i) for i in range(31)], [])
    assert any("30" in e.mensaje for e in FloydWarshall(grande).validar())


# ---------------------------------------------------------------------------- NetworkX
def _aleatorio(rng, dirigido, negativos=False):
    n = rng.randint(2, 9)
    nodos = [nombre_nodo(i) for i in range(n)]
    aristas = []
    for _ in range(rng.randint(0, n * 3)):
        a, b = rng.sample(nodos, 2)
        peso = rng.randint(-3 if negativos else 0, 12)
        aristas.append((a, b, peso))
    return _g(nodos, aristas, dirigido, nodos[0], nodos[-1])


def _a_networkx(g):
    nx = pytest.importorskip("networkx")
    red = nx.DiGraph() if g.dirigido else nx.Graph()
    red.add_nodes_from(g.nodos)
    for a in g.aristas:
        if red.has_edge(a.origen, a.destino):
            peso = min(red[a.origen][a.destino]["weight"], a.peso)
        else:
            peso = a.peso
        red.add_edge(a.origen, a.destino, weight=peso)
    return red


def test_dijkstra_coincide_con_networkx_en_mil_grafos():
    nx = pytest.importorskip("networkx")
    rng = random.Random(21)
    for i in range(1000):
        g = _aleatorio(rng, dirigido=i % 2 == 0)
        sol = CaminoMasCorto(g).resolver()
        red = _a_networkx(g)
        try:
            esperado = nx.dijkstra_path_length(red, g.origen, g.destino)
        except nx.NetworkXNoPath:
            assert sol.objetivo is None and sol.valores["camino"] == ()
            continue
        assert sol.objetivo == esperado
        # la ruta es válida y su longitud suma la distancia
        ruta = sol.valores["camino"]
        assert ruta[0] == g.origen and ruta[-1] == g.destino
        assert sum(red[a][b]["weight"] for a, b in zip(ruta, ruta[1:], strict=False)) == esperado


def test_floyd_coincide_con_networkx_con_pesos_negativos():
    nx = pytest.importorskip("networkx")
    rng = random.Random(33)
    sin_ciclo = con_ciclo = 0
    for _ in range(600):
        g = _aleatorio(rng, dirigido=True, negativos=True)
        red = _a_networkx(g)
        sol = FloydWarshall(g).resolver()
        if nx.negative_edge_cycle(red):
            assert sol.valores["ciclo_negativo"] is True
            con_ciclo += 1
            continue
        sin_ciclo += 1
        esperado = dict(nx.floyd_warshall(red))
        d = sol.valores["distancias"]
        for i, u in enumerate(g.nodos):
            for j, v in enumerate(g.nodos):
                ref = esperado[u][v]
                assert d[i][j] == (None if ref == float("inf") else ref)
        if sol.objetivo is not None:  # la ruta reconstruida suma la distancia
            ruta = sol.valores["camino"]
            assert (
                sum(red[a][b]["weight"] for a, b in zip(ruta, ruta[1:], strict=False))
                == sol.objetivo
            )
    assert sin_ciclo > 100 and con_ciclo > 50


def test_floyd_y_dijkstra_coinciden_en_grafos_no_negativos():
    rng = random.Random(5)
    for i in range(300):
        g = _aleatorio(rng, dirigido=i % 2 == 0)
        f = FloydWarshall(g).resolver()
        d = CaminoMasCorto(g).resolver()
        assert f.objetivo == d.objetivo
