"""Exportación del procedimiento a PDF o imagen (RF-07).

Reproduce el procedimiento tal como se ve en la pantalla de resolución: para cada paso se captura
el visor (tabla, red o gráfica) y se acompaña de su título y su explicación con la notación
matemática tipográfica. El PDF incluye una portada con los datos y el resultado, un pie con el
número de página y se pagina automáticamente; las imágenes PNG llevan el visor y la explicación
en una sola figura por paso.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

from PySide6.QtCore import QMarginsF, QPoint, QRect, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QTextDocument,
)
from PySide6.QtWidgets import QApplication, QWidget

from plataforma_io.motor.modelos import Paso, Solucion
from plataforma_io.ui.notacion_html import a_html

AZUL = "#1F4E8C"
GRIS = "#52606D"
RESOLUCION_PDF = 150  # puntos por pulgada del PDF
FUENTE = "Arial"


def nombre_archivo(titulo: str) -> str:
    """Nombre de archivo seguro a partir del título (sin espacios ni símbolos)."""
    limpio = "".join(c if c.isalnum() or c in "-_" else "_" for c in titulo)
    return "_".join(parte for parte in limpio.split("_") if parte) or "procedimiento"


class ExportadorProcedimiento:
    """Genera el PDF o las imágenes de una solución a partir del visor que la muestra."""

    def __init__(
        self,
        titulo: str,
        familia: str,
        solucion: Solucion,
        visor: QWidget,
        ir_a_paso: Callable[[int], None],
    ) -> None:
        self.titulo = titulo
        self.familia = familia
        self.solucion = solucion
        self.visor = visor
        self._ir_a_paso = ir_a_paso

    # ------------------------------------------------------------------ captura del visor
    def imagen_visor(self, indice: int, factor: int = 2) -> QImage:
        """Imagen del visor en el paso ``indice``, a ``factor`` veces la resolución de pantalla."""
        self._ir_a_paso(indice)
        QApplication.processEvents()
        if not self.visor.isVisible():  # ventana sin mostrar (por ejemplo, en las pruebas)
            self.visor.resize(1000, 560)
            return self.visor.grab().toImage()
        imagen = QImage(
            self.visor.width() * factor, self.visor.height() * factor, QImage.Format.Format_RGB32
        )
        imagen.fill(Qt.GlobalColor.white)
        pintor = QPainter(imagen)
        pintor.scale(factor, factor)
        self.visor.render(pintor, QPoint())
        pintor.end()
        return imagen

    # ------------------------------------------------------------------ texto
    def _html_paso(self, paso: Paso) -> str:
        return a_html(paso.explicacion, self.familia)

    @staticmethod
    def _documento(
        html: str, ancho: float, punto: float, dispositivo: object | None = None
    ) -> QTextDocument:
        doc = QTextDocument()
        if dispositivo is not None:
            doc.documentLayout().setPaintDevice(dispositivo)  # type: ignore[arg-type]
        doc.setDefaultFont(_fuente(punto))
        doc.setHtml(f'<div style="line-height: 125%;">{html}</div>')
        doc.setTextWidth(ancho)
        return doc

    # ------------------------------------------------------------------ PDF
    def exportar_pdf(self, ruta: str | Path) -> None:
        """Escribe el procedimiento completo en un PDF de tamaño Carta."""
        escritor = QPdfWriter(str(ruta))
        escritor.setPageSize(QPageSize(QPageSize.PageSizeId.Letter))
        escritor.setPageMargins(QMarginsF(18, 16, 18, 20), QPageLayout.Unit.Millimeter)
        escritor.setResolution(RESOLUCION_PDF)
        escritor.setTitle(f"Solvex · {self.titulo}")
        escritor.setCreator("Solvex")
        pintor = QPainter(escritor)
        ancho, alto = escritor.width(), escritor.height()
        alto_util = alto - 70  # se deja sitio al pie de página
        estado = {"y": 0.0, "pagina": 1}

        def pie() -> None:
            pintor.setPen(QColor(GRIS))
            pintor.setFont(_fuente(8))
            pintor.drawText(
                QRect(0, alto - 38, ancho, 30),
                Qt.AlignmentFlag.AlignLeft,
                f"Solvex · {self.titulo}",
            )
            pintor.drawText(
                QRect(0, alto - 38, ancho, 30),
                Qt.AlignmentFlag.AlignRight,
                f"Página {estado['pagina']}",
            )

        def nueva_pagina() -> None:
            pie()
            escritor.newPage()
            estado["pagina"] += 1
            estado["y"] = 0.0

        def dibujar(doc: QTextDocument) -> None:
            """Dibuja el documento a continuación; si no cabe, sigue en la página siguiente."""
            altura, hecho = doc.size().height(), 0.0
            while hecho < altura:
                if alto_util - estado["y"] < 40:
                    nueva_pagina()
                trozo = min(alto_util - estado["y"], altura - hecho)
                pintor.save()
                pintor.translate(0, estado["y"] - hecho)
                zona = QRectF(0, hecho, ancho, trozo)
                pintor.setClipRect(zona)
                doc.drawContents(pintor, zona)
                pintor.restore()
                estado["y"] += trozo
                hecho += trozo
                if hecho < altura:
                    nueva_pagina()

        def documento(html: str, punto: float) -> QTextDocument:
            return self._documento(html, ancho, punto, escritor)

        # ---- portada
        primero, ultimo = self.solucion.pasos[0], self.solucion.pasos[-1]
        avisos = "".join(f"<li>{a_html(m, self.familia)}</li>" for m in self.solucion.mensajes)
        portada = (
            f'<p style="color:{GRIS}; font-size:9pt; font-weight:bold;">SOLVEX</p>'
            f'<h1 style="color:{AZUL};">{a_html(self.titulo)}</h1>'
            f'<p style="color:{GRIS};">Procedimiento paso a paso · {date.today():%d/%m/%Y} · '
            f"{len(self.solucion.pasos)} pasos</p><hr>"
            f'<h3 style="color:{AZUL};">Datos del problema</h3><p>{self._html_paso(primero)}</p>'
            f'<h3 style="color:{AZUL};">Resultado</h3><p>{self._html_paso(ultimo)}</p>'
            + (f'<h3 style="color:{AZUL};">Avisos</h3><ul>{avisos}</ul>' if avisos else "")
        )
        dibujar(documento(portada, 11))
        indice = f'<h3 style="color:{AZUL};">Contenido</h3>' + "".join(
            f"<p style='margin:0;'>{p.indice}. {a_html(p.titulo, self.familia)}</p>"
            for p in self.solucion.pasos
        )
        estado["y"] += 18
        dibujar(documento(indice, 9))

        # ---- un bloque por paso: título, visor y explicación
        for i, paso in enumerate(self.solucion.pasos):
            encabezado = documento(
                f'<h3 style="color:{AZUL};">Paso {paso.indice} de {len(self.solucion.pasos)}: '
                f"{a_html(paso.titulo, self.familia)}</h3>",
                11,
            )
            cuerpo = documento(f"<p>{self._html_paso(paso)}</p>", 10)
            imagen = self.imagen_visor(i)
            escala = min(ancho / imagen.width(), alto_util * 0.5 / imagen.height())
            ancho_img, alto_img = imagen.width() * escala, imagen.height() * escala
            total = encabezado.size().height() + alto_img + cuerpo.size().height() + 30
            if estado["y"] > 0 and alto_util - estado["y"] < total <= alto_util:
                nueva_pagina()  # el bloque entero cabe en una página nueva: no se parte
            estado["y"] += 0 if estado["y"] == 0 else 20
            dibujar(encabezado)
            if alto_util - estado["y"] < alto_img + 20:
                nueva_pagina()
            destino = QRectF((ancho - ancho_img) / 2, estado["y"], ancho_img, alto_img)
            pintor.drawImage(destino, imagen)
            pintor.setPen(QColor("#D5DCE5"))
            pintor.drawRect(destino)
            estado["y"] += alto_img + 12
            dibujar(cuerpo)
        pie()
        pintor.end()

    # ------------------------------------------------------------------ imágenes
    def imagen_paso(self, indice: int, ancho: int = 1600) -> QImage:
        """Figura de un paso: título, visor y explicación sobre fondo blanco."""
        paso = self.solucion.pasos[indice]
        margen = 40
        util = ancho - 2 * margen
        titulo = self._documento(
            f'<h2 style="color:{AZUL};">Paso {paso.indice} de {len(self.solucion.pasos)}: '
            f"{a_html(paso.titulo, self.familia)}</h2>",
            util,
            16,
        )
        texto = self._documento(f"<p>{self._html_paso(paso)}</p>", util, 14)
        visor = self.imagen_visor(indice)
        alto_visor = round(visor.height() * util / visor.width())
        alto = round(margen * 2 + titulo.size().height() + alto_visor + texto.size().height() + 40)
        figura = QImage(ancho, alto, QImage.Format.Format_RGB32)
        figura.fill(Qt.GlobalColor.white)
        pintor = QPainter(figura)
        pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        y = float(margen)
        pintor.save()
        pintor.translate(margen, y)
        titulo.drawContents(pintor)
        pintor.restore()
        y += titulo.size().height() + 10
        pintor.drawImage(QRectF(margen, y, util, alto_visor), visor)
        pintor.setPen(QColor("#D5DCE5"))
        pintor.drawRect(QRectF(margen, y, util, alto_visor))
        y += alto_visor + 20
        pintor.save()
        pintor.translate(margen, y)
        texto.drawContents(pintor)
        pintor.restore()
        pintor.end()
        return figura

    def exportar_imagen(self, indice: int, ruta: str | Path) -> None:
        if not self.imagen_paso(indice).save(str(ruta)):
            raise OSError(f"No se pudo escribir la imagen «{ruta}».")

    def exportar_imagenes(self, carpeta: str | Path) -> list[Path]:
        """Una imagen PNG por paso (``paso_01.png``, …); devuelve las rutas escritas."""
        destino = Path(carpeta)
        destino.mkdir(parents=True, exist_ok=True)
        escritas: list[Path] = []
        for i, paso in enumerate(self.solucion.pasos):
            ruta = destino / f"paso_{paso.indice:02d}.png"
            self.exportar_imagen(i, ruta)
            escritas.append(ruta)
        return escritas


def _fuente(punto: float) -> QFont:
    fuente = QFont(FUENTE)
    fuente.setPointSizeF(punto)
    return fuente
