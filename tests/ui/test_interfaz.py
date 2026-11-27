"""Pruebas de humo de la interfaz (requieren PySide6; se ejecutan sin pantalla)."""

import os
from fractions import Fraction

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QPushButton  # noqa: E402

from plataforma_io.motor.ejemplos import transporte_clasico  # noqa: E402
from plataforma_io.ui.estilos import hoja_estilos  # noqa: E402
from plataforma_io.ui.ventana_principal import VentanaPrincipal  # noqa: E402

pytestmark = pytest.mark.gui


@pytest.fixture(scope="module")
def app():
    instancia = QApplication.instance() or QApplication([])
    instancia.setStyleSheet(hoja_estilos())
    return instancia


@pytest.fixture
def ventana(app):
    v = VentanaPrincipal()
    yield v
    v.close()


def test_el_inicio_muestra_todos_los_metodos(ventana):
    botones = ventana.inicio.findChildren(QPushButton)
    assert len(botones) == 9


def test_abrir_noroeste_muestra_la_captura(ventana):
    ventana.abrir_metodo("noroeste")
    assert ventana._pila.currentWidget() is ventana.captura
    assert "Esquina Noroeste" in ventana.captura._titulo.text()


def test_resolver_el_ejemplo_y_recorrer_los_pasos(ventana):
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    assert ventana.captura.dimensiones == (3, 4)
    ventana.captura.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    repro = ventana.resolucion.reproductor
    assert repro.indice == 0
    repro.siguiente()
    assert repro.indice == 1
    repro.ir_al_final()
    assert "Resumen" in ventana.resolucion._titulo_paso.text()
    assert "500" in ventana.resolucion.texto_explicacion()
    ventana.mostrar_inicio()
    assert ventana._pila.currentWidget() is ventana.inicio


def test_resolver_con_datos_escritos_por_el_usuario(ventana):
    ventana.abrir_metodo("noroeste")
    ventana.captura.limpiar()
    ventana.captura._origenes.setValue(2)
    ventana.captura._destinos.setValue(3)
    tabla = ventana.captura._tabla
    datos = {
        (0, 0): "1",
        (0, 1): "2",
        (0, 2): "3",
        (0, 3): "20",
        (1, 0): "4",
        (1, 1): "5",
        (1, 2): "6",
        (1, 3): "30",
        (2, 0): "10",
        (2, 1): "10",
        (2, 2): "10",
    }
    for (i, j), texto in datos.items():
        tabla.item(i, j).setText(texto)
    assert "destino ficticio" in ventana.captura._balance.text()
    ventana.captura.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    ventana.resolucion.reproductor.ir_al_final()
    assert "90" in ventana.resolucion.texto_explicacion()
    # el problema es degenerado: se muestra el aviso
    assert not ventana.resolucion._aviso.isHidden()
    assert "degenerada" in ventana.resolucion._aviso.text()
    # editar datos regresa a la captura sin perder lo escrito
    ventana.resolucion.editar_datos.emit()
    assert ventana._pila.currentWidget() is ventana.captura
    assert tabla.item(0, 0).text() == "1"


def test_datos_incompletos_no_navegan_y_marcan_los_errores(ventana):
    ventana.abrir_metodo("noroeste")
    ventana.captura.limpiar()
    ventana.captura.resolver()
    assert ventana._pila.currentWidget() is ventana.captura
    assert not ventana.captura._errores.isHidden()
    assert "escriba un número" in ventana.captura._errores.text()
    # corregir una celda quita su marca de error
    item = ventana.captura._tabla.item(0, 0)
    item.setText("7")
    assert item.background().color().name().lower() == "#ffffff"


def test_cambiar_dimensiones_conserva_lo_escrito(ventana):
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura._destinos.setValue(5)
    tabla = ventana.captura._tabla
    assert tabla.columnCount() == 6
    assert tabla.item(0, 0).text() == "10"  # costo conservado
    assert tabla.item(0, 5).text() == "15"  # la oferta se movió a la nueva última columna
    assert tabla.item(0, 4).text() == ""  # destino nuevo, vacío


def test_guardar_y_abrir_un_problema(ventana, monkeypatch, tmp_path):
    ruta = tmp_path / "mi_problema.ioproblema"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(ruta), ""))
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.guardar()
    assert ruta.exists()
    ventana.captura.limpiar()
    ventana.captura.abrir()
    problema, errores = ventana.captura.leer()
    assert errores == [] and problema == transporte_clasico()


def test_metodo_no_implementado_avisa_y_no_navega(ventana, monkeypatch):
    from dataclasses import replace

    from plataforma_io.motor import registro

    # todos los métodos están implementados: se simula uno pendiente para probar la protección
    pendientes = dict(registro.METODOS)
    pendientes["prim"] = replace(pendientes["prim"], implementado=False)
    monkeypatch.setattr("plataforma_io.ui.ventana_principal.METODOS", pendientes)
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a))
    ventana.abrir_metodo("prim")
    assert avisos and ventana._pila.currentWidget() is ventana.inicio


def test_vogel_resolver_ejemplo_y_ver_penalizaciones(ventana):
    ventana.abrir_metodo("vogel")
    assert "Vogel" in ventana.captura._titulo.text()
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    repro = ventana.resolucion.reproductor
    repro.siguiente()  # iteración 1
    assert "Iteración 1" in ventana.resolucion._titulo_paso.text()
    assert "p(O3) = 14 − 0 = 14" in ventana.resolucion.texto_explicacion()
    tabla = ventana.resolucion._pila.currentWidget()._tabla
    assert tabla.columnCount() == 4 + 2 and tabla.rowCount() == 3 + 2
    assert tabla.horizontalHeaderItem(5).text() == "Penalización"
    assert tabla.item(2, 5).text() == "14"  # penalización de O3
    assert tabla.item(4, 0).text() == "10"  # penalización de D1
    repro.ir_al_final()
    assert "Resumen" in ventana.resolucion._titulo_paso.text()
    assert "425" in ventana.resolucion.texto_explicacion()


def test_noroeste_sigue_sin_columna_de_penalizacion(ventana):
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    tabla = ventana.resolucion._pila.currentWidget()._tabla
    assert tabla.columnCount() == 4 + 1 and tabla.rowCount() == 3 + 1


def test_abrir_un_problema_mas_grande_que_el_maximo_no_rompe_la_tabla(ventana):
    from plataforma_io.motor.transporte.problema import ProblemaTransporte

    ventana.abrir_metodo("noroeste")
    grande = ProblemaTransporte.desde_numeros([1] * 11, [11], [[1]] * 11)
    with pytest.raises(ValueError, match="hasta 10"):
        ventana.captura.establecer_datos(grande)
    assert ventana.captura.dimensiones == (
        ventana.captura._tabla.rowCount() - 1,
        ventana.captura._tabla.columnCount() - 1,
    )


def test_atajos_de_teclado_recorren_los_pasos(ventana):
    from PySide6.QtGui import QShortcut

    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    atajos = {a.key().toString() for a in ventana.resolucion.findChildren(QShortcut)}
    assert {"Right", "Left", "Home", "End"} <= atajos


def _escribir_lineal(ventana, objetivo, restricciones, maximizar=True):
    """Llena la captura lineal como lo haría el usuario: objetivo y (coeficientes, rel, b)."""
    from PySide6.QtWidgets import QComboBox

    cap = ventana.captura_lineal
    cap._sentido.setCurrentIndex(0 if maximizar else 1)
    cap._variables.setValue(len(objetivo))
    cap._restricciones.setValue(len(restricciones))
    t = cap._tabla
    n = len(objetivo)
    for j, c in enumerate(objetivo):
        t.item(0, j).setText(str(c))
    for i, (coef, rel, b) in enumerate(restricciones, start=1):
        for j, c in enumerate(coef):
            t.item(i, j).setText(str(c))
        t.item(i, n + 1).setText(str(b))
        combo = t.cellWidget(i, n)
        assert isinstance(combo, QComboBox)
        combo.setCurrentIndex([d for _, d in [("≤", "<="), ("≥", ">="), ("=", "=")]].index(rel))


def test_simplex_ejemplo_tabla_pivote_y_region(ventana):
    ventana.abrir_metodo("simplex")
    assert ventana._pila.currentWidget() is ventana.captura_lineal
    assert "Método Simplex" in ventana.captura_lineal._titulo.text()
    ventana.captura_lineal.cargar_ejemplo()
    assert ventana.captura_lineal.dimensiones == (2, 3)
    assert "Maximizar Z = 3x₁ + 5x₂" in ventana.captura_lineal.texto_modelo()
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    repro = ventana.resolucion.reproductor
    repro.siguiente()  # elegir pivote
    visor = ventana.resolucion._pila.currentWidget()
    tabla = visor._tabla
    assert tabla.horizontalHeaderItem(tabla.columnCount() - 1).text() == "θ"
    assert tabla.item(2, 0).text() == "s₂"
    assert tabla.item(2, tabla.columnCount() - 1).text() == "6"
    assert tabla.item(2, 2).background().color().name().lower() == "#f5b041"  # pivote 2
    assert not visor._region.isHidden()
    repro.ir_al_final()
    assert "Z = 36" in visor.texto_resumen()
    assert "x₁ = 2, x₂ = 6" in ventana.resolucion.texto_explicacion()
    visor._region.grab()  # el dibujo no debe fallar


def test_simplex_con_datos_del_usuario_minimizacion_y_tres_variables(ventana):
    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.limpiar()
    _escribir_lineal(
        ventana,
        [-1, -1, "-1/2"],
        [([1, 2, 1], "<=", 4), ([3, 1, 0], "<=", 6)],
        maximizar=False,
    )
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    visor = ventana.resolucion._pila.currentWidget()
    assert visor._region.isHidden()  # solo se grafica con 2 variables
    ventana.resolucion.reproductor.ir_al_final()
    assert "Z′ = " in ventana.resolucion.texto_explicacion()


def test_simplex_rechaza_restricciones_mayor_igual_con_mensaje(ventana):
    ventana.abrir_metodo("simplex")
    _escribir_lineal(ventana, [1, 1], [([1, 1], ">=", 2)])
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.captura_lineal
    assert "Dos Fases" in ventana.captura_lineal._errores.text()


def test_simplex_no_acotado_muestra_aviso(ventana):
    ventana.abrir_metodo("simplex")
    _escribir_lineal(ventana, [1, 1], [([1, -1], "<=", 4)])
    ventana.captura_lineal.resolver()
    assert "no acotada" in ventana.resolucion._aviso.text()
    ventana.resolucion.reproductor.ir_al_final()
    assert "Solución no acotada" in ventana.resolucion._titulo_paso.text()
    assert not ventana.resolucion._pila.currentWidget()._region.isHidden()


def test_captura_lineal_datos_incompletos_marcan_errores(ventana):
    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.limpiar()
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.captura_lineal
    assert "escriba un número" in ventana.captura_lineal._errores.text()
    # el error del lado derecho se marca en su columna de la tabla (n + 1)
    t = ventana.captura_lineal._tabla
    assert t.item(1, 3).background().color().name().lower() == "#fbe3e0"


def test_captura_lineal_conserva_lo_escrito_al_cambiar_dimensiones(ventana):
    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.cargar_ejemplo()
    ventana.captura_lineal._variables.setValue(3)
    t = ventana.captura_lineal._tabla
    assert t.item(0, 1).text() == "5" and t.item(0, 2).text() == ""
    assert t.item(3, 4).text() == "18"  # el lado derecho se movió a la nueva última columna
    ventana.captura_lineal._restricciones.setValue(2)
    assert t.rowCount() == 3


def test_guardar_y_abrir_un_problema_lineal(ventana, monkeypatch, tmp_path):
    ruta = tmp_path / "lineal.ioproblema"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(ruta), ""))
    ventana.abrir_metodo("simplex")
    _escribir_lineal(ventana, ["1/2", 3], [([1, "2/3"], "<=", 5), ([0, 1], "<=", 2)], False)
    ventana.captura_lineal.guardar()
    ventana.captura_lineal.limpiar()
    ventana.captura_lineal.abrir()
    problema, errores = ventana.captura_lineal.leer()
    assert not errores and problema.maximizar is False
    assert problema.objetivo[0] == Fraction(1, 2)
    assert problema.restricciones[0].coeficientes[1] == Fraction(2, 3)


def test_abrir_un_archivo_de_transporte_en_la_captura_lineal_se_rechaza(
    ventana, monkeypatch, tmp_path
):
    ruta = tmp_path / "t.ioproblema"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(ruta), ""))
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: avisos.append(a))
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.guardar()
    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.abrir()
    assert avisos


def test_dos_fases_resolver_ejemplo_con_fases_y_artificiales(ventana):
    ventana.abrir_metodo("dos_fases")
    assert "Dos Fases" in ventana.captura_lineal._titulo.text()
    assert "≤, ≥ y =" in ventana.captura_lineal._nota.text()
    ventana.captura_lineal.cargar_ejemplo()
    assert ventana.captura_lineal.dimensiones == (2, 3)
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    repro = ventana.resolucion.reproductor
    repro.ir_a(2)  # Fase I: elegir pivote
    visor = ventana.resolucion._pila.currentWidget()
    assert visor.texto_resumen().startswith("Fase I · Solución actual")
    assert "W = 12" in visor.texto_resumen() or "W = " in visor.texto_resumen()
    encabezados = [
        visor._tabla.horizontalHeaderItem(c).text() for c in range(visor._tabla.columnCount())
    ]
    assert "a₂" in encabezados and "a₃" in encabezados
    repro.ir_al_final()
    assert visor.texto_resumen().startswith("Fase II · ")
    assert "Z = 21/4" in visor.texto_resumen()
    assert "x₁ = 15/2, x₂ = 9/2" in ventana.resolucion.texto_explicacion()
    visor._region.grab()


def test_dos_fases_infactible_muestra_el_aviso(ventana):
    ventana.abrir_metodo("dos_fases")
    _escribir_lineal(ventana, [1], [([1], "<=", 1), ([1], ">=", 2)])
    ventana.captura_lineal.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    assert "infactible" in ventana.resolucion._aviso.text()
    ventana.resolucion.reproductor.ir_al_final()
    assert "infactible" in ventana.resolucion._titulo_paso.text()


# ---------------------------------------------------------------------------- grafos
def _clic(widget, x, y, boton=None):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    QTest.mouseClick(
        widget,
        boton or Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int(x), int(y)),
    )


def _pantalla(editor, nombre):
    p = editor.a_pantalla(editor.modelo.nodos[nombre])
    return p.x(), p.y()


def test_dijkstra_ejemplo_nodos_etiquetas_y_ruta(ventana):
    ventana.abrir_metodo("dijkstra")
    assert ventana._pila.currentWidget() is ventana.captura_grafo
    assert "Dijkstra" in ventana.captura_grafo._titulo.text()
    ventana.captura_grafo.cargar_ejemplo()
    assert "6 nodos · 9 aristas · no dirigido" in ventana.captura_grafo._estado.text()
    ventana.captura_grafo.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    visor = ventana.resolucion._pila.currentWidget()
    repro = ventana.resolucion.reproductor
    repro.siguiente()  # A permanente
    tabla = visor._tabla
    assert [tabla.item(i, 0).text() for i in range(6)] == list("ABCDEF")
    assert tabla.item(0, 3).text() == "permanente" and tabla.item(1, 1).text() == "7"
    assert tabla.item(3, 1).text() == "∞" and tabla.item(1, 2).text() == "A"
    repro.ir_al_final()
    assert "Ruta más corta" in ventana.resolucion._titulo_paso.text()
    assert "A → C → F → E" in ventana.resolucion.texto_explicacion()
    assert visor._lienzo._estado_arista[("C", "F")] == "camino"
    visor._lienzo.grab()


def test_floyd_ejemplo_matriz_y_ruta(ventana):
    ventana.abrir_metodo("floyd_warshall")
    assert "Floyd-Warshall" in ventana.captura_grafo._titulo.text()
    ventana.captura_grafo.cargar_ejemplo()
    assert ventana.captura_grafo._dirigido.isChecked()
    ventana.captura_grafo.resolver()
    visor = ventana.resolucion._pila.currentWidget()
    ventana.resolucion.reproductor.ir_a(1)  # iteración 1: intermedio A
    tabla = visor._tabla
    assert tabla.rowCount() == 4 and tabla.columnCount() == 4
    assert tabla.item(1, 2).text() == "2"  # d(B,C) mejora de 3 a 2
    assert tabla.item(1, 2).background().color().name().lower() == "#f5b041"
    ventana.resolucion.reproductor.ir_al_final()
    assert "B → A → C → D" in ventana.resolucion.texto_explicacion()
    assert tabla.item(1, 3).text() == "4"


def test_floyd_sin_ruta_consultada_y_ciclo_negativo(ventana):
    ventana.abrir_metodo("floyd_warshall")
    cap = ventana.captura_grafo
    ed = cap.editor
    cap.limpiar()
    cap._dirigido.setChecked(True)
    for x in (100, 400, 700):
        ed.agregar_nodo_en(x, 300)
    for a, b, w in (("A", "B", 1), ("B", "C", -3), ("C", "A", 1)):
        ed.modelo.agregar_arista(a, b, Fraction(w))
    ed.refrescar()
    assert cap._origen.currentData() is None  # en Floyd la ruta es opcional
    cap.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    assert "negativo" in ventana.resolucion._aviso.text()


def test_editor_con_el_raton_crear_conectar_mover_y_eliminar(ventana, monkeypatch):
    ventana.abrir_metodo("dijkstra")
    cap = ventana.captura_grafo
    cap.limpiar()
    ed = cap.editor
    ed.resize(900, 560)
    monkeypatch.setattr(ed, "pedir_peso", lambda actual: Fraction(7))
    cap.elegir_herramienta("nodo")
    for x, y in ((150, 150), (450, 150), (750, 450)):
        _clic(ed, x, y)
    assert list(ed.modelo.nodos) == ["A", "B", "C"]
    cap.elegir_herramienta("arista")
    _clic(ed, *_pantalla(ed, "A"))
    _clic(ed, *_pantalla(ed, "B"))
    assert ed.modelo.aristas == [("A", "B", 7)]
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    # arrastrar de B a C también crea la arista
    pb, pc = _pantalla(ed, "B"), _pantalla(ed, "C")
    QTest.mousePress(
        ed,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int(pb[0]), int(pb[1])),
    )
    QTest.mouseMove(ed, QPoint(int(pc[0]), int(pc[1])))
    QTest.mouseRelease(
        ed,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int(pc[0]), int(pc[1])),
    )
    assert ("B", "C", 7) in ed.modelo.aristas
    # mover un nodo
    cap.elegir_herramienta("mover")
    antes = ed.modelo.nodos["C"]
    pc = _pantalla(ed, "C")
    QTest.mousePress(
        ed,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int(pc[0]), int(pc[1])),
    )
    QTest.mouseMove(ed, QPoint(int(pc[0]) - 120, int(pc[1]) - 60))
    QTest.mouseRelease(
        ed,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int(pc[0]) - 120, int(pc[1]) - 60),
    )
    assert ed.modelo.nodos["C"] != antes
    # eliminar una arista por su punto medio y luego un nodo
    cap.elegir_herramienta("eliminar")
    a, b = ed.a_pantalla(ed.modelo.nodos["A"]), ed.a_pantalla(ed.modelo.nodos["B"])
    _clic(ed, (a.x() + b.x()) / 2, (a.y() + b.y()) / 2 + 1)
    assert ("A", "B", 7) not in ed.modelo.aristas
    _clic(ed, *_pantalla(ed, "C"))
    assert list(ed.modelo.nodos) == ["A", "B"] and ed.modelo.aristas == []
    assert "2 nodos · 0 aristas" in cap._estado.text()


def test_editor_doble_clic_renombra_edita_peso_y_agrega(ventana, monkeypatch):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    ventana.abrir_metodo("dijkstra")
    cap = ventana.captura_grafo
    cap.cargar_ejemplo()
    ed = cap.editor
    ed.resize(900, 560)
    monkeypatch.setattr(ed, "pedir_nombre", lambda actual: "Inicio")
    px, py = _pantalla(ed, "A")
    QTest.mouseDClick(
        ed, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(px), int(py))
    )
    assert "Inicio" in ed.modelo.nodos and ed.modelo.aristas[0][0] == "Inicio"
    monkeypatch.setattr(ed, "pedir_peso", lambda actual: Fraction(99))
    a, b = ed.a_pantalla(ed.modelo.nodos["C"]), ed.a_pantalla(ed.modelo.nodos["F"])
    QTest.mouseDClick(
        ed,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        QPoint(int((a.x() + b.x()) / 2), int((a.y() + b.y()) / 2)),
    )
    assert ("C", "F", 99) in ed.modelo.aristas
    n = len(ed.modelo.nodos)
    QTest.mouseDClick(ed, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(20, 20))
    assert len(ed.modelo.nodos) == n + 1


def test_captura_grafo_validaciones(ventana):
    ventana.abrir_metodo("dijkstra")
    cap = ventana.captura_grafo
    cap.limpiar()
    cap.resolver()
    assert ventana._pila.currentWidget() is cap and "al menos un nodo" in cap._errores.text()
    cap.cargar_ejemplo()
    cap.editor.modelo.aristas[0] = ("A", "B", Fraction(-4))
    cap.resolver()  # el motor rechaza el peso negativo y la pantalla lo muestra
    assert ventana._pila.currentWidget() is cap and "Floyd-Warshall" in cap._errores.text()


def test_matriz_de_adyacencia_crea_el_grafo(ventana, monkeypatch):
    from plataforma_io.ui.pantallas.dialogo_matriz import DialogoMatriz

    ventana.abrir_metodo("dijkstra")
    cap = ventana.captura_grafo
    cap.limpiar()
    dlg = DialogoMatriz(cap)
    dlg._nodos.setValue(3)
    t = dlg._tabla
    t.item(0, 1).setText("4")
    t.item(1, 0).setText("4")
    t.item(1, 2).setText("5/2")
    dlg.aceptar()  # no simétrica: no acepta
    assert dlg.grafo is None and not dlg._error.isHidden()
    t.item(2, 1).setText("5/2")
    dlg.aceptar()
    assert dlg.grafo is not None and len(dlg.grafo.aristas) == 2
    monkeypatch.setattr(DialogoMatriz, "exec", lambda self: self.aceptar() or True)
    # al abrirse desde la captura, parte del grafo actual y lo reemplaza
    cap.cargar_ejemplo()
    assert cap.importar_matriz() is True
    assert len(cap.editor.modelo.nodos) == 6 and len(cap.editor.modelo.aristas) == 9


def test_guardar_y_abrir_un_grafo(ventana, monkeypatch, tmp_path):
    ruta = tmp_path / "red.ioproblema"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(ruta), ""))
    ventana.abrir_metodo("dijkstra")
    cap = ventana.captura_grafo
    cap.cargar_ejemplo()
    esperado = cap.leer()
    cap.guardar()
    cap.limpiar()
    cap.abrir()
    assert cap.leer() == esperado and cap.leer().posiciones == esperado.posiciones
    # un archivo de otra familia se rechaza
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: avisos.append(a))
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.guardar()
    ventana.abrir_metodo("dijkstra")
    cap.abrir()
    assert avisos


# ---------------------------------------------------------------------------- árbol de expansión
def test_kruskal_ejemplo_tabla_de_aristas_componentes_y_peso(ventana):
    ventana.abrir_metodo("kruskal")
    cap = ventana.captura_grafo
    assert "Kruskal" in cap._titulo.text()
    assert cap._origen.isHidden() and cap._destino.isHidden()  # Kruskal no usa origen ni destino
    assert not cap._dirigido.isEnabled()
    cap.cargar_ejemplo()
    cap.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    visor = ventana.resolucion._pila.currentWidget()
    repro = ventana.resolucion.reproductor
    repro.ir_a(2)  # A-D y C-E aceptadas
    tabla = visor._tabla
    assert [tabla.item(0, c).text() for c in range(4)] == ["1", "A-D", "5", "aceptada"]
    assert tabla.item(3, 3).text() == "pendiente"
    assert tabla.item(1, 0).background().color().name().lower() == "#f5b041"  # arista actual
    assert "Peso acumulado: 10" in visor._resumen.text()
    assert visor._lienzo._estado_arista[("A", "D")] == "camino"
    assert visor._lienzo._estado_nodo["A"].startswith("comp")
    repro.ir_al_final()
    assert "Peso total = 5 + 5 + 6 + 7 + 7 + 9 = 39" in ventana.resolucion.texto_explicacion()
    estados = [tabla.item(i, 3).text() for i in range(tabla.rowCount())]
    assert estados.count("aceptada") == 6 and "descartada" in estados
    visor._lienzo.grab()


def test_prim_nodo_inicial_candidatas_y_arbol(ventana):
    ventana.abrir_metodo("prim")
    cap = ventana.captura_grafo
    assert not cap._origen.isHidden() and cap._destino.isHidden()
    assert cap._etq_origen.text() == "Nodo inicial"
    cap.cargar_ejemplo()
    cap._origen.setCurrentIndex(cap._origen.findData("C"))
    cap.resolver()
    visor = ventana.resolucion._pila.currentWidget()
    ventana.resolucion.reproductor.ir_a(1)
    tabla = visor._tabla
    assert [tabla.item(i, 0).text() for i in range(tabla.rowCount())] == ["B-C", "C-E"]
    assert tabla.item(1, 2).text() == "✔"  # C-E (5) es la menor
    assert visor._lienzo._estado_nodo["C"] == "permanente"
    assert visor._lienzo._estado_nodo["E"] == "actual"
    ventana.resolucion.reproductor.ir_al_final()
    assert "Peso total = " in ventana.resolucion.texto_explicacion()
    assert "= 39" in ventana.resolucion.texto_explicacion()


def test_arbol_con_grafo_dirigido_se_convierte_a_no_dirigido(ventana):
    ventana.abrir_metodo("floyd_warshall")
    ventana.captura_grafo.cargar_ejemplo()  # dirigido
    ventana.abrir_metodo("kruskal")
    cap = ventana.captura_grafo
    assert not cap._dirigido.isChecked() and not cap.editor.modelo.dirigido
    ventana.abrir_metodo("floyd_warshall")
    assert cap._dirigido.isEnabled()  # el control se habilita de nuevo en otros métodos


def test_arbol_no_conexo_muestra_aviso_y_bosque(ventana):
    ventana.abrir_metodo("kruskal")
    cap = ventana.captura_grafo
    cap.limpiar()
    for x in (100, 300, 600, 800):
        cap.editor.agregar_nodo_en(x, 300)
    cap.editor.modelo.agregar_arista("A", "B", Fraction(1))
    cap.editor.modelo.agregar_arista("C", "D", Fraction(2))
    cap.editor.refrescar()
    cap.resolver()
    assert "no es conexo" in ventana.resolucion._aviso.text()
    ventana.resolucion.reproductor.ir_al_final()
    assert "Bosque" in ventana.resolucion._titulo_paso.text()


# ---------------------------------------------------------------------------- flujo máximo
def test_flujo_maximo_red_con_flujo_residual_y_corte(ventana):
    ventana.abrir_metodo("flujo_maximo")
    cap = ventana.captura_grafo
    assert "Edmonds-Karp" in cap._titulo.text()
    assert cap._dirigido.isChecked() and not cap._dirigido.isEnabled()
    assert cap._etq_origen.text() == "Fuente" and cap.editor.texto_peso == "Capacidad"
    cap.cargar_ejemplo()
    cap.resolver()
    assert ventana._pila.currentWidget() is ventana.resolucion
    visor = ventana.resolucion._pila.currentWidget()
    panel = visor.panel_flujo
    repro = ventana.resolucion.reproductor
    repro.ir_a(1)  # búsqueda del camino S → A → C → T
    assert "Camino: S → A → C → T (δ = 12)" in panel._resumen.text()
    assert panel.red._textos_arista[0] == "0/16"
    assert panel.red._estado_indice[0] == "camino"
    repro.ir_a(2)  # tras aumentar 12
    assert panel.red._textos_arista[0] == "12/16" and panel.red._estado_indice[2] == "camino"
    assert ("A", "S", 12) in [(a[0], a[1], a[2]) for a in panel.residual._aristas]
    repro.ir_al_final()
    assert "máximo" in panel._resumen.text() and "capacidad del corte = 23" in panel._resumen.text()
    assert panel.red._estado_nodo["S"] == "comp1" and panel.red._estado_nodo["T"] == "comp2"
    assert "corte" in set(panel.red._estado_indice.values())
    assert "12 + 7 + 4 = 23" in ventana.resolucion.texto_explicacion()
    panel.red.grab()
    panel.residual.grab()


def test_flujo_maximo_exige_dirigido_y_fuente_distinta(ventana):
    ventana.abrir_metodo("dijkstra")
    ventana.captura_grafo.cargar_ejemplo()  # grafo no dirigido
    ventana.abrir_metodo("flujo_maximo")
    cap = ventana.captura_grafo
    assert cap.editor.modelo.dirigido  # se vuelve dirigido automáticamente
    cap.cargar_ejemplo()
    cap._destino.setCurrentIndex(cap._destino.findData("S"))
    cap.resolver()
    assert ventana._pila.currentWidget() is cap and "distintos" in cap._errores.text()


def test_el_visor_vuelve_a_la_vista_general_tras_un_flujo(ventana):
    ventana.abrir_metodo("flujo_maximo")
    ventana.captura_grafo.cargar_ejemplo()
    ventana.captura_grafo.resolver()
    visor = ventana.resolucion._pila.currentWidget()
    assert visor._pila.currentWidget() is visor.panel_flujo
    ventana.abrir_metodo("dijkstra")
    ventana.captura_grafo.cargar_ejemplo()
    ventana.captura_grafo.resolver()
    assert visor._pila.currentWidget() is visor._general


def test_inicio_ya_no_muestra_metodos_proximamente(ventana):
    textos = [b.text() for b in ventana.inicio.findChildren(QPushButton)]
    assert len(textos) == 9 and not any("próximamente" in t for t in textos)


def test_abrir_un_grafo_se_ajusta_a_la_direccion_que_exige_el_metodo(ventana):
    """Un archivo no dirigido en «Flujo máximo» (o dirigido en Kruskal) no atasca la pantalla."""
    from plataforma_io.motor.ejemplos import grafo_dijkstra, grafo_floyd

    ventana.abrir_metodo("flujo_maximo")
    cap = ventana.captura_grafo
    cap.establecer_grafo(grafo_dijkstra())  # no dirigido
    assert cap.editor.modelo.dirigido and cap._dirigido.isChecked()
    ventana.abrir_metodo("kruskal")
    cap.establecer_grafo(grafo_floyd())  # dirigido
    assert not cap.editor.modelo.dirigido and not cap._dirigido.isChecked()
    ventana.abrir_metodo("dijkstra")  # dirección libre: se respeta la del grafo
    cap.establecer_grafo(grafo_floyd())
    assert cap.editor.modelo.dirigido


# ---------------------------------------------------------------------------- ejemplos y notación
@pytest.mark.parametrize(
    ("clave", "pantalla"),
    [
        ("noroeste", "captura"),
        ("vogel", "captura"),
        ("simplex", "captura_lineal"),
        ("dos_fases", "captura_lineal"),
        ("dijkstra", "captura_grafo"),
        ("floyd_warshall", "captura_grafo"),
        ("kruskal", "captura_grafo"),
        ("prim", "captura_grafo"),
        ("flujo_maximo", "captura_grafo"),
    ],
)
def test_menu_de_ejemplos_carga_y_resuelve_cada_ejemplo(ventana, clave, pantalla):
    from plataforma_io.motor.biblioteca import ejemplos_de

    ventana.abrir_metodo(clave)
    cap = getattr(ventana, pantalla)
    esperados = ejemplos_de(clave)
    assert cap._btn_ejemplo.acciones == [e.nombre for e in esperados]
    for i, ejemplo in enumerate(esperados):
        cap._btn_ejemplo.elegir(i)
        assert not cap._enunciado.isHidden()
        assert ejemplo.nombre in cap._enunciado.texto_plano
        assert ejemplo.esperado in cap._enunciado.texto_plano
        cap.resolver()
        assert ventana._pila.currentWidget() is ventana.resolucion, ejemplo.nombre
        solucion = ventana.resolucion._solucion
        assert solucion.tipo == ejemplo.tipo and solucion.objetivo == ejemplo.objetivo
        ventana.resolucion.reproductor.ir_al_final()
        ventana.abrir_metodo(clave)


def test_el_enunciado_del_ejemplo_se_oculta_al_editar_o_limpiar(ventana):
    ventana.abrir_metodo("vogel")
    cap = ventana.captura
    cap._btn_ejemplo.elegir(1)
    assert "Taha" in cap._enunciado.texto_plano
    cap._tabla.item(0, 0).setText("99")  # el usuario cambia un dato: ya no es el ejemplo
    assert cap._enunciado.isHidden()
    cap._btn_ejemplo.elegir(0)
    assert not cap._enunciado.isHidden()
    cap.limpiar()
    assert cap._enunciado.isHidden()
    ventana.abrir_metodo("dijkstra")
    g = ventana.captura_grafo
    g._btn_ejemplo.elegir(1)
    assert not g._enunciado.isHidden()
    g.editor.agregar_nodo_en(20, 20)  # editar el grafo oculta el enunciado
    assert g._enunciado.isHidden()


def test_la_explicacion_se_muestra_con_notacion_tipografica(ventana):
    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.cargar_ejemplo()
    ventana.captura_lineal.resolver()
    ventana.resolucion.reproductor.ir_a(1)
    visible = ventana.resolucion._explicacion.text()
    assert "<i>x</i><sub>2</sub>" in visible  # variables en cursiva con subíndice real
    assert "<br>" in visible and "x₂" not in visible
    assert "x₂" in ventana.resolucion.texto_explicacion()  # el texto plano se conserva
    ventana.resolucion.reproductor.ir_al_final()
    assert "<sup>3</sup>&#8260;<sub>2</sub>" in ventana.resolucion._explicacion.text()  # 3/2
    ventana.abrir_metodo("dijkstra")
    ventana.captura_grafo.cargar_ejemplo()
    ventana.captura_grafo.resolver()
    ventana.resolucion.reproductor.ir_a(1)
    assert "<i>d</i>(" in ventana.resolucion._explicacion.text()


def test_las_tablas_de_numeros_dibujan_fracciones_con_el_delegado(ventana):
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QStyleOptionViewItem

    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.cargar_ejemplo()
    ventana.captura_lineal.resolver()
    ventana.resolucion.reproductor.ir_al_final()
    tabla = ventana.resolucion._pila.currentWidget()._tabla
    delegado = tabla.itemDelegate()
    imagen = QImage(120, 40, QImage.Format.Format_RGB32)
    imagen.fill(0xFFFFFF)
    opcion = QStyleOptionViewItem()
    opcion.rect = imagen.rect()
    opcion.font = tabla.font()
    pintor = QPainter(imagen)
    delegado.paint(pintor, opcion, tabla.model().index(0, 5))  # celda «3/2»
    pintor.end()
    assert any(imagen.pixel(x, y) != 0xFFFFFFFF for x in range(120) for y in range(40))
    assert delegado.sizeHint(opcion, tabla.model().index(0, 5)).width() > 0


# ---------------------------------------------------------------------------- exportación
def _resolver_para_exportar(ventana, clave, cargar):
    ventana.abrir_metodo(clave)
    cargar()
    return ventana.resolucion


def test_exportar_pdf_del_procedimiento_completo(ventana, monkeypatch, tmp_path):
    from PySide6.QtPdf import QPdfDocument

    ventana.abrir_metodo("simplex")
    ventana.captura_lineal.cargar_ejemplo()
    ventana.captura_lineal.resolver()
    res = ventana.resolucion
    ruta = tmp_path / "procedimiento"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a[2]))
    res.reproductor.ir_a(2)
    res.exportar_pdf()
    archivo = tmp_path / "procedimiento.pdf"  # agrega la extensión si falta
    assert archivo.exists() and archivo.read_bytes().startswith(b"%PDF")
    assert avisos and "6 pasos" in avisos[0]
    assert res.reproductor.indice == 2  # la pantalla vuelve al paso en que estaba
    pdf = QPdfDocument()
    pdf.load(str(archivo))
    texto = "\n".join(pdf.getAllText(i).text() for i in range(pdf.pageCount()))
    assert pdf.pageCount() >= 3
    assert "Método Simplex" in texto and "Datos del problema" in texto and "Resultado" in texto
    assert "Paso 6 de 6" in texto and "Solución óptima" in texto
    assert "Página 1" in texto


def test_exportar_imagenes_de_un_paso_y_de_todos(ventana, monkeypatch, tmp_path):
    from PySide6.QtGui import QImage

    ventana.abrir_metodo("dijkstra")
    ventana.captura_grafo.cargar_ejemplo()
    ventana.captura_grafo.resolver()
    res = ventana.resolucion
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a[2]))
    uno = tmp_path / "paso.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(uno), ""))
    res.reproductor.ir_a(3)
    res.exportar_imagen_paso()
    imagen = QImage(str(uno))
    assert not imagen.isNull() and imagen.width() == 1600 and imagen.height() > 600
    carpeta = tmp_path / "pasos"
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(carpeta))
    res.exportar_imagenes()
    archivos = sorted(p.name for p in carpeta.iterdir())
    total = len(res._solucion.pasos)
    assert archivos == [f"paso_{i:02d}.png" for i in range(1, total + 1)]
    assert len(avisos) == 2 and f"{total} imágenes" in avisos[1]


def test_exportar_cancelando_el_dialogo_no_escribe_nada(ventana, monkeypatch, tmp_path):
    ventana.abrir_metodo("vogel")
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: ("", ""))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: "")
    avisos = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: avisos.append(a))
    res = ventana.resolucion
    res.exportar_pdf()
    res.exportar_imagen_paso()
    res.exportar_imagenes()
    assert avisos == [] and list(tmp_path.iterdir()) == []


def test_exportar_con_error_de_escritura_muestra_un_aviso(ventana, monkeypatch, tmp_path):
    ventana.abrir_metodo("noroeste")
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    imagen = tmp_path / "no_existe" / "paso.png"  # la carpeta no existe
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(imagen), ""))
    avisos = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: avisos.append(a[2]))
    ventana.resolucion.exportar_imagen_paso()
    assert avisos and "No se pudo escribir" in avisos[0]


def test_el_menu_exportar_ofrece_las_tres_opciones(ventana):
    res = ventana.resolucion
    textos = [a.text() for a in res._btn_exportar.menu().actions()]
    assert textos == [
        "PDF del procedimiento completo…",
        "Imagen PNG del paso actual…",
        "Imágenes PNG de todos los pasos…",
    ]


@pytest.mark.parametrize(
    "clave",
    [
        "noroeste",
        "vogel",
        "simplex",
        "dos_fases",
        "dijkstra",
        "floyd_warshall",
        "kruskal",
        "prim",
        "flujo_maximo",
    ],
)
def test_todos_los_metodos_se_exportan_a_pdf(ventana, monkeypatch, tmp_path, clave):
    from PySide6.QtPdf import QPdfDocument

    from plataforma_io.motor.registro import METODOS

    info = METODOS[clave]
    pantalla = {
        "Transporte": ventana.captura,
        "Programación lineal": ventana.captura_lineal,
        "Redes y grafos": ventana.captura_grafo,
    }[info.familia]
    ventana.abrir_metodo(clave)
    pantalla.cargar_ejemplo()
    pantalla.resolver()
    ruta = tmp_path / f"{clave}.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(ruta), ""))
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    ventana.resolucion.exportar_pdf()
    pdf = QPdfDocument()
    assert pdf.load(str(ruta)) == QPdfDocument.Error.None_
    assert pdf.pageCount() >= 2
    assert info.nombre in pdf.getAllText(0).text()


def test_exportar_con_la_ventana_visible_usa_la_captura_de_alta_resolucion(
    ventana, monkeypatch, tmp_path
):
    from PySide6.QtGui import QImage

    ventana.resize(1180, 760)
    ventana.show()
    ventana.abrir_metodo("vogel")
    ventana.captura.cargar_ejemplo()
    ventana.captura.resolver()
    visor = ventana.resolucion._pila.currentWidget()
    from plataforma_io.ui.exportacion import ExportadorProcedimiento

    exportador = ExportadorProcedimiento(
        "Prueba",
        "Transporte",
        ventana.resolucion._solucion,
        visor,
        ventana.resolucion.reproductor.ir_a,
    )
    imagen = exportador.imagen_visor(1)
    assert isinstance(imagen, QImage) and imagen.width() == visor.width() * 2
    destino = tmp_path / "visible.pdf"
    exportador.exportar_pdf(destino)
    assert destino.stat().st_size > 20_000


def test_nombre_de_archivo_seguro():
    from plataforma_io.ui.exportacion import nombre_archivo

    assert nombre_archivo("Redes y grafos · Dijkstra") == "Redes_y_grafos_Dijkstra"
    assert nombre_archivo("¿¡·!?") == "procedimiento"
