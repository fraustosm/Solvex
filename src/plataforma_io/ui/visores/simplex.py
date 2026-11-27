"""Visor del Simplex: tabla con pivote resaltado, solución actual y región factible."""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.lineal.notacion import numero
from plataforma_io.motor.modelos import Paso
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.notacion_html import FAMILIA_LINEAL, a_html
from plataforma_io.ui.visores import Visor
from plataforma_io.ui.widgets.delegado_html import DelegadoHtml
from plataforma_io.ui.widgets.region import WidgetRegion


def _item(
    texto: str, *, fondo: str | None = None, color: str | None = None, negrita: bool = False
) -> QTableWidgetItem:
    item = QTableWidgetItem(texto)
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled)
    if fondo:
        item.setBackground(QBrush(QColor(fondo)))
    if color:
        item.setForeground(QBrush(QColor(color)))
    if negrita:
        fuente = QFont()
        fuente.setBold(True)
        item.setFont(fuente)
    return item


class VisorSimplex(Visor):
    """Tabla del Simplex; el pivote, su fila y su columna se resaltan y se muestran las razones."""

    def __init__(self) -> None:
        super().__init__()
        self._texto_resumen = ""
        self._tabla = QTableWidget()
        self._tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabla.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        cabecera = self._tabla.horizontalHeader()
        cabecera.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        cabecera.setMinimumSectionSize(58)  # con muchas variables la tabla se desplaza
        self._tabla.verticalHeader().setVisible(False)
        self._tabla.setItemDelegate(DelegadoHtml(FAMILIA_LINEAL, self._tabla))
        self._resumen = QLabel()
        self._resumen.setTextFormat(Qt.TextFormat.RichText)
        self._resumen.setWordWrap(True)
        self._resumen.setProperty("rol", "subtitulo")
        izquierda = QWidget()
        disposicion = QVBoxLayout(izquierda)
        disposicion.setContentsMargins(0, 0, 0, 0)
        disposicion.addWidget(self._resumen)
        disposicion.addWidget(self._tabla, 1)
        self._region = WidgetRegion()
        self._region.hide()
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(izquierda)
        divisor.addWidget(self._region)
        divisor.setStretchFactor(0, 3)
        divisor.setStretchFactor(1, 2)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(divisor)

    def texto_resumen(self) -> str:
        """Texto plano del resumen «Solución actual…»."""
        return self._texto_resumen

    def mostrar(self, paso: Paso) -> None:
        e = paso.estado
        nombres: tuple[str, ...] = e["nombres"]
        base: tuple[int, ...] = e["base"]
        filas: tuple[tuple[Fraction, ...], ...] = e["tabla"]
        razones = e["razones"]
        col_p, fila_p = e["columna_pivote"], e["fila_pivote"]
        final = bool(e.get("final"))
        n_cols = len(nombres)
        m = len(base)
        con_razon = razones is not None
        resaltados = set(paso.resaltados)

        self._tabla.clear()
        self._tabla.setRowCount(m + 1)
        self._tabla.setColumnCount(n_cols + 2 + int(con_razon))
        encabezados = ["Base", *nombres, "LD"] + (["θ"] if con_razon else [])
        self._tabla.setHorizontalHeaderLabels(encabezados)
        for c in e.get("artificiales", ()):  # las columnas artificiales se distinguen en gris
            cabecera = QTableWidgetItem(nombres[c])
            cabecera.setForeground(QBrush(QColor(COLORES["descartado"])))
            cabecera.setBackground(QBrush(QColor(COLORES["agotada"])))
            self._tabla.setHorizontalHeaderItem(c + 1, cabecera)

        for r in range(m + 1):
            es_z = r == 0
            etiqueta = e["etiqueta_z"] if es_z else nombres[base[r - 1]]
            en_fila = fila_p is not None and r == fila_p + 1
            fondo_fila = (
                COLORES["pivote_fila"] if en_fila else (COLORES["agotada"] if es_z else None)
            )
            self._tabla.setItem(r, 0, _item(etiqueta, fondo=fondo_fila, negrita=True))
            for c in range(n_cols + 1):
                valor = filas[r][c]
                fondo = fondo_fila
                if col_p is not None and c == col_p and not en_fila:
                    fondo = COLORES["pivote_fila"]
                if (r, c) in resaltados:
                    fondo = COLORES["pivote_elemento"]
                if final and es_z and c < n_cols and valor == 0 and (c not in base):
                    fondo = COLORES["asignada"]
                es_ld = c == n_cols
                self._tabla.setItem(
                    r,
                    c + 1,
                    _item(
                        numero(valor),
                        fondo=fondo,
                        negrita=(r, c) in resaltados or es_ld or es_z,
                    ),
                )
            if con_razon:
                texto = ""
                if not es_z:
                    teta = razones[r - 1]
                    texto = "—" if teta is None else numero(teta)
                self._tabla.setItem(
                    r,
                    n_cols + 2,
                    _item(
                        texto,
                        fondo=COLORES["pivote_elemento"] if en_fila else None,
                        negrita=en_fila,
                    ),
                )
        n = e["n_originales"]
        punto = ", ".join(f"{nombres[j]} = {numero(v)}" for j, v in enumerate(e["punto"][:n]))
        fase = {1: "Fase I · ", 2: "Fase II · "}.get(e.get("fase"), "")
        objetivo = e.get("nombre_obj", "Z")
        self._texto_resumen = (
            f"{fase}Solución actual: {punto} · {objetivo} = {numero(e['valor_z'])}"
        )
        self._resumen.setText(a_html(self._texto_resumen, FAMILIA_LINEAL))

        region = e["region"]
        self._region.setVisible(region is not None)
        if region is not None:
            self._region.establecer(
                region,
                e["recorrido"],
                e["punto"],
                e["objetivo"],
                e["valor_z"],
                final,
            )
