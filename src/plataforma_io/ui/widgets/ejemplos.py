"""Menú de ejemplos precargados y panel con su enunciado."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QMenu, QPushButton, QWidget

from plataforma_io.motor.biblioteca import Ejemplo
from plataforma_io.ui.notacion_html import a_html


class BotonEjemplos(QPushButton):
    """Botón «Ejemplos» que despliega la lista de ejemplos del método y emite el elegido."""

    elegido = Signal(object)  # Ejemplo

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Ejemplos", parent)
        self.setAccessibleName("Ejemplos precargados")
        self._menu = QMenu(self)
        self._menu.setToolTipsVisible(True)
        self.setMenu(self._menu)

    def establecer(self, ejemplos: Sequence[Ejemplo]) -> None:
        self._menu.clear()
        for ejemplo in ejemplos:
            accion = self._menu.addAction(ejemplo.nombre)
            accion.setToolTip(ejemplo.descripcion)
            accion.triggered.connect(lambda _=False, e=ejemplo: self.elegido.emit(e))
        self.setEnabled(bool(ejemplos))

    @property
    def acciones(self) -> list[str]:
        """Nombres de los ejemplos del menú (para pruebas y accesibilidad)."""
        return [a.text() for a in self._menu.actions()]

    def elegir(self, indice: int) -> None:
        """Equivale a elegir el ejemplo ``indice`` en el menú."""
        self._menu.actions()[indice].trigger()


class PanelEnunciado(QLabel):
    """Enunciado del ejemplo cargado y resultado esperado, con notación tipográfica."""

    def __init__(self, familia: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._familia = familia
        self._texto = ""
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setProperty("rol", "secundario")
        self.hide()

    def mostrar(self, ejemplo: Ejemplo) -> None:
        self._texto = (
            f"Ejemplo: {ejemplo.nombre}. {ejemplo.descripcion}\n"
            f"Resultado esperado: {ejemplo.esperado}"
        )
        self.setText(a_html(self._texto, self._familia))
        self.show()

    def ocultar(self) -> None:
        self._texto = ""
        self.clear()
        self.hide()

    @property
    def texto_plano(self) -> str:
        return self._texto
