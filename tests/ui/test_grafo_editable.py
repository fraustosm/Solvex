"""Pruebas del modelo del editor de grafos y de la lectura de la matriz de adyacencia (sin Qt)."""

from fractions import Fraction

import pytest

from plataforma_io.motor.ejemplos import grafo_dijkstra
from plataforma_io.motor.grafos.modelo import MAX_NODOS
from plataforma_io.ui.entrada import leer_matriz_adyacencia
from plataforma_io.ui.grafo_editable import GrafoEditable


def test_agregar_mover_renombrar_y_eliminar_nodos():
    g = GrafoEditable()
    assert [g.agregar_nodo(10, 20), g.agregar_nodo(30, 40), g.agregar_nodo(50, 60)] == list("ABC")
    g.mover_nodo("A", 2000, -5)  # se acota a la escena
    assert g.nodos["A"] == (1000.0, 0.0)
    g.agregar_arista("A", "B", Fraction(2))
    g.agregar_arista("B", "C", Fraction(3))
    g.renombrar_nodo("B", "Centro")
    assert g.aristas == [("A", "Centro", 2), ("Centro", "C", 3)]
    g.eliminar_nodo("Centro")
    assert list(g.nodos) == ["A", "C"] and g.aristas == []
    assert g.nombre_libre() == "B"  # reutiliza el primer nombre libre


def test_validaciones_de_nombres_y_limite():
    g = GrafoEditable()
    g.agregar_nodo(0, 0)
    for malo in ("", "A", "nombre_muy_largo"):
        with pytest.raises(ValueError):
            g.agregar_nodo(1, 1, malo)
    with pytest.raises(ValueError, match="Ya existe"):
        g.agregar_nodo(0, 0, "A")
    g = GrafoEditable()
    for i in range(MAX_NODOS):
        g.agregar_nodo(i, i)
    with pytest.raises(ValueError, match="hasta 30"):
        g.agregar_nodo(0, 0)


def test_aristas_no_se_duplican_y_no_admiten_lazos():
    g = GrafoEditable()
    for i in range(2):
        g.agregar_nodo(i, i)
    assert g.agregar_arista("A", "B", Fraction(1)) is True
    assert g.agregar_arista("B", "A", Fraction(5)) is False  # no dirigido: misma arista
    assert g.aristas == [("A", "B", 5)]
    with pytest.raises(ValueError, match="sí mismo"):
        g.agregar_arista("A", "A", Fraction(1))
    with pytest.raises(ValueError, match="extremos"):
        g.agregar_arista("A", "Z", Fraction(1))
    d = GrafoEditable(dirigido=True)
    d.agregar_nodo(0, 0), d.agregar_nodo(1, 1)
    d.agregar_arista("A", "B", Fraction(1))
    assert d.agregar_arista("B", "A", Fraction(2)) is True  # dirigido: son distintas
    assert len(d.aristas) == 2
    assert d.buscar_arista("A", "B") == 0 and d.buscar_arista("B", "A") == 1


def test_pasar_de_dirigido_a_no_dirigido_une_las_opuestas_con_el_menor_peso():
    g = GrafoEditable(dirigido=True)
    g.agregar_nodo(0, 0), g.agregar_nodo(1, 1)
    g.agregar_arista("A", "B", Fraction(7))
    g.agregar_arista("B", "A", Fraction(3))
    g.establecer_dirigido(False)
    assert g.aristas == [("A", "B", 3)]
    g.establecer_dirigido(True)  # una arista no dirigida equivale a dos dirigidas opuestas
    assert g.dirigido and g.aristas == [("A", "B", 3), ("B", "A", 3)]
    g.establecer_dirigido(False)
    assert g.aristas == [("A", "B", 3)]  # y al volver se unen de nuevo


def test_a_grafo_y_desde_grafo_conservan_todo():
    original = grafo_dijkstra()
    e = GrafoEditable.desde_grafo(original)
    assert e.a_grafo("A", "E") == original
    assert e.a_grafo("A", "Z").destino is None  # un nodo inexistente se descarta
    assert e.a_grafo().posiciones == original.posiciones


def test_leer_matriz_valida_y_construye():
    g, errores = leer_matriz_adyacencia(
        [["", "4", ""], ["4", "", "1/2"], ["", "1/2", ""]], "ABC", False
    )
    assert errores == [] and g is not None
    assert {(a.origen, a.destino, a.peso) for a in g.aristas} == {
        ("A", "B", 4),
        ("B", "C", Fraction(1, 2)),
    }
    dirigido, _ = leer_matriz_adyacencia([["", "2"], ["", ""]], "XY", True)
    assert dirigido is not None and len(dirigido.aristas) == 1


def test_leer_matriz_errores():
    g, errores = leer_matriz_adyacencia([["", "x"], ["", ""]], "AB", True)
    assert g is None and (errores[0].fila, errores[0].columna) == (0, 1)
    g, errores = leer_matriz_adyacencia([["", "1"], ["2", ""]], "AB", False)
    assert g is None and "simétrica" in errores[0].mensaje
    g, errores = leer_matriz_adyacencia([["", "∞"], ["-", ""]], "AB", False)
    assert g is not None and g.aristas == ()
