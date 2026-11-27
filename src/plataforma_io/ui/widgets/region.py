"""Gráfica de la región factible de un problema de dos variables (RF-16)."""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from plataforma_io.ui.estilos import COLORES

MARGEN = 38


class WidgetRegion(QWidget):
    """Dibuja restricciones, región factible, recorrido del Simplex y recta del objetivo."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(280, 260)
        self._region: dict[str, Any] | None = None
        self._recorrido: tuple[tuple[Fraction, ...], ...] = ()
        self._punto: tuple[Fraction, ...] = ()
        self._objetivo: tuple[Fraction, ...] = ()
        self._z = Fraction(0)
        self._optimo = False

    def establecer(
        self,
        region: dict[str, Any] | None,
        recorrido: tuple[tuple[Fraction, ...], ...],
        punto: tuple[Fraction, ...],
        objetivo: tuple[Fraction, ...],
        z: Fraction,
        optimo: bool,
    ) -> None:
        self._region, self._recorrido, self._punto = region, recorrido, punto
        self._objetivo, self._z, self._optimo = objetivo, z, optimo
        self.update()

    # ------------------------------------------------------------------ geometría
    def _limites(self) -> tuple[float, float]:
        xs = [1.0]
        ys = [1.0]
        if self._region:
            for x, y in self._region["vertices"]:
                xs.append(float(x))
                ys.append(float(y))
        for x, y in self._recorrido:
            xs.append(float(x))
            ys.append(float(y))
        return max(xs) * 1.12, max(ys) * 1.12

    def paintEvent(self, _evento: object) -> None:  # noqa: N802 (nombre de Qt)
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.fillRect(self.rect(), QColor(COLORES["superficie"]))
        if not self._region:
            return
        xmax, ymax = self._limites()
        ancho = max(self.width() - 2 * MARGEN, 10)
        alto = max(self.height() - 2 * MARGEN, 10)
        sx, sy = ancho / xmax, alto / ymax

        def px(x: float, y: float) -> QPointF:
            return QPointF(MARGEN + x * sx, self.height() - MARGEN - y * sy)

        # Ejes y graduación
        pintor.setPen(QPen(QColor(COLORES["texto_secundario"]), 1.2))
        pintor.drawLine(px(0, 0), px(xmax, 0))
        pintor.drawLine(px(0, 0), px(0, ymax))
        fuente = QFont(self.font())
        fuente.setPointSizeF(8.5)
        pintor.setFont(fuente)
        for valor, horizontal in ((xmax, True), (ymax, False)):
            paso = self._paso(valor)
            k = 0.0
            while k <= valor:
                p = px(k, 0) if horizontal else px(0, k)
                if horizontal:
                    pintor.drawLine(QPointF(p.x(), p.y()), QPointF(p.x(), p.y() + 4))
                    pintor.drawText(
                        QRectF(p.x() - 20, p.y() + 5, 40, 14),
                        Qt.AlignmentFlag.AlignCenter,
                        f"{k:g}",
                    )
                else:
                    pintor.drawLine(QPointF(p.x(), p.y()), QPointF(p.x() - 4, p.y()))
                    pintor.drawText(
                        QRectF(p.x() - 36, p.y() - 7, 30, 14), Qt.AlignmentFlag.AlignRight, f"{k:g}"
                    )
                k += paso
        pintor.drawText(px(xmax, 0) + QPointF(-14, 28), "x₁")
        pintor.drawText(px(0, ymax) + QPointF(8, 4), "x₂")

        # Región factible
        vertices = self._region["vertices"]
        if len(vertices) >= 3:
            poligono = QPolygonF([px(float(x), float(y)) for x, y in vertices])
            relleno = QColor(COLORES["exito"])
            relleno.setAlpha(60)
            pintor.setPen(QPen(QColor(COLORES["exito"]), 1.5))
            pintor.setBrush(QBrush(relleno))
            pintor.drawPolygon(poligono)
        elif vertices:
            # Región degenerada (por ejemplo, con una igualdad): un segmento o un punto.
            pintor.setPen(QPen(QColor(COLORES["exito"]), 4.5))
            extremos = [px(float(x), float(y)) for x, y in vertices]
            if len(extremos) == 2:
                pintor.drawLine(extremos[0], extremos[1])
            else:
                pintor.drawPoint(extremos[0])
        pintor.setBrush(Qt.BrushStyle.NoBrush)

        # Rectas de las restricciones
        pintor.setPen(QPen(QColor(COLORES["primario"]), 1.6))
        for k, (a, b, _rel, c) in enumerate(self._region["rectas"], start=1):
            extremos = self._segmento(float(a), float(b), float(c), xmax, ymax)
            if extremos is None:
                continue
            (x1, y1), (x2, y2) = extremos
            pintor.drawLine(px(x1, y1), px(x2, y2))
            ancla = px(x2, y2)
            pintor.drawText(ancla + QPointF(-14 if x2 >= xmax * 0.95 else 4, -4), f"({k})")

        # Recta del objetivo por la solución actual
        if len(self._objetivo) == 2 and any(c != 0 for c in self._objetivo):
            a, b = float(self._objetivo[0]), float(self._objetivo[1])
            extremos = self._segmento(a, b, float(self._z), xmax, ymax)
            if extremos is not None:
                pintor.setPen(QPen(QColor(COLORES["pivote_elemento"]), 1.8, Qt.PenStyle.DashLine))
                pintor.drawLine(px(*extremos[0]), px(*extremos[1]))

        # Recorrido del Simplex y solución actual
        if len(self._recorrido) > 1:
            pintor.setPen(QPen(QColor(COLORES["primario"]), 2.2))
            for u, v in zip(self._recorrido, self._recorrido[1:], strict=False):
                pintor.drawLine(px(float(u[0]), float(u[1])), px(float(v[0]), float(v[1])))
        pintor.setPen(Qt.PenStyle.NoPen)
        for u in self._recorrido:
            pintor.setBrush(QBrush(QColor(COLORES["primario"])))
            pintor.drawEllipse(px(float(u[0]), float(u[1])), 4, 4)
        if len(self._punto) == 2:
            color = COLORES["exito"] if self._optimo else COLORES["pivote_elemento"]
            pintor.setBrush(QBrush(QColor(color)))
            pintor.setPen(QPen(QColor("white"), 1.5))
            punto = px(float(self._punto[0]), float(self._punto[1]))
            pintor.drawEllipse(punto, 7, 7)
            pintor.setPen(QPen(QColor(COLORES["texto"])))
            pintor.drawText(
                punto + QPointF(9, -9),
                f"({self._fmt(self._punto[0])}, {self._fmt(self._punto[1])})",
            )
        if not self._region.get("acotada", True):
            pintor.setPen(QPen(QColor(COLORES["advertencia_texto"])))
            pintor.drawText(QPointF(MARGEN, 16), "Región no acotada (se muestra recortada)")

    @staticmethod
    def _fmt(valor: Fraction) -> str:
        return str(valor) if valor.denominator == 1 else f"{float(valor):.3g}"

    @staticmethod
    def _paso(maximo: float) -> float:
        for candidato in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500, 1000):
            if maximo / candidato <= 8:
                return float(candidato)
        return maximo / 8

    @staticmethod
    def _segmento(
        a: float, b: float, c: float, xmax: float, ymax: float
    ) -> tuple[tuple[float, float], tuple[float, float]] | None:
        """Recorte de la recta ``a·x + b·y = c`` con el rectángulo [0, xmax] × [0, ymax]."""
        puntos: list[tuple[float, float]] = []
        if b != 0:
            for x in (0.0, xmax):
                y = (c - a * x) / b
                if -1e-9 <= y <= ymax + 1e-9:
                    puntos.append((x, min(max(y, 0.0), ymax)))
        if a != 0:
            for y in (0.0, ymax):
                x = (c - b * y) / a
                if -1e-9 <= x <= xmax + 1e-9:
                    puntos.append((min(max(x, 0.0), xmax), y))
        unicos = list(dict.fromkeys((round(x, 9), round(y, 9)) for x, y in puntos))
        return (unicos[0], unicos[-1]) if len(unicos) >= 2 else None
