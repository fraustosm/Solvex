"""Dibujo de grafos (``LienzoGrafo``) y editor interactivo (``EditorGrafo``, RF-21)."""

from __future__ import annotations

import math
from fractions import Fraction

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QKeyEvent, QMouseEvent, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QInputDialog, QWidget

from plataforma_io.motor.grafos.modelo import ALTO_ESCENA, ANCHO_ESCENA, Posicion
from plataforma_io.motor.modelos import formatear
from plataforma_io.ui.entrada import interpretar_numero
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.grafo_editable import GrafoEditable

MARGEN = 30
RADIO = 20.0

# Estado de un nodo → (relleno, borde)
COLOR_NODO = {
    "normal": ("#FFFFFF", COLORES["primario"]),
    "provisional": (COLORES["pivote_fila"], COLORES["primario"]),
    "permanente": (COLORES["asignada"], COLORES["exito"]),
    "actual": (COLORES["pivote_elemento"], COLORES["advertencia_texto"]),
    "camino": (COLORES["asignada"], COLORES["exito"]),
    "seleccionado": (COLORES["pivote_elemento"], COLORES["advertencia_texto"]),
    # componentes conexas (Kruskal): un tono por componente
    "comp0": ("#D5EBD9", COLORES["exito"]),
    "comp1": ("#DCE9F8", COLORES["primario"]),
    "comp2": ("#FBE3E0", COLORES["error"]),
    "comp3": ("#E8DDF5", "#6B4BA3"),
    "comp4": ("#FFF1CC", COLORES["advertencia_texto"]),
    "comp5": ("#D9F0F2", "#1F7A8C"),
}
# Estado de una arista → (color, grosor, estilo)
ESTILO_ARISTA = {
    "normal": (COLORES["texto_secundario"], 1.8, Qt.PenStyle.SolidLine),
    "arbol": (COLORES["primario"], 2.6, Qt.PenStyle.SolidLine),
    "evaluada": (COLORES["pivote_elemento"], 3.2, Qt.PenStyle.DashLine),
    "camino": (COLORES["exito"], 4.2, Qt.PenStyle.SolidLine),
    "descartada": (COLORES["error"], 1.6, Qt.PenStyle.DotLine),
    "flujo": (COLORES["primario"], 3.0, Qt.PenStyle.SolidLine),  # arista con flujo
    "saturada": (COLORES["error"], 3.0, Qt.PenStyle.SolidLine),  # flujo igual a la capacidad
    "corte": (COLORES["error"], 3.6, Qt.PenStyle.DashLine),  # arista del corte mínimo
}


class LienzoGrafo(QWidget):
    """Dibuja un grafo en la escena de 1000 × 600 ajustada al tamaño del widget."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(320, 240)
        self._nodos: dict[str, Posicion] = {}
        self._aristas: list[tuple[str, str, Fraction]] = []
        self._dirigido = False
        self._estado_nodo: dict[str, str] = {}
        self._estado_arista: dict[tuple[str, str], str] = {}
        self._notas: dict[str, str] = {}
        self._marcas: dict[str, str] = {}
        self._textos_arista: list[str] | None = None
        self._estado_indice: dict[int, str] = {}

    def establecer(
        self,
        nodos: dict[str, Posicion],
        aristas: list[tuple[str, str, Fraction]],
        dirigido: bool,
        estado_nodo: dict[str, str] | None = None,
        estado_arista: dict[tuple[str, str], str] | None = None,
        notas: dict[str, str] | None = None,
        marcas: dict[str, str] | None = None,
        textos_arista: list[str] | None = None,
        estado_indice: dict[int, str] | None = None,
    ) -> None:
        """Dibuja el grafo. ``textos_arista`` reemplaza el peso como etiqueta de cada arista y
        ``estado_indice`` da el estilo por posición de la arista (tiene prioridad sobre
        ``estado_arista``, que se indexa por ``(origen, destino)``)."""
        self._nodos, self._aristas, self._dirigido = nodos, aristas, dirigido
        self._textos_arista = textos_arista
        self._estado_indice = estado_indice or {}
        self._estado_nodo = estado_nodo or {}
        self._estado_arista = estado_arista or {}
        self._notas = notas or {}
        self._marcas = marcas or {}
        self.update()

    # ------------------------------------------------------------------ geometría
    def _escala(self) -> tuple[float, float, float]:
        ancho = max(self.width() - 2 * MARGEN, 10)
        alto = max(self.height() - 2 * MARGEN, 10)
        escala = min(ancho / ANCHO_ESCENA, alto / ALTO_ESCENA)
        ox = (self.width() - ANCHO_ESCENA * escala) / 2
        oy = (self.height() - ALTO_ESCENA * escala) / 2
        return escala, ox, oy

    def a_pantalla(self, pos: Posicion) -> QPointF:
        escala, ox, oy = self._escala()
        return QPointF(ox + pos[0] * escala, oy + pos[1] * escala)

    def a_escena(self, punto: QPointF) -> Posicion:
        escala, ox, oy = self._escala()
        return ((punto.x() - ox) / escala, (punto.y() - oy) / escala)

    def _radio(self) -> float:
        """Radio de los nodos: 20 px en la escala completa y proporcional si el lienzo se reduce."""
        base = RADIO if len(self._nodos) <= 15 else RADIO * 0.85
        escala = self._escala()[0]
        return max(10.0, min(base, 26.0 * escala))

    def nodo_en(self, punto: QPointF) -> str | None:
        radio = self._radio() + 4
        for nombre in reversed(list(self._nodos)):
            c = self.a_pantalla(self._nodos[nombre])
            if math.hypot(c.x() - punto.x(), c.y() - punto.y()) <= radio:
                return nombre
        return None

    def arista_en(self, punto: QPointF) -> int | None:
        mejor: tuple[float, int] | None = None
        for i, (o, d, _) in enumerate(self._aristas):
            if o not in self._nodos or d not in self._nodos:
                continue
            a, b = self.a_pantalla(self._nodos[o]), self.a_pantalla(self._nodos[d])
            dist = _distancia_a_segmento(punto, a, b)
            if dist <= 8 and (mejor is None or dist < mejor[0]):
                mejor = (dist, i)
        return None if mejor is None else mejor[1]

    def _tiene_inversa(self, o: str, d: str) -> bool:
        return self._dirigido and any((o2, d2) == (d, o) for o2, d2, _ in self._aristas)

    def _extremos(self, o: str, d: str) -> tuple[QPointF, QPointF]:
        """Puntos donde la arista toca los círculos; se desplaza si existe la arista inversa."""
        a, b = self.a_pantalla(self._nodos[o]), self.a_pantalla(self._nodos[d])
        dx, dy = b.x() - a.x(), b.y() - a.y()
        largo = math.hypot(dx, dy) or 1.0
        ux, uy = dx / largo, dy / largo
        desplazamiento = 9.0 if self._tiene_inversa(o, d) else 0.0
        nx, ny = -uy * desplazamiento, ux * desplazamiento
        r = self._radio()
        return (
            QPointF(a.x() + ux * r + nx, a.y() + uy * r + ny),
            QPointF(b.x() - ux * r + nx, b.y() - uy * r + ny),
        )

    def _estilo_arista(self, o: str, d: str, indice: int | None = None) -> str:
        if indice is not None and indice in self._estado_indice:
            return self._estado_indice[indice]
        estilo = self._estado_arista.get((o, d))
        if estilo is None and not self._dirigido:
            estilo = self._estado_arista.get((d, o))
        return estilo or "normal"

    # ------------------------------------------------------------------ dibujo
    def paintEvent(self, _evento: object) -> None:  # noqa: N802 (nombre de Qt)
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.fillRect(self.rect(), QColor(COLORES["superficie"]))
        fuente = QFont(self.font())
        fuente.setPointSizeF(10)
        pintor.setFont(fuente)
        if not self._nodos:
            pintor.setPen(QPen(QColor(COLORES["texto_secundario"])))
            pintor.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "Sin nodos. Use la herramienta «Nodo»."
            )
            return
        # aristas: las normales primero para que las resaltadas queden encima
        orden = sorted(range(len(self._aristas)), key=lambda i: self._prioridad(i))
        for i in orden:
            self._dibujar_arista(pintor, i)
        for nombre, pos in self._nodos.items():
            self._dibujar_nodo(pintor, nombre, self.a_pantalla(pos))

    def _prioridad(self, i: int) -> int:
        o, d, _ = self._aristas[i]
        orden = (
            "normal",
            "descartada",
            "arbol",
            "flujo",
            "saturada",
            "corte",
            "camino",
            "evaluada",
        )
        return orden.index(self._estilo_arista(o, d, i))

    def _dibujar_arista(self, pintor: QPainter, indice: int) -> None:
        o, d, peso = self._aristas[indice]
        if o not in self._nodos or d not in self._nodos:
            return
        color, grosor, trazo = ESTILO_ARISTA[self._estilo_arista(o, d, indice)]
        pintor.setPen(QPen(QColor(color), grosor, trazo))
        a, b = self._extremos(o, d)
        pintor.drawLine(a, b)
        if self._dirigido:
            pintor.setPen(QPen(QColor(color), 1.0))
            pintor.setBrush(QBrush(QColor(color)))
            pintor.drawPolygon(_punta_flecha(a, b))
        centro = QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
        texto = self._textos_arista[indice] if self._textos_arista else formatear(peso)
        if not texto:  # etiqueta omitida a propósito (redes densas)
            return
        ancho = 9.0 * len(texto) + 10
        caja = QRectF(centro.x() - ancho / 2, centro.y() - 10, ancho, 20)
        pintor.setPen(QPen(QColor(COLORES["borde"]), 1))
        pintor.setBrush(QBrush(QColor("white")))
        pintor.drawRoundedRect(caja, 6, 6)
        pintor.setPen(QPen(QColor(COLORES["texto"])))
        pintor.drawText(caja, Qt.AlignmentFlag.AlignCenter, texto)
        pintor.setBrush(Qt.BrushStyle.NoBrush)

    def _dibujar_nodo(self, pintor: QPainter, nombre: str, c: QPointF) -> None:
        relleno, borde = COLOR_NODO[self._estado_nodo.get(nombre, "normal")]
        r = self._radio()
        marca = self._marcas.get(nombre)
        pintor.setPen(QPen(QColor(borde), 4.0 if marca else 2.0))
        pintor.setBrush(QBrush(QColor(relleno)))
        pintor.drawEllipse(c, r, r)
        pintor.setPen(QPen(QColor(COLORES["texto"])))
        negrita = QFont(self.font())
        negrita.setBold(True)
        negrita.setPointSizeF(10 if r >= 16 else 8)
        pintor.setFont(negrita)
        pintor.drawText(
            QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), Qt.AlignmentFlag.AlignCenter, nombre
        )
        pequena = QFont(self.font())
        pequena.setPointSizeF(9 if r >= 16 else 8)
        pintor.setFont(pequena)
        if nombre in self._notas:
            pintor.drawText(
                QRectF(c.x() - 50, c.y() + r + 1, 100, 16),
                Qt.AlignmentFlag.AlignCenter,
                self._notas[nombre],
            )
        if marca:
            pintor.setPen(QPen(QColor(COLORES["primario"])))
            pintor.drawText(
                QRectF(c.x() - 50, c.y() - r - 18, 100, 16), Qt.AlignmentFlag.AlignCenter, marca
            )


def _distancia_a_segmento(p: QPointF, a: QPointF, b: QPointF) -> float:
    dx, dy = b.x() - a.x(), b.y() - a.y()
    largo2 = dx * dx + dy * dy
    t = (
        0.0
        if largo2 == 0
        else max(0.0, min(1.0, ((p.x() - a.x()) * dx + (p.y() - a.y()) * dy) / largo2))
    )
    return math.hypot(p.x() - (a.x() + t * dx), p.y() - (a.y() + t * dy))


def _punta_flecha(a: QPointF, b: QPointF) -> QPolygonF:
    ang = math.atan2(b.y() - a.y(), b.x() - a.x())
    largo, abertura = 12.0, math.radians(26)
    p1 = QPointF(b.x() - largo * math.cos(ang - abertura), b.y() - largo * math.sin(ang - abertura))
    p2 = QPointF(b.x() - largo * math.cos(ang + abertura), b.y() - largo * math.sin(ang + abertura))
    return QPolygonF([b, p1, p2])


class EditorGrafo(LienzoGrafo):
    """Editor: ``mover``, ``nodo``, ``arista`` y ``eliminar``; doble clic renombra o edita pesos."""

    modificado = Signal()
    mensaje = Signal(str)
    HERRAMIENTAS = ("mover", "nodo", "arista", "eliminar")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.modelo = GrafoEditable()
        self.herramienta = "mover"
        self.texto_peso = "Peso"  # «Capacidad» en el flujo máximo
        self._arrastrando: str | None = None
        self._pendiente: str | None = None  # origen de una arista en construcción
        self._presionado: str | None = None
        self._cursor_pos: QPointF | None = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.refrescar(emitir=False)

    # ------------------------------------------------------------------ API
    def establecer_herramienta(self, herramienta: str) -> None:
        if herramienta not in self.HERRAMIENTAS:
            raise ValueError(herramienta)
        self.herramienta = herramienta
        self._pendiente = None
        self.refrescar(emitir=False)
        ayudas = {
            "mover": "Arrastre un nodo para moverlo. Doble clic: renombrar nodo o editar peso.",
            "nodo": "Haga clic en un espacio vacío para crear un nodo.",
            "arista": "Haga clic en el nodo de origen y luego en el de destino (o arrastre).",
            "eliminar": "Haga clic en un nodo o una arista para eliminarlo.",
        }
        self.mensaje.emit(ayudas[herramienta])

    def cargar(self, modelo: GrafoEditable) -> None:
        self.modelo = modelo
        self._pendiente = None
        self.refrescar()

    def refrescar(self, emitir: bool = True) -> None:
        estado = {self._pendiente: "seleccionado"} if self._pendiente else {}
        self.establecer(self.modelo.nodos, self.modelo.aristas, self.modelo.dirigido, estado)
        if emitir:
            self.modificado.emit()

    def agregar_nodo_en(self, x: float, y: float) -> str | None:
        try:
            nombre = self.modelo.agregar_nodo(x, y)
        except ValueError as exc:
            self.mensaje.emit(str(exc))
            return None
        self.refrescar()
        return nombre

    def conectar(self, a: str, b: str) -> bool:
        """Crea la arista ``a → b`` pidiendo su peso; devuelve ``True`` si se creó o se editó."""
        previo = self.modelo.buscar_arista(a, b)
        actual = self.modelo.aristas[previo][2] if previo is not None else Fraction(1)
        peso = self.pedir_peso(actual)
        if peso is None:
            return False
        try:
            self.modelo.agregar_arista(a, b, peso)
        except ValueError as exc:
            self.mensaje.emit(str(exc))
            return False
        self.refrescar()
        return True

    # ------------------------------------------------------------------ cuadros de diálogo
    def pedir_peso(self, actual: Fraction) -> Fraction | None:
        texto, aceptado = QInputDialog.getText(
            self,
            f"{self.texto_peso} de la arista",
            f"{self.texto_peso} (entero, decimal o fracción):",
            text=formatear(actual),
        )
        if not aceptado:
            return None
        try:
            return interpretar_numero(texto)
        except ValueError:
            self.mensaje.emit(f"{self.texto_peso} debe ser un número (por ejemplo 5, 2.5 o 5/2).")
            return None

    def pedir_nombre(self, actual: str) -> str | None:
        texto, aceptado = QInputDialog.getText(
            self, "Nombre del nodo", "Nuevo nombre (hasta 8 caracteres):", text=actual
        )
        return texto if aceptado else None

    # ------------------------------------------------------------------ ratón
    def mousePressEvent(self, evento: QMouseEvent) -> None:  # noqa: N802
        self.setFocus()
        punto = evento.position()
        nodo = self.nodo_en(punto)
        h = self.herramienta
        self._presionado = nodo
        if h == "mover" and nodo:
            self._arrastrando = nodo
        elif h == "nodo" and nodo is None:
            self.agregar_nodo_en(*self.a_escena(punto))
        elif h == "arista":
            if nodo is None or nodo == self._pendiente:
                self._pendiente = None
            elif self._pendiente is None:
                self._pendiente = nodo
            else:
                origen, self._pendiente = self._pendiente, None
                self.conectar(origen, nodo)
            self.refrescar(emitir=False)
        elif h == "eliminar":
            if nodo:
                self.modelo.eliminar_nodo(nodo)
                self.refrescar()
            else:
                i = self.arista_en(punto)
                if i is not None:
                    self.modelo.eliminar_arista(i)
                    self.refrescar()

    def mouseMoveEvent(self, evento: QMouseEvent) -> None:  # noqa: N802
        self._cursor_pos = evento.position()
        if self._arrastrando:
            self.modelo.mover_nodo(self._arrastrando, *self.a_escena(evento.position()))
            self.refrescar(emitir=False)
        elif self._pendiente:
            self.update()

    def mouseReleaseEvent(self, evento: QMouseEvent) -> None:  # noqa: N802
        if self._arrastrando:
            self._arrastrando = None
            self.modificado.emit()
        elif (
            self.herramienta == "arista" and self._pendiente and self._presionado == self._pendiente
        ):
            destino = self.nodo_en(evento.position())
            if destino and destino != self._pendiente:  # arrastre de un nodo a otro
                origen, self._pendiente = self._pendiente, None
                self.conectar(origen, destino)
                self.refrescar(emitir=False)
        self._presionado = None

    def mouseDoubleClickEvent(self, evento: QMouseEvent) -> None:  # noqa: N802
        punto = evento.position()
        nodo = self.nodo_en(punto)
        if nodo:
            nuevo = self.pedir_nombre(nodo)
            if nuevo is not None:
                try:
                    self.modelo.renombrar_nodo(nodo, nuevo)
                except ValueError as exc:
                    self.mensaje.emit(str(exc))
                else:
                    self.refrescar()
            return
        i = self.arista_en(punto)
        if i is not None:
            peso = self.pedir_peso(self.modelo.aristas[i][2])
            if peso is not None:
                self.modelo.cambiar_peso(i, peso)
                self.refrescar()
            return
        self.agregar_nodo_en(*self.a_escena(punto))

    def keyPressEvent(self, evento: QKeyEvent) -> None:  # noqa: N802
        if evento.key() == Qt.Key.Key_Escape and self._pendiente:
            self._pendiente = None
            self.refrescar(emitir=False)
        else:
            super().keyPressEvent(evento)

    def paintEvent(self, evento: object) -> None:  # noqa: N802
        super().paintEvent(evento)
        if (
            self._pendiente
            and self._cursor_pos is not None
            and self._pendiente in self.modelo.nodos
        ):
            pintor = QPainter(self)
            pintor.setPen(QPen(QColor(COLORES["primario"]), 2, Qt.PenStyle.DashLine))
            pintor.drawLine(self.a_pantalla(self.modelo.nodos[self._pendiente]), self._cursor_pos)
