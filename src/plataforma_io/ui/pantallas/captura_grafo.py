"""P13: captura de un grafo con el editor interactivo (camino más corto y demás redes)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.biblioteca import Ejemplo, ejemplos_de
from plataforma_io.motor.grafos.modelo import Grafo
from plataforma_io.motor.registro import FAMILIA_GRAFOS, METODOS
from plataforma_io.servicios.persistencia import (
    EXTENSION,
    ArchivoInvalido,
    abrir_problema,
    guardar_problema,
)
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.grafo_editable import GrafoEditable
from plataforma_io.ui.notacion_html import FAMILIA_GRAFOS as FAM_GRAFOS
from plataforma_io.ui.pantallas.dialogo_matriz import DialogoMatriz
from plataforma_io.ui.widgets.ejemplos import BotonEjemplos, PanelEnunciado
from plataforma_io.ui.widgets.lienzo_grafo import EditorGrafo

NINGUNO = "(ninguno)"
HERRAMIENTAS = (
    ("mover", "Mover"),
    ("nodo", "Nodo"),
    ("arista", "Arista"),
    ("eliminar", "Eliminar"),
)
# método → (usa origen, usa destino, obligatorios, etiqueta del origen, etiqueta del destino,
#           dirección: "libre", "no" (solo no dirigido) o "si" (solo dirigido), texto del peso)
CONFIG = {
    "dijkstra": (True, True, True, "Origen", "Destino", "libre", "Peso"),
    "floyd_warshall": (True, True, False, "Ruta: origen", "Ruta: destino", "libre", "Peso"),
    "kruskal": (False, False, False, "", "", "no", "Peso"),
    "prim": (True, False, False, "Nodo inicial", "", "no", "Peso"),
    "flujo_maximo": (True, True, True, "Fuente", "Sumidero", "si", "Capacidad"),
}


class PantallaCapturaGrafo(QWidget):
    """Editor de grafos: herramientas, nodo de origen y destino, matriz de adyacencia."""

    regresar = Signal()
    resolver_solicitado = Signal(object)  # Grafo ya validado

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pantalla")
        self._clave = "dijkstra"
        self._obligatorios = True
        self._direccion = "libre"
        self._usa_origen = self._usa_destino = True
        self._en_carga = False

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        barra = QFrame()
        barra.setObjectName("barra")
        barra.setFixedHeight(56)
        fila = QHBoxLayout(barra)
        fila.setContentsMargins(16, 0, 16, 0)
        self._btn_inicio = QPushButton("← Inicio")
        self._btn_inicio.clicked.connect(self.regresar.emit)
        self._titulo = QLabel()
        self._titulo.setProperty("rol", "titulo")
        self._btn_abrir = QPushButton("Abrir")
        self._btn_abrir.clicked.connect(self.abrir)
        self._btn_guardar = QPushButton("Guardar")
        self._btn_guardar.clicked.connect(self.guardar)
        fila.addWidget(self._btn_inicio)
        fila.addWidget(self._titulo, 1)
        fila.addWidget(self._btn_abrir)
        fila.addWidget(self._btn_guardar)
        raiz.addWidget(barra)

        panel = QFrame()
        panel.setObjectName("panel")
        cuerpo = QVBoxLayout(panel)
        cuerpo.setContentsMargins(16, 12, 16, 12)
        cuerpo.setSpacing(8)

        herramientas = QHBoxLayout()
        self._grupo = QButtonGroup(self)
        self._botones: dict[str, QPushButton] = {}
        for clave, texto in HERRAMIENTAS:
            boton = QPushButton(texto)
            boton.setCheckable(True)
            boton.setAccessibleName(f"Herramienta {texto}")
            boton.clicked.connect(lambda _=False, c=clave: self.elegir_herramienta(c))
            self._grupo.addButton(boton)
            self._botones[clave] = boton
            herramientas.addWidget(boton)
        self._grupo.setExclusive(True)
        self._dirigido = QCheckBox("Dirigido")
        self._dirigido.toggled.connect(self._cambiar_direccion)
        self._origen = QComboBox()
        self._destino = QComboBox()
        self._etq_origen, self._etq_destino = QLabel("Origen"), QLabel("Destino")
        self._btn_matriz = QPushButton("Matriz de adyacencia…")
        self._btn_matriz.clicked.connect(self.importar_matriz)
        herramientas.addSpacing(16)
        herramientas.addWidget(self._dirigido)
        herramientas.addSpacing(16)
        herramientas.addWidget(self._etq_origen)
        herramientas.addWidget(self._origen)
        herramientas.addWidget(self._etq_destino)
        herramientas.addWidget(self._destino)
        herramientas.addStretch(1)
        herramientas.addWidget(self._btn_matriz)
        cuerpo.addLayout(herramientas)

        self._editor = EditorGrafo()
        self._editor.modificado.connect(self._al_modificar)
        self._editor.mensaje.connect(self._mostrar_ayuda)
        cuerpo.addWidget(self._editor, 1)

        self._estado = QLabel()
        self._estado.setProperty("rol", "secundario")
        self._ayuda = QLabel()
        self._ayuda.setProperty("rol", "secundario")
        self._errores = QLabel()
        self._errores.setWordWrap(True)
        self._errores.setStyleSheet(f"color: {COLORES['error']};")
        self._errores.hide()
        cuerpo.addWidget(self._estado)
        cuerpo.addWidget(self._ayuda)
        self._enunciado = PanelEnunciado(FAM_GRAFOS)
        cuerpo.addWidget(self._enunciado)
        cuerpo.addWidget(self._errores)

        contenedor = QVBoxLayout()
        contenedor.setContentsMargins(12, 12, 12, 8)
        contenedor.addWidget(panel, 1)
        raiz.addLayout(contenedor, 1)

        pie = QFrame()
        pie.setObjectName("barra")
        pie.setFixedHeight(56)
        fila_pie = QHBoxLayout(pie)
        fila_pie.setContentsMargins(16, 0, 16, 0)
        self._btn_ejemplo = BotonEjemplos()
        self._btn_ejemplo.elegido.connect(self.cargar_ejemplo_elegido)
        self._btn_limpiar = QPushButton("Limpiar")
        self._btn_limpiar.clicked.connect(self.limpiar)
        self._btn_resolver = QPushButton("Resolver paso a paso")
        self._btn_resolver.setProperty("primario", True)
        self._btn_resolver.clicked.connect(self.resolver)
        self._btn_resolver.setToolTip("Resolver (Ctrl+Enter)")
        for tecla in ("Ctrl+Return", "Ctrl+Enter"):
            atajo = QShortcut(QKeySequence(tecla), self)
            atajo.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            atajo.activated.connect(self.resolver)
        fila_pie.addWidget(self._btn_ejemplo)
        fila_pie.addWidget(self._btn_limpiar)
        fila_pie.addStretch(1)
        fila_pie.addWidget(self._btn_resolver)
        raiz.addWidget(pie)

        self.elegir_herramienta("nodo")
        self._al_modificar()

    # ------------------------------------------------------------------ API pública
    @property
    def editor(self) -> EditorGrafo:
        return self._editor

    def configurar(self, clave: str, nombre: str) -> None:
        self._clave = clave
        usa_o, usa_d, self._obligatorios, etq_o, etq_d, direccion, texto_peso = CONFIG.get(
            clave, (True, True, True, "Origen", "Destino", "libre", "Peso")
        )
        self._editor.texto_peso = texto_peso
        self._usa_origen, self._usa_destino = usa_o, usa_d
        self._direccion = direccion
        for widget, visible in (
            (self._etq_origen, usa_o),
            (self._origen, usa_o),
            (self._etq_destino, usa_d),
            (self._destino, usa_d),
        ):
            widget.setVisible(visible)
        self._etq_origen.setText(etq_o)
        self._etq_destino.setText(etq_d)
        self._dirigido.setEnabled(direccion == "libre")
        if direccion == "no" and self._dirigido.isChecked():
            self._dirigido.setChecked(False)  # une las aristas opuestas (ver GrafoEditable)
        elif direccion == "si" and not self._dirigido.isChecked():
            self._dirigido.setChecked(True)
        self._titulo.setText(f"Redes y grafos · {nombre} · Captura")
        self._btn_ejemplo.establecer(ejemplos_de(clave))
        self._enunciado.ocultar()
        self._actualizar_combos()
        self._ocultar_error()

    def elegir_herramienta(self, clave: str) -> None:
        self._botones[clave].setChecked(True)
        self._editor.establecer_herramienta(clave)

    def establecer_grafo(self, grafo: Grafo) -> None:
        """Carga un grafo en el editor (con su dirección, posiciones, origen y destino)."""
        modelo = GrafoEditable.desde_grafo(grafo)
        if self._direccion == "no":  # método solo para no dirigidos: se unen las aristas opuestas
            modelo.establecer_dirigido(False)
        elif self._direccion == "si":  # método solo para redes dirigidas
            modelo.establecer_dirigido(True)
        self._en_carga = True
        self._dirigido.setChecked(modelo.dirigido)
        self._editor.cargar(modelo)
        self._en_carga = False
        self._actualizar_combos(grafo.origen, grafo.destino, reiniciar=True)
        self._ocultar_error()

    def leer(self) -> Grafo:
        origen = self._origen.currentData() if self._usa_origen else None
        destino = self._destino.currentData() if self._usa_destino else None
        return self._editor.modelo.a_grafo(origen, destino)

    def resolver(self) -> None:
        grafo = self.leer()
        errores = self._validar(grafo)
        if errores:
            self.mostrar_error("\n".join(errores))
            return
        self._ocultar_error()
        self.resolver_solicitado.emit(grafo)

    def cargar_ejemplo(self) -> None:
        """Carga el primer ejemplo (el clásico) del método."""
        ejemplos = ejemplos_de(self._clave)
        if ejemplos:
            self.cargar_ejemplo_elegido(ejemplos[0])

    def cargar_ejemplo_elegido(self, ejemplo: Ejemplo) -> None:
        self.establecer_grafo(ejemplo.problema)
        self._enunciado.mostrar(ejemplo)

    def limpiar(self) -> None:
        self._enunciado.ocultar()
        self._editor.cargar(GrafoEditable(self._dirigido.isChecked()))
        self._ocultar_error()

    def importar_matriz(self) -> bool:
        """Abre el diálogo de matriz de adyacencia; devuelve ``True`` si se creó un grafo."""
        dialogo = DialogoMatriz(self, self.leer() if self._editor.modelo.nodos else None)
        if dialogo.exec() and dialogo.grafo is not None:
            self.establecer_grafo(dialogo.grafo)
            return True
        return False

    def mostrar_error(self, mensaje: str) -> None:
        self._errores.setText(mensaje)
        self._errores.show()

    def guardar(self) -> None:
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Guardar problema", "", f"Problema de Solvex (*{EXTENSION})"
        )
        if not ruta:
            return
        if not ruta.endswith(EXTENSION):
            ruta += EXTENSION
        try:
            guardar_problema(ruta, self._clave, self.leer().a_dict())
        except OSError as exc:
            self.mostrar_error(f"No se pudo guardar el archivo: {exc}")

    def abrir(self) -> None:
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Abrir problema", "", f"Problema de Solvex (*{EXTENSION})"
        )
        if not ruta:
            return
        try:
            clave, datos = abrir_problema(Path(ruta))
            if clave not in METODOS or METODOS[clave].familia != FAMILIA_GRAFOS:
                raise ArchivoInvalido("El archivo no corresponde a un problema de grafos.")
            grafo = Grafo.desde_dict(datos)
            if len(grafo.nodos) > 30:
                raise ValueError("El grafo tiene más de 30 nodos, el máximo admitido.")
            self.establecer_grafo(grafo)
        except (ArchivoInvalido, KeyError, ValueError, TypeError, ZeroDivisionError) as exc:
            QMessageBox.warning(self, "No se pudo abrir", str(exc))

    # ------------------------------------------------------------------ internos
    def _validar(self, grafo: Grafo) -> list[str]:
        errores: list[str] = []
        if not grafo.nodos:
            return ["Cree al menos un nodo con la herramienta «Nodo»."]
        if self._obligatorios:
            if self._usa_origen and grafo.origen is None:
                errores.append("Elija el nodo de origen.")
            if self._usa_destino and grafo.destino is None:
                errores.append("Elija el nodo de destino.")
        elif (
            self._usa_origen
            and self._usa_destino
            and (grafo.origen is None) != (grafo.destino is None)
        ):
            errores.append("Para consultar una ruta elija origen y destino (o ninguno de los dos).")
        return errores

    def _cambiar_direccion(self, dirigido: bool) -> None:
        if self._en_carga:
            return
        self._editor.modelo.establecer_dirigido(dirigido)
        self._editor.refrescar()

    def _actualizar_combos(
        self,
        origen: str | None = None,
        destino: str | None = None,
        reiniciar: bool = False,
    ) -> None:
        """Rellena los selectores con los nodos del grafo.

        Conserva la elección actual salvo que se indique otra; con ``reiniciar`` (al cargar un
        grafo nuevo) se descarta la elección anterior: solo vale la que traiga el grafo cargado.
        """
        nodos = list(self._editor.modelo.nodos)
        for combo, previo in ((self._origen, origen), (self._destino, destino)):
            actual = previo if (previo is not None or reiniciar) else combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            if not self._obligatorios:
                combo.addItem("(el primero)" if self._clave == "prim" else NINGUNO, None)
            for v in nodos:
                combo.addItem(v, v)
            indice = combo.findData(actual) if actual in nodos else -1
            if indice >= 0:
                combo.setCurrentIndex(indice)
            combo.blockSignals(False)
        if self._obligatorios and nodos:
            if self._origen.currentData() is None:
                self._origen.setCurrentIndex(0)
            if self._destino.currentData() is None:
                self._destino.setCurrentIndex(len(nodos) - 1)

    def _al_modificar(self) -> None:
        if not self._en_carga:
            self._enunciado.ocultar()  # el grafo ya no es el del ejemplo
        m = self._editor.modelo
        self._estado.setText(
            f"{len(m.nodos)} nodos · {len(m.aristas)} aristas · "
            + ("dirigido" if m.dirigido else "no dirigido")
        )
        self._actualizar_combos()
        self._ocultar_error()

    def _mostrar_ayuda(self, texto: str) -> None:
        self._ayuda.setText(texto)

    def _ocultar_error(self) -> None:
        self._errores.clear()
        self._errores.hide()
