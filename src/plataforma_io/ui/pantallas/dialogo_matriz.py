"""Cuadro de diálogo para capturar un grafo como matriz de adyacencia (RF-22)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.grafos.modelo import MAX_NODOS, Grafo, nombre_nodo
from plataforma_io.motor.modelos import formatear
from plataforma_io.ui.entrada import leer_matriz_adyacencia
from plataforma_io.ui.estilos import COLORES


class DialogoMatriz(QDialog):
    """Tabla n × n de pesos; el resultado queda en ``grafo`` al aceptar."""

    def __init__(self, parent: QWidget | None = None, actual: Grafo | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Matriz de adyacencia")
        self.resize(640, 520)
        self.grafo: Grafo | None = None
        self._nombres: list[str] = [nombre_nodo(i) for i in range(3)]

        raiz = QVBoxLayout(self)
        fila = QHBoxLayout()
        self._nodos = QSpinBox()
        self._nodos.setRange(1, MAX_NODOS)
        self._nodos.setValue(3)
        self._dirigido = QCheckBox("Grafo dirigido")
        fila.addWidget(QLabel("Nodos"))
        fila.addWidget(self._nodos)
        fila.addSpacing(16)
        fila.addWidget(self._dirigido)
        fila.addStretch(1)
        raiz.addLayout(fila)
        ayuda = QLabel(
            "Escriba el peso de la arista de la fila hacia la columna. Deje la celda vacía (o "
            "escriba ∞) si no hay arista; la diagonal se ignora. Sin dirección, la matriz debe "
            "ser simétrica."
        )
        ayuda.setWordWrap(True)
        ayuda.setProperty("rol", "secundario")
        raiz.addWidget(ayuda)

        self._tabla = QTableWidget()
        self._tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tabla.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tabla.itemChanged.connect(self._al_editar)
        raiz.addWidget(self._tabla, 1)
        self._error = QLabel()
        self._error.setWordWrap(True)
        self._error.setStyleSheet(f"color: {COLORES['error']};")
        self._error.hide()
        raiz.addWidget(self._error)
        botones = QHBoxLayout()
        botones.addStretch(1)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        self._aceptar = QPushButton("Crear grafo")
        self._aceptar.setProperty("primario", True)
        self._aceptar.clicked.connect(self.aceptar)
        botones.addWidget(cancelar)
        botones.addWidget(self._aceptar)
        raiz.addLayout(botones)

        valores: dict[tuple[int, int], str] = {}
        if actual is not None and actual.nodos:
            self._nombres = list(actual.nodos)
            self._nodos.setValue(len(actual.nodos))
            self._dirigido.setChecked(actual.dirigido)
            for i, fila_m in enumerate(actual.a_matriz()):
                for j, w in enumerate(fila_m):
                    if w is not None:
                        valores[(i, j)] = formatear(w)
        self._construir(len(self._nombres), valores)
        self._nodos.valueChanged.connect(self._cambiar_tamano)

    # ------------------------------------------------------------------ API
    def textos(self) -> list[list[str]]:
        t = self._tabla
        return [
            [(t.item(i, j).text() if t.item(i, j) else "") for j in range(t.columnCount())]
            for i in range(t.rowCount())
        ]

    def aceptar(self) -> None:
        grafo, errores = leer_matriz_adyacencia(
            self.textos(), self._nombres, self._dirigido.isChecked()
        )
        t = self._tabla
        for e in errores:
            item = t.item(e.fila, e.columna)
            if item is not None:
                t.blockSignals(True)
                item.setBackground(QBrush(QColor("#FBE3E0")))
                t.blockSignals(False)
        if grafo is None:
            self._error.setText("\n".join(e.mensaje for e in errores[:5]))
            self._error.show()
            return
        self.grafo = grafo
        self.accept()

    # ------------------------------------------------------------------ internos
    def _construir(self, n: int, valores: dict[tuple[int, int], str]) -> None:
        t = self._tabla
        t.blockSignals(True)
        t.clear()
        t.setRowCount(n)
        t.setColumnCount(n)
        t.setVerticalHeaderLabels(self._nombres[:n])
        t.setHorizontalHeaderLabels(self._nombres[:n])
        gris = QBrush(QColor(COLORES["agotada"]))
        for i in range(n):
            for j in range(n):
                item = QTableWidgetItem(valores.get((i, j), ""))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if i == j:
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                    item.setBackground(gris)
                t.setItem(i, j, item)
        t.blockSignals(False)
        self._error.hide()

    def _cambiar_tamano(self) -> None:
        n_viejo = self._tabla.rowCount()
        n = self._nodos.value()
        textos = self.textos()
        nombres = self._nombres[:n]
        while len(nombres) < n:  # nombres automáticos que no choquen con los existentes
            k = len(nombres)
            while nombre_nodo(k) in nombres:
                k += 1
            nombres.append(nombre_nodo(k))
        self._nombres = nombres
        valores = {
            (i, j): textos[i][j] for i in range(min(n, n_viejo)) for j in range(min(n, n_viejo))
        }
        self._construir(n, valores)

    def _al_editar(self, item: QTableWidgetItem) -> None:
        self._tabla.blockSignals(True)
        item.setBackground(QBrush(QColor("white")))
        self._tabla.blockSignals(False)
