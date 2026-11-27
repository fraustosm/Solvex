"""Delegado que dibuja el texto de las celdas con la notación matemática tipográfica."""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, QPointF, QSize, Qt
from PySide6.QtGui import QAbstractTextDocumentLayout, QPainter, QPalette, QTextDocument
from PySide6.QtWidgets import (
    QApplication,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
)

from plataforma_io.ui.notacion_html import a_html


class DelegadoHtml(QStyledItemDelegate):
    """Dibuja ``a_html(texto)`` centrado en la celda; el fondo y el color los toma del ítem."""

    def __init__(self, familia: str = "", parent: object | None = None) -> None:
        super().__init__(parent)  # type: ignore[arg-type]
        self._familia = familia

    def _documento(self, opcion: QStyleOptionViewItem, texto: str, ancho: float) -> QTextDocument:
        doc = QTextDocument()
        doc.setDefaultFont(opcion.font)
        color = opcion.palette.color(QPalette.ColorRole.Text).name()
        doc.setDefaultStyleSheet(f"body {{ color: {color}; }}")
        doc.setHtml(f'<body><div align="center">{a_html(texto, self._familia)}</div></body>')
        doc.setTextWidth(ancho)
        return doc

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        opcion = QStyleOptionViewItem(option)
        self.initStyleOption(opcion, index)
        texto = opcion.text
        opcion.text = ""
        estilo = opcion.widget.style() if opcion.widget else QApplication.style()
        estilo.drawControl(QStyle.ControlElement.CE_ItemViewItem, opcion, painter, opcion.widget)
        foreground = index.data(Qt.ItemDataRole.ForegroundRole)
        if foreground is not None:
            opcion.palette.setBrush(QPalette.ColorRole.Text, foreground)
        doc = self._documento(opcion, texto, opcion.rect.width())
        painter.save()
        painter.translate(
            QPointF(
                opcion.rect.left(),
                opcion.rect.top() + (opcion.rect.height() - doc.size().height()) / 2,
            )
        )
        contexto = QAbstractTextDocumentLayout.PaintContext()
        contexto.palette = opcion.palette
        doc.documentLayout().draw(painter, contexto)
        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        opcion = QStyleOptionViewItem(option)
        self.initStyleOption(opcion, index)
        doc = self._documento(opcion, opcion.text, max(opcion.rect.width(), 40))
        return QSize(int(doc.idealWidth()) + 8, int(doc.size().height()) + 4)
