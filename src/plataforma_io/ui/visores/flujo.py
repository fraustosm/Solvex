"""Panel del flujo máximo: red con flujo (f/c) y red residual, lado a lado."""

from __future__ import annotations

from fractions import Fraction

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QSplitter, QVBoxLayout, QWidget

from plataforma_io.motor.modelos import Paso, formatear
from plataforma_io.ui.widgets.lienzo_grafo import LienzoGrafo


def _columna(titulo: str, lienzo: LienzoGrafo) -> QWidget:
    contenedor = QWidget()
    disposicion = QVBoxLayout(contenedor)
    disposicion.setContentsMargins(0, 0, 0, 0)
    etiqueta = QLabel(titulo)
    etiqueta.setProperty("rol", "subtitulo")
    disposicion.addWidget(etiqueta)
    disposicion.addWidget(lienzo, 1)
    return contenedor


class PanelFlujo(QWidget):
    """Izquierda: la red con ``flujo/capacidad`` en cada arista. Derecha: la red residual."""

    def __init__(self) -> None:
        super().__init__()
        self._resumen = QLabel()
        self._resumen.setWordWrap(True)
        self._resumen.setProperty("rol", "subtitulo")
        self._red = LienzoGrafo()
        self._residual = LienzoGrafo()
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(_columna("Red con flujo (flujo / capacidad)", self._red))
        divisor.addWidget(_columna("Red residual (capacidad remanente)", self._residual))
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(self._resumen)
        raiz.addWidget(divisor, 1)

    @property
    def red(self) -> LienzoGrafo:
        return self._red

    @property
    def residual(self) -> LienzoGrafo:
        return self._residual

    def mostrar(self, paso: Paso) -> None:
        e = paso.estado
        nodos: tuple[str, ...] = e["nodos"]
        posiciones = dict(zip(nodos, e["posiciones"], strict=True))
        aristas = [(o, d, c) for o, d, c in e["aristas"]]
        flujos: tuple[Fraction, ...] = e["flujos"]
        final = bool(e.get("final"))
        camino: tuple[str, ...] = e["camino"]
        adelante = set(e.get("indices_adelante", ()))
        atras = set(e.get("indices_atras", ()))
        corte = set(e.get("aristas_corte", ())) if final else set()

        estilo: dict[int, str] = {}
        for i, (_, _, c) in enumerate(aristas):
            f = flujos[i]
            if i in corte:
                estilo[i] = "corte"
            elif i in adelante:
                estilo[i] = "camino"
            elif i in atras:
                estilo[i] = "evaluada"
            elif c > 0 and f == c:
                estilo[i] = "saturada"
            elif f > 0:
                estilo[i] = "flujo"
        estado_nodo: dict[str, str] = {}
        if final:
            lado_s = e["corte_s"]
            for v in nodos:
                estado_nodo[v] = "comp1" if v in lado_s else "comp2"
        else:
            for v in camino:
                estado_nodo[v] = "camino"
        marcas = {}
        if e["origen"] is not None:
            marcas[e["origen"]] = "fuente"
        if e["destino"] is not None:
            marcas[e["destino"]] = "sumidero"
        denso = len(aristas) > 24  # en redes densas solo se etiquetan las aristas relevantes
        textos = [
            ""
            if denso and flujos[i] == 0 and i not in adelante | atras | corte
            else f"{formatear(flujos[i])}/{formatear(c)}"
            for i, (_, _, c) in enumerate(aristas)
        ]
        self._red.establecer(
            posiciones,
            aristas,
            True,
            estado_nodo,
            None,
            None,
            marcas,
            textos_arista=textos,
            estado_indice=estilo,
        )

        arcos = [(u, v, c) for u, v, c, _ in e["residual"]]
        estilo_arco = {
            (u, v): (
                "camino"
                if (u, v) in set(e["aristas_camino"])
                else "normal"
                if hacia_adelante
                else "arbol"
            )
            for u, v, _, hacia_adelante in e["residual"]
        }
        camino_arcos = set(e["aristas_camino"])
        textos_residual = (
            [formatear(c) if (u, v) in camino_arcos else "" for u, v, c in arcos]
            if len(arcos) > 30  # red densa: solo se etiquetan los arcos del camino
            else None
        )
        self._residual.establecer(
            posiciones,
            arcos,
            True,
            estado_nodo,
            estilo_arco,
            None,
            marcas,
            textos_arista=textos_residual,
        )

        texto = f"Valor del flujo: {formatear(e['valor_flujo'])}"
        if final:
            lado_s = ", ".join(v for v in nodos if v in e["corte_s"])
            texto += (
                f" (máximo) · Corte mínimo: S* = {{{lado_s}}}"
                f" · capacidad del corte = {formatear(e['capacidad_corte'])}"
            )
        elif camino:
            texto += f" · Camino: {' → '.join(camino)} (δ = {formatear(e['delta'])})"
        self._resumen.setText(texto)
