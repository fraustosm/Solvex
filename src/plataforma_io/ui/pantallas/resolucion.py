"""Plantilla de resolución (Anexo B, B.7): común a los seis métodos."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.modelos import Solucion
from plataforma_io.ui.exportacion import ExportadorProcedimiento, nombre_archivo
from plataforma_io.ui.notacion_html import a_html
from plataforma_io.ui.visores import Visor, crear_visor
from plataforma_io.ui.widgets.reproductor import ReproductorPasos


class PantallaResolucion(QWidget):
    regresar = Signal()
    editar_datos = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("pantalla")
        self._solucion: Solucion | None = None
        self._familia = ""
        self._texto_explicacion = ""
        self._visores: dict[str, Visor] = {}

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        # Barra superior (56 px)
        barra = QFrame()
        barra.setObjectName("barra")
        barra.setFixedHeight(56)
        fila = QHBoxLayout(barra)
        fila.setContentsMargins(16, 0, 16, 0)
        self._btn_regresar = QPushButton("← Inicio")
        self._btn_regresar.clicked.connect(self.regresar.emit)
        self._btn_editar = QPushButton("Editar datos")
        self._btn_editar.clicked.connect(self.editar_datos.emit)
        self._btn_exportar = QPushButton("Exportar")
        self._btn_exportar.setToolTip("Exportar el procedimiento a PDF o imagen (Ctrl+P)")
        menu = QMenu(self._btn_exportar)
        self._accion_pdf = menu.addAction("PDF del procedimiento completo…")
        self._accion_pdf.triggered.connect(self.exportar_pdf)
        self._accion_png = menu.addAction("Imagen PNG del paso actual…")
        self._accion_png.triggered.connect(self.exportar_imagen_paso)
        self._accion_pngs = menu.addAction("Imágenes PNG de todos los pasos…")
        self._accion_pngs.triggered.connect(self.exportar_imagenes)
        self._btn_exportar.setMenu(menu)
        self._titulo = QLabel()
        self._titulo.setProperty("rol", "titulo")
        fila.addWidget(self._btn_regresar)
        fila.addWidget(self._titulo, 1)
        fila.addWidget(self._btn_exportar)
        fila.addWidget(self._btn_editar)
        raiz.addWidget(barra)

        self._aviso = QLabel()
        self._aviso.setObjectName("aviso")
        self._aviso.setWordWrap(True)
        self._aviso.hide()
        raiz.addWidget(self._aviso)

        # Cuerpo: panel de pasos (izquierda) + visualización y explicación (centro)
        cuerpo = QHBoxLayout()
        cuerpo.setContentsMargins(12, 12, 12, 12)
        cuerpo.setSpacing(12)

        panel_pasos = QFrame()
        panel_pasos.setObjectName("panel")
        panel_pasos.setFixedWidth(250)
        lp = QVBoxLayout(panel_pasos)
        etiqueta_pasos = QLabel("Pasos")
        etiqueta_pasos.setProperty("rol", "secundario")
        self._lista = QListWidget()
        self._lista.currentRowChanged.connect(self._fila_elegida)
        lp.addWidget(etiqueta_pasos)
        lp.addWidget(self._lista, 1)
        cuerpo.addWidget(panel_pasos)

        centro = QVBoxLayout()
        centro.setSpacing(12)
        self._pila = QStackedWidget()
        centro.addWidget(self._pila, 1)

        panel_explicacion = QFrame()
        panel_explicacion.setObjectName("panel")
        panel_explicacion.setFixedHeight(240)
        le = QVBoxLayout(panel_explicacion)
        self._titulo_paso = QLabel()
        self._titulo_paso.setProperty("rol", "subtitulo")
        self._explicacion = QLabel()
        self._explicacion.setTextFormat(Qt.TextFormat.RichText)
        self._explicacion.setWordWrap(True)
        self._explicacion.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self._explicacion.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        # Las explicaciones de Vogel (penalizaciones de cada línea) pueden ser largas: con scroll.
        desplazable = QScrollArea()
        desplazable.setWidgetResizable(True)
        desplazable.setFrameShape(QFrame.Shape.NoFrame)
        desplazable.setStyleSheet(
            "QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }"
        )
        desplazable.setWidget(self._explicacion)
        le.addWidget(self._titulo_paso)
        le.addWidget(desplazable, 1)
        centro.addWidget(panel_explicacion)
        cuerpo.addLayout(centro, 1)
        raiz.addLayout(cuerpo, 1)

        self._reproductor = ReproductorPasos()
        self._reproductor.paso_cambiado.connect(self._mostrar_paso)
        raiz.addWidget(self._reproductor)

        # Atajos: ← y → recorren los pasos; Inicio y Fin saltan al primero y al último.
        for tecla, accion in (
            ("Right", self._reproductor.siguiente),
            ("Left", self._reproductor.anterior),
            ("Home", self._reproductor.ir_al_inicio),
            ("End", self._reproductor.ir_al_final),
            ("Ctrl+P", self.exportar_pdf),
        ):
            atajo = QShortcut(QKeySequence(tecla), self)
            atajo.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            atajo.activated.connect(accion)

    def texto_explicacion(self) -> str:
        """Texto plano (sin formato) de la explicación que se está mostrando."""
        return self._texto_explicacion

    @property
    def reproductor(self) -> ReproductorPasos:
        return self._reproductor

    def cargar(self, titulo: str, familia: str, solucion: Solucion) -> None:
        self._solucion = solucion
        self._familia = familia
        self._titulo.setText(titulo)
        self._aviso.setText(" ".join(solucion.mensajes))
        self._aviso.setVisible(bool(solucion.mensajes))
        visor = self._visores.get(familia)
        if visor is None:
            visor = crear_visor(familia)
            self._visores[familia] = visor
            self._pila.addWidget(visor)
        self._pila.setCurrentWidget(visor)
        self._lista.blockSignals(True)
        self._lista.clear()
        self._lista.addItems([f"{p.indice}. {p.titulo}" for p in solucion.pasos])
        for k, paso in enumerate(solucion.pasos):  # el título completo, al pasar el ratón
            self._lista.item(k).setToolTip(f"{paso.indice}. {paso.titulo}")
        self._lista.blockSignals(False)
        self._reproductor.cargar(len(solucion.pasos))

    # ------------------------------------------------------------------ exportación (RF-07)
    def _exportador(self) -> ExportadorProcedimiento | None:
        if self._solucion is None:
            return None
        self._reproductor.detener()
        return ExportadorProcedimiento(
            self._titulo.text(),
            self._familia,
            self._solucion,
            self._pila.currentWidget(),
            self._reproductor.ir_a,
        )

    def _exportar(self, accion: Callable[[ExportadorProcedimiento], str]) -> None:
        """Ejecuta una exportación con cursor de espera y devuelve la pantalla al paso actual."""
        exportador = self._exportador()
        if exportador is None:
            return
        actual = self._reproductor.indice
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            mensaje = accion(exportador)
        except OSError as exc:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "No se pudo exportar", str(exc))
            return
        finally:
            if QApplication.overrideCursor() is not None:
                QApplication.restoreOverrideCursor()
            self._reproductor.ir_a(actual)
        QMessageBox.information(self, "Exportación terminada", mensaje)

    def exportar_pdf(self) -> None:
        """Pide el archivo y guarda el procedimiento completo en PDF."""
        if self._solucion is None:
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar a PDF",
            f"{nombre_archivo(self._titulo.text())}.pdf",
            "Documento PDF (*.pdf)",
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".pdf"):
            ruta += ".pdf"

        def accion(e: ExportadorProcedimiento) -> str:
            e.exportar_pdf(ruta)
            return (
                f"Se guardó el procedimiento completo ({len(e.solucion.pasos)} pasos) en:\n{ruta}"
            )

        self._exportar(accion)

    def exportar_imagen_paso(self) -> None:
        """Pide el archivo y guarda el paso que se está viendo como imagen PNG."""
        if self._solucion is None:
            return
        indice = self._reproductor.indice
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar el paso actual",
            f"{nombre_archivo(self._titulo.text())}_paso_{indice + 1:02d}.png",
            "Imagen PNG (*.png)",
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".png"):
            ruta += ".png"

        def accion(e: ExportadorProcedimiento) -> str:
            e.exportar_imagen(indice, ruta)
            return f"Se guardó el paso {indice + 1} en:\n{ruta}"

        self._exportar(accion)

    def exportar_imagenes(self) -> None:
        """Pide una carpeta y guarda una imagen PNG por cada paso."""
        if self._solucion is None:
            return
        carpeta = QFileDialog.getExistingDirectory(self, "Carpeta para las imágenes de los pasos")
        if not carpeta:
            return

        def accion(e: ExportadorProcedimiento) -> str:
            escritas = e.exportar_imagenes(carpeta)
            return f"Se guardaron {len(escritas)} imágenes en:\n{carpeta}"

        self._exportar(accion)

    def _fila_elegida(self, fila: int) -> None:
        if fila >= 0:
            self._reproductor.ir_a(fila)

    def _mostrar_paso(self, indice: int) -> None:
        if self._solucion is None:
            return
        paso = self._solucion.pasos[indice]
        self._lista.blockSignals(True)
        self._lista.setCurrentRow(indice)
        self._lista.blockSignals(False)
        self._titulo_paso.setText(f"Paso {paso.indice}: {paso.titulo}")
        self._texto_explicacion = paso.explicacion
        self._explicacion.setText(a_html(paso.explicacion, self._familia))
        visor = self._pila.currentWidget()
        if isinstance(visor, Visor):
            visor.mostrar(paso)
