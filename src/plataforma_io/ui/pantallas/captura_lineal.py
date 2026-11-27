"""P12: captura de un problema de programación lineal (Simplex y, más adelante, Dos Fases)."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.biblioteca import Ejemplo, ejemplos_de
from plataforma_io.motor.lineal.notacion import nombre_x, polinomio
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.modelos import formatear
from plataforma_io.motor.registro import FAMILIA_LINEAL, METODOS
from plataforma_io.servicios.persistencia import (
    EXTENSION,
    ArchivoInvalido,
    abrir_problema,
    guardar_problema,
)
from plataforma_io.ui.entrada import ErrorCelda, interpretar_numero, leer_problema_lineal
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.notacion_html import FAMILIA_LINEAL as FAM_LINEAL
from plataforma_io.ui.notacion_html import a_html
from plataforma_io.ui.widgets.ejemplos import BotonEjemplos, PanelEnunciado

MAX_VARIABLES = 10  # límites del documento de diseño (sección 5.3)
MAX_RESTRICCIONES = 10
NOTA_SIMPLEX = (
    "El Simplex resuelve restricciones ≤ (con lado derecho no negativo); las restricciones "
    "≥ o = requieren el método de Dos Fases."
)
RELACIONES = (("≤", "<="), ("≥", ">="), ("=", "="))


class PantallaCapturaLineal(QWidget):
    """Tabla editable: función objetivo en la primera fila y una restricción por fila."""

    regresar = Signal()
    resolver_solicitado = Signal(object)  # ProblemaLineal ya validado

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pantalla")
        self._clave = "simplex"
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
        cuerpo.setContentsMargins(16, 14, 16, 14)
        cuerpo.setSpacing(10)

        dimensiones = QHBoxLayout()
        self._sentido = QComboBox()
        self._sentido.addItems(["Maximizar", "Minimizar"])
        self._sentido.setAccessibleName("Sentido de la optimización")
        self._variables = self._spin(MAX_VARIABLES, 2)
        self._restricciones = self._spin(MAX_RESTRICCIONES, 3)
        dimensiones.addWidget(QLabel("Objetivo"))
        dimensiones.addWidget(self._sentido)
        dimensiones.addSpacing(16)
        dimensiones.addWidget(QLabel("Variables"))
        dimensiones.addWidget(self._variables)
        dimensiones.addSpacing(16)
        dimensiones.addWidget(QLabel("Restricciones"))
        dimensiones.addWidget(self._restricciones)
        dimensiones.addStretch(1)
        ayuda = QLabel("Escriba números enteros, decimales o fracciones (5, 2.5, 5/2).")
        ayuda.setProperty("rol", "secundario")
        dimensiones.addWidget(ayuda)
        cuerpo.addLayout(dimensiones)

        self._tabla = QTableWidget()
        self._tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tabla.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tabla.itemChanged.connect(self._al_editar)
        cuerpo.addWidget(self._tabla, 1)

        self._modelo = QLabel()
        self._modelo.setTextFormat(Qt.TextFormat.RichText)
        self._texto_modelo = ""
        self._modelo.setProperty("rol", "subtitulo")
        self._nota = QLabel(NOTA_SIMPLEX)
        self._nota.setProperty("rol", "secundario")
        self._nota.setWordWrap(True)
        self._errores = QLabel()
        self._errores.setWordWrap(True)
        self._errores.setStyleSheet(f"color: {COLORES['error']};")
        self._errores.hide()
        cuerpo.addWidget(self._modelo)
        self._enunciado = PanelEnunciado(FAM_LINEAL)
        cuerpo.addWidget(self._enunciado)
        cuerpo.addWidget(self._nota)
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

        self._variables.valueChanged.connect(self._cambiar_dimensiones)
        self._restricciones.valueChanged.connect(self._cambiar_dimensiones)
        self._sentido.currentIndexChanged.connect(self._actualizar_modelo)
        self._construir_tabla(2, 3, {}, [])

    # ------------------------------------------------------------------ API pública
    def configurar(self, clave: str, nombre: str) -> None:
        self._clave = clave
        self._titulo.setText(f"{FAMILIA_LINEAL} · {nombre} · Captura")
        self._btn_ejemplo.establecer(ejemplos_de(clave))
        self._enunciado.ocultar()
        self._nota.setText(
            "Dos Fases admite restricciones ≤, ≥ y = (la Fase I busca una solución factible)."
            if clave == "dos_fases"
            else NOTA_SIMPLEX
        )
        self._ocultar_error()

    @property
    def dimensiones(self) -> tuple[int, int]:
        """``(variables, restricciones)``."""
        return self._variables.value(), self._restricciones.value()

    def establecer_datos(self, problema: ProblemaLineal) -> None:
        """Carga un problema en la tabla (ajusta variables y restricciones)."""
        n, m = problema.n_variables, len(problema.restricciones)
        if n > MAX_VARIABLES or m > MAX_RESTRICCIONES:
            raise ValueError(
                f"El problema tiene {n} variables y {m} restricciones; la interfaz admite hasta "
                f"{MAX_VARIABLES} y {MAX_RESTRICCIONES}."
            )
        valores: dict[tuple[int, int], str] = {}
        for j, c in enumerate(problema.objetivo):
            valores[(0, j)] = formatear(c)
        relaciones: list[str] = []
        for i, r in enumerate(problema.restricciones, start=1):
            for j, c in enumerate(r.coeficientes):
                valores[(i, j)] = formatear(c)
            valores[(i, n + 1)] = formatear(r.lado_derecho)
            relaciones.append(r.relacion.value)
        self._en_carga = True
        self._sentido.setCurrentIndex(0 if problema.maximizar else 1)
        self._variables.setValue(n)
        self._restricciones.setValue(m)
        self._en_carga = False
        self._construir_tabla(n, m, valores, relaciones)
        self._ocultar_error()

    def leer(self) -> tuple[ProblemaLineal | None, list[ErrorCelda]]:
        n = self._variables.value()
        textos = self._textos()
        # columnas de la tabla: n coeficientes, relación, lado derecho → (n + 1) para el lector
        compactos = [[*fila[:n], fila[n + 1]] for fila in textos]
        return leer_problema_lineal(
            self._sentido.currentIndex() == 0, compactos, self._relaciones()
        )

    def resolver(self) -> None:
        problema, errores = self.leer()
        n = self._variables.value()
        # el lector numera el lado derecho como columna n; en la tabla está en n + 1
        errores = [
            ErrorCelda(e.fila, e.columna + 1 if e.columna == n else e.columna, e.mensaje)
            for e in errores
        ]
        self._marcar_errores(errores)
        if problema is None:
            return
        self._ocultar_error()
        self.resolver_solicitado.emit(problema)

    def cargar_ejemplo(self) -> None:
        """Carga el primer ejemplo (el clásico) del método."""
        ejemplos = ejemplos_de(self._clave)
        if ejemplos:
            self.cargar_ejemplo_elegido(ejemplos[0])

    def cargar_ejemplo_elegido(self, ejemplo: Ejemplo) -> None:
        self.establecer_datos(ejemplo.problema)
        self._enunciado.mostrar(ejemplo)

    def limpiar(self) -> None:
        self._enunciado.ocultar()
        n, m = self.dimensiones
        self._construir_tabla(n, m, {}, [])
        self._ocultar_error()

    def mostrar_error(self, mensaje: str) -> None:
        self._errores.setText(mensaje)
        self._errores.show()

    def guardar(self) -> None:
        problema, errores = self.leer()
        n = self._variables.value()
        self._marcar_errores(
            [
                ErrorCelda(e.fila, e.columna + 1 if e.columna == n else e.columna, e.mensaje)
                for e in errores
            ]
        )
        if problema is None:
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Guardar problema", "", f"Problema de Solvex (*{EXTENSION})"
        )
        if not ruta:
            return
        if not ruta.endswith(EXTENSION):
            ruta += EXTENSION
        try:
            guardar_problema(ruta, self._clave, problema.a_dict())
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
            if clave not in METODOS or METODOS[clave].familia != FAMILIA_LINEAL:
                raise ArchivoInvalido(
                    "El archivo no corresponde a un problema de programación lineal."
                )
            self.establecer_datos(ProblemaLineal.desde_dict(datos))
        except (ArchivoInvalido, KeyError, ValueError, ZeroDivisionError, TypeError) as exc:
            QMessageBox.warning(self, "No se pudo abrir", str(exc))

    # ------------------------------------------------------------------ internos
    @staticmethod
    def _spin(maximo: int, inicial: int) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(1, maximo)
        spin.setValue(inicial)
        return spin

    def _textos(self) -> list[list[str]]:
        t = self._tabla
        return [
            [(t.item(i, j).text() if t.item(i, j) else "") for j in range(t.columnCount())]
            for i in range(t.rowCount())
        ]

    def _relaciones(self) -> list[str]:
        t, n = self._tabla, self._variables.value()
        combos = [t.cellWidget(i, n) for i in range(1, t.rowCount())]
        return [c.currentData() if isinstance(c, QComboBox) else "<=" for c in combos]

    def _construir_tabla(
        self,
        n: int,
        m: int,
        valores: dict[tuple[int, int], str],
        relaciones: list[str],
    ) -> None:
        t = self._tabla
        t.blockSignals(True)
        t.clear()
        t.setRowCount(m + 1)
        t.setColumnCount(n + 2)
        t.setVerticalHeaderLabels(["Objetivo", *(f"R{i}" for i in range(1, m + 1))])
        t.setHorizontalHeaderLabels([*(nombre_x(j) for j in range(n)), "Relación", "Lado derecho"])
        cabecera = t.horizontalHeader()
        for j in range(n):
            cabecera.setSectionResizeMode(j, QHeaderView.ResizeMode.Stretch)
        for j in (n, n + 1):  # «Relación» y «Lado derecho» no deben cortarse con muchas variables
            cabecera.setSectionResizeMode(j, QHeaderView.ResizeMode.ResizeToContents)
        gris = QBrush(QColor(COLORES["agotada"]))
        for i in range(m + 1):
            for j in range(n + 2):
                if j == n and i >= 1:
                    combo = QComboBox()
                    for texto, dato in RELACIONES:
                        combo.addItem(texto, dato)
                    previa = relaciones[i - 1] if i - 1 < len(relaciones) else "<="
                    combo.setCurrentIndex([d for _, d in RELACIONES].index(previa))
                    combo.setAccessibleName(f"Relación de la restricción {i}")
                    t.setCellWidget(i, j, combo)
                    continue
                item = QTableWidgetItem(valores.get((i, j), ""))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if i == 0 and j >= n:
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                    item.setBackground(gris)
                    if j == n:
                        item.setText("Z =")
                t.setItem(i, j, item)
        t.blockSignals(False)
        self._actualizar_modelo()

    def _cambiar_dimensiones(self) -> None:
        if self._en_carga:
            return
        n_viejo, m_viejo = self._tabla.columnCount() - 2, self._tabla.rowCount() - 1
        textos, relaciones = self._textos(), self._relaciones()
        n, m = self.dimensiones
        valores: dict[tuple[int, int], str] = {}
        for i in range(min(m, m_viejo) + 1):
            for j in range(min(n, n_viejo)):
                valores[(i, j)] = textos[i][j]
            if i >= 1:
                valores[(i, n + 1)] = textos[i][n_viejo + 1]
        self._construir_tabla(n, m, valores, relaciones)
        self._ocultar_error()

    def _al_editar(self, item: QTableWidgetItem) -> None:
        self._enunciado.ocultar()  # los datos ya no son los del ejemplo
        n = self._tabla.columnCount() - 2
        self._tabla.blockSignals(True)
        item.setBackground(QBrush(QColor("white")))
        item.setForeground(QBrush(QColor(COLORES["texto"])))
        self._tabla.blockSignals(False)
        if item.row() == 0 and item.column() < n:
            self._actualizar_modelo()

    def _actualizar_modelo(self) -> None:
        """Muestra la función objetivo con notación matemática mientras se escribe."""
        n = self._tabla.columnCount() - 2
        sentido = "Maximizar" if self._sentido.currentIndex() == 0 else "Minimizar"
        try:
            coef = [interpretar_numero(self._tabla.item(0, j).text()) for j in range(n)]
        except (ValueError, AttributeError):
            self._establecer_modelo(
                f"{sentido} Z = …  (complete los coeficientes de la fila Objetivo)"
            )
            return
        self._establecer_modelo(f"{sentido} Z = {polinomio(coef, [nombre_x(j) for j in range(n)])}")

    def _establecer_modelo(self, texto: str) -> None:
        self._texto_modelo = texto
        self._modelo.setText(a_html(texto, FAM_LINEAL))

    def texto_modelo(self) -> str:
        """Texto plano del modelo que se muestra bajo la tabla."""
        return self._texto_modelo

    def _marcar_errores(self, errores: list[ErrorCelda]) -> None:
        t = self._tabla
        t.blockSignals(True)
        for e in errores:
            item = t.item(e.fila, e.columna)
            if item is not None:
                item.setBackground(QBrush(QColor("#FBE3E0")))
                item.setForeground(QBrush(QColor(COLORES["error"])))
        t.blockSignals(False)
        if not errores:
            self._ocultar_error()
            return
        lineas = [e.mensaje for e in errores[:5]]
        if len(errores) > 5:
            lineas.append(f"... y {len(errores) - 5} errores más.")
        self.mostrar_error("\n".join(lineas))

    def _ocultar_error(self) -> None:
        self._errores.clear()
        self._errores.hide()
