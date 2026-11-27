"""Visor de matrices de transporte (Esquina Noroeste y Vogel)."""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from plataforma_io.motor.modelos import Paso, formatear
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.notacion_html import FAMILIA_TRANSPORTE
from plataforma_io.ui.visores import Visor
from plataforma_io.ui.widgets.delegado_html import DelegadoHtml


def _item(
    texto: str,
    *,
    fondo: str | None = None,
    color: str | None = None,
    negrita: bool = False,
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


class VisorTransporte(Visor):
    """Matriz de costos con asignaciones; la última fila y columna muestran demanda y oferta.

    Si el estado trae ``penalizaciones_filas`` y ``penalizaciones_columnas`` (Vogel) se agregan una
    columna y una fila de penalizaciones y se resalta la línea elegida en la iteración.
    """

    def __init__(self) -> None:
        super().__init__()
        self._tabla = QTableWidget()
        self._tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabla.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._tabla.setItemDelegate(DelegadoHtml(FAMILIA_TRANSPORTE, self._tabla))
        self._tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._tabla.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        disposicion = QVBoxLayout(self)
        disposicion.setContentsMargins(0, 0, 0, 0)
        disposicion.addWidget(self._tabla)

    def mostrar(self, paso: Paso) -> None:
        e = paso.estado
        costos: tuple[tuple[Fraction, ...], ...] = e["costos"]
        m, n = len(costos), len(costos[0])
        asignaciones: dict[tuple[int, int], Fraction] = e["asignaciones"]
        filas_agotadas: frozenset[int] = e["filas_agotadas"]
        columnas_agotadas: frozenset[int] = e["columnas_agotadas"]
        resaltados = set(paso.resaltados)

        hay_pen = "penalizaciones_filas" in e
        pen_f = e.get("penalizaciones_filas", ())
        pen_c = e.get("penalizaciones_columnas", ())
        seleccion: tuple[str, int] | None = e.get("linea_seleccionada")

        compacto = n > 6  # con muchas columnas el texto largo se corta: se abrevia
        fuente_tabla = self._tabla.font()
        fuente_tabla.setPointSizeF(9.5 if compacto else 12)
        self._tabla.setFont(fuente_tabla)

        etiquetas_o = [
            f"O{i + 1}" + ("*" if e["ficticio_origen"] and i == m - 1 else "") for i in range(m)
        ]
        etiquetas_d = [
            f"D{j + 1}" + ("*" if e["ficticio_destino"] and j == n - 1 else "") for j in range(n)
        ]
        nombre_pen = "Pen." if compacto else "Penalización"
        encabezado_f = [*etiquetas_o, "Demanda"] + ([nombre_pen] if hay_pen else [])
        encabezado_c = [*etiquetas_d, "Oferta"] + ([nombre_pen] if hay_pen else [])
        self._tabla.clear()
        self._tabla.setRowCount(m + 1 + int(hay_pen))
        self._tabla.setColumnCount(n + 1 + int(hay_pen))
        self._tabla.setVerticalHeaderLabels(encabezado_f)
        self._tabla.setHorizontalHeaderLabels(encabezado_c)
        if hay_pen:
            for cabecera in (
                self._tabla.horizontalHeaderItem(n + 1),
                self._tabla.verticalHeaderItem(m + 1),
            ):
                if cabecera is not None:
                    cabecera.setToolTip("Penalización: segundo costo menor − costo menor")

        for i in range(m):
            for j in range(n):
                costo = formatear(costos[i][j])
                asignada = asignaciones.get((i, j))
                # La línea elegida se resalta solo en las celdas que seguían vigentes.
                en_seleccion = seleccion is not None and (
                    (seleccion == ("fila", i) and j not in columnas_agotadas)
                    or (seleccion == ("columna", j) and i not in filas_agotadas)
                )
                if (i, j) in resaltados:
                    fondo, color = COLORES["pivote_elemento"], None
                elif asignada is not None:
                    fondo, color = COLORES["asignada"], None
                elif en_seleccion:
                    fondo, color = COLORES["pivote_fila"], None
                elif i in filas_agotadas or j in columnas_agotadas:
                    fondo, color = COLORES["agotada"], COLORES["descartado"]
                else:
                    fondo, color = None, None
                if compacto:
                    texto = f"{formatear(asignada)} [{costo}]" if asignada is not None else costo
                else:
                    texto = (
                        f"{formatear(asignada)}\n(costo {costo})"
                        if asignada is not None
                        else f"costo {costo}"
                    )
                celda = _item(texto, fondo=fondo, color=color, negrita=asignada is not None)
                celda.setToolTip(
                    f"Costo {costo}"
                    + (f" · asignado {formatear(asignada)}" if asignada is not None else "")
                )
                self._tabla.setItem(i, j, celda)
        for i in range(m):
            restante, total = e["oferta_restante"][i], e["oferta"][i]
            self._tabla.setItem(
                i,
                n,
                self._resto(restante, total, compacto),
            )
        for j in range(n):
            restante, total = e["demanda_restante"][j], e["demanda"][j]
            self._tabla.setItem(m, j, self._resto(restante, total, compacto))
        self._tabla.setItem(m, n, _item("", fondo=COLORES["agotada"]))
        if hay_pen:
            for i in range(m):
                self._tabla.setItem(
                    i, n + 1, self._celda_penalizacion(pen_f[i], seleccion == ("fila", i))
                )
            for j in range(n):
                self._tabla.setItem(
                    m + 1, j, self._celda_penalizacion(pen_c[j], seleccion == ("columna", j))
                )
            self._tabla.setItem(m, n + 1, _item("", fondo=COLORES["agotada"]))
            self._tabla.setItem(m + 1, n, _item("", fondo=COLORES["agotada"]))
            self._tabla.setItem(m + 1, n + 1, _item("", fondo=COLORES["agotada"]))

    @staticmethod
    def _resto(restante: Fraction, total: Fraction, compacto: bool) -> QTableWidgetItem:
        """Oferta o demanda restante respecto del total (``7 de 10``; ``7/10`` si es compacto)."""
        texto = (
            f"{formatear(restante)}/{formatear(total)}"
            if compacto
            else (f"{formatear(restante)} de {formatear(total)}")
        )
        item = _item(texto, fondo=COLORES["agotada"])
        item.setToolTip(f"Restante {formatear(restante)} de {formatear(total)}")
        return item

    @staticmethod
    def _celda_penalizacion(valor: Fraction | None, elegida: bool) -> QTableWidgetItem:
        """Penalización de una línea; ``—`` si la línea ya no estaba vigente en la iteración."""
        if valor is None:
            return _item("—", fondo=COLORES["agotada"], color=COLORES["descartado"])
        if elegida:
            return _item(formatear(valor), fondo=COLORES["pivote_elemento"], negrita=True)
        return _item(formatear(valor))
