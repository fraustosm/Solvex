"""Visor de grafos: dibuja la red del paso y una tabla (etiquetas de Dijkstra o matriz de Floyd)."""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from plataforma_io.motor.grafos.base import INFINITO, distancia
from plataforma_io.motor.modelos import Paso, formatear
from plataforma_io.ui.estilos import COLORES
from plataforma_io.ui.visores import Visor
from plataforma_io.ui.visores.flujo import PanelFlujo
from plataforma_io.ui.widgets.lienzo_grafo import LienzoGrafo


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


class VisorGrafo(Visor):
    """Izquierda, la red con nodos y aristas resaltados; derecha, la tabla del método."""

    def __init__(self) -> None:
        super().__init__()
        self._lienzo = LienzoGrafo()
        self._tabla = QTableWidget()
        self._tabla.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tabla.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._tabla.setMinimumWidth(260)
        self._resumen = QLabel()
        self._resumen.setWordWrap(True)
        self._resumen.setProperty("rol", "subtitulo")
        derecha = QWidget()
        disposicion = QVBoxLayout(derecha)
        disposicion.setContentsMargins(0, 0, 0, 0)
        disposicion.addWidget(self._resumen)
        disposicion.addWidget(self._tabla, 1)
        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(self._lienzo)
        divisor.addWidget(derecha)
        divisor.setStretchFactor(0, 5)
        divisor.setStretchFactor(1, 4)
        self._general = divisor
        self._flujo = PanelFlujo()
        self._pila = QStackedWidget()
        self._pila.addWidget(divisor)
        self._pila.addWidget(self._flujo)
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.addWidget(self._pila)

    @property
    def lienzo(self) -> LienzoGrafo:
        return self._lienzo

    @property
    def panel_flujo(self) -> PanelFlujo:
        return self._flujo

    def mostrar(self, paso: Paso) -> None:
        e = paso.estado
        if "flujos" in e:  # flujo máximo: red con flujo y red residual
            self._pila.setCurrentWidget(self._flujo)
            self._flujo.mostrar(paso)
            return
        self._pila.setCurrentWidget(self._general)
        nodos: tuple[str, ...] = e["nodos"]
        posiciones = dict(zip(nodos, e["posiciones"], strict=True))
        aristas = [(o, d, w) for o, d, w in e["aristas"]]
        dirigido: bool = e["dirigido"]
        etiquetas: dict[str, Fraction | None] | None = e["etiquetas"]
        previos: dict[str, str | None] | None = e["previos"]
        permanentes: frozenset[str] = e["permanentes"]
        final = bool(e.get("final"))

        estado_nodo: dict[str, str] = {}
        notas: dict[str, str] = {}
        estado_arista: dict[tuple[str, str], str] = {}
        if etiquetas is not None and previos is not None:
            for v in nodos:
                if (
                    etiquetas[v] is not None
                ):  # sin etiqueta (∞) no se escribe nada: ya está en la tabla
                    notas[v] = f"d = {distancia(etiquetas[v])}"
                if v in permanentes:
                    estado_nodo[v] = "permanente"
                elif etiquetas[v] is not None:
                    estado_nodo[v] = "provisional"
                if previos[v] is not None:
                    estado_arista[(str(previos[v]), v)] = "arbol"
        elif e["matriz"] is not None and e["k"] is not None:
            estado_nodo[nodos[e["k"]]] = "actual"
        if e["actual"] is not None and not final and etiquetas is not None:
            estado_nodo[e["actual"]] = "actual"
        arbol = "lista_aristas" in e or "nodos_arbol" in e
        if "lista_aristas" in e:  # Kruskal: componentes en colores y aristas según su estado
            for i, comp in enumerate(c for c in e["componentes"] if len(c) > 1):
                for v in comp:
                    estado_nodo[v] = f"comp{i % 6}"
        if "nodos_arbol" in e:  # Prim: nodos del árbol en verde
            for v in e["nodos_arbol"]:
                estado_nodo[v] = "permanente"
            if e["actual"] is not None:
                estado_nodo[e["actual"]] = "actual"
        if arbol:
            for arista in e.get("aristas_descartadas", ()):
                estado_arista[arista] = "descartada"
            for arista in e["aristas_arbol"]:
                estado_arista[arista] = "camino"
        for arista in e["aristas_evaluadas"]:
            if not (arbol and "nodos_arbol" in e and arista in estado_arista):
                estado_arista[arista] = "evaluada"
        for arista in e["aristas_camino"]:
            estado_arista[arista] = "camino"
        for v in e["camino"]:
            estado_nodo[v] = "camino"

        marcas: dict[str, str] = {}
        if e["origen"] is not None:
            marcas[e["origen"]] = "origen"
        if e["destino"] is not None:
            marcas[e["destino"]] = "origen / destino" if e["destino"] == e["origen"] else "destino"
        self._lienzo.establecer(
            posiciones, aristas, dirigido, estado_nodo, estado_arista, notas, marcas
        )

        self._resumen.setVisible(arbol)
        if arbol:
            n_arbol = len(e["aristas_arbol"])
            self._resumen.setText(
                f"Peso acumulado: {formatear(e['peso_acumulado'])} · Aristas en el árbol: "
                f"{n_arbol} de {len(nodos) - 1}"
            )
        if "lista_aristas" in e:
            self._tabla_kruskal(e["lista_aristas"], set(e["aristas_evaluadas"]))
        elif "nodos_arbol" in e:
            self._tabla_prim(e.get("candidatas", ()), e.get("elegida"))
        elif e["matriz"] is not None:
            self._tabla_matriz(nodos, e["matriz"], e["k"], set(e["cambios"]), e["camino"])
        elif etiquetas is not None and previos is not None:
            self._tabla_etiquetas(nodos, etiquetas, previos, permanentes, e["actual"], final)

    # ------------------------------------------------------------------ tablas
    def _tabla_kruskal(
        self,
        lista: tuple[tuple[str, str, Fraction, str], ...],
        actuales: set[tuple[str, str]],
    ) -> None:
        t = self._tabla
        t.clear()
        t.setRowCount(len(lista))
        t.setColumnCount(4)
        t.setHorizontalHeaderLabels(["#", "Arista", "Peso", "Estado"])
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        t.horizontalHeader().setStretchLastSection(True)
        t.verticalHeader().setVisible(False)
        for i, (u, v, w, estado) in enumerate(lista):
            if (u, v) in actuales and estado != "pendiente":
                fondo = COLORES["pivote_elemento"]
            elif estado == "aceptada":
                fondo = COLORES["asignada"]
            elif estado == "descartada":
                fondo = COLORES["agotada"]
            else:
                fondo = None
            color = COLORES["descartado"] if estado == "descartada" else None
            for c, texto in enumerate((str(i + 1), f"{u}-{v}", formatear(w), estado)):
                t.setItem(i, c, _item(texto, fondo=fondo, color=color, negrita=c == 1))

    def _tabla_prim(
        self,
        candidatas: tuple[tuple[str, str, Fraction], ...],
        elegida: tuple[str, str] | None,
    ) -> None:
        t = self._tabla
        t.clear()
        t.setRowCount(len(candidatas))
        t.setColumnCount(3)
        t.setHorizontalHeaderLabels(["Candidata", "Peso", "Elegida"])
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        t.horizontalHeader().setStretchLastSection(True)
        t.verticalHeader().setVisible(False)
        for i, (u, v, w) in enumerate(candidatas):
            es = (u, v) == elegida
            fondo = COLORES["pivote_elemento"] if es else None
            for c, texto in enumerate((f"{u}-{v}", formatear(w), "✔" if es else "")):
                t.setItem(i, c, _item(texto, fondo=fondo, negrita=es))

    def _tabla_etiquetas(
        self,
        nodos: tuple[str, ...],
        etiquetas: dict[str, Fraction | None],
        previos: dict[str, str | None],
        permanentes: frozenset[str],
        actual: str | None,
        final: bool,
    ) -> None:
        t = self._tabla
        t.clear()
        t.setRowCount(len(nodos))
        t.setColumnCount(4)
        t.setHorizontalHeaderLabels(["Nodo", "d(v)", "p(v)", "Estado"])
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        t.horizontalHeader().setStretchLastSection(True)
        t.verticalHeader().setVisible(False)
        for i, v in enumerate(nodos):
            if v in permanentes:
                fondo, texto = COLORES["asignada"], "permanente"
            elif etiquetas[v] is not None:
                fondo, texto = COLORES["pivote_fila"], "provisional"
            else:
                fondo, texto = None, "sin etiqueta"
            if v == actual and not final:
                fondo = COLORES["pivote_elemento"]
            previo = previos[v] if previos[v] is not None else "—"
            t.setItem(i, 0, _item(v, fondo=fondo, negrita=True))
            t.setItem(i, 1, _item(distancia(etiquetas[v]), fondo=fondo))
            t.setItem(i, 2, _item(str(previo), fondo=fondo))
            t.setItem(i, 3, _item(texto, fondo=fondo))

    def _tabla_matriz(
        self,
        nodos: tuple[str, ...],
        matriz: tuple[tuple[Any, ...], ...],
        k: int | None,
        cambios: set[tuple[int, int]],
        camino: tuple[str, ...],
    ) -> None:
        t = self._tabla
        n = len(nodos)
        t.clear()
        t.setRowCount(n)
        t.setColumnCount(n)
        t.setHorizontalHeaderLabels(list(nodos))
        t.setVerticalHeaderLabels(list(nodos))
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t.verticalHeader().setVisible(True)
        for i in range(n):
            for j in range(n):
                valor = matriz[i][j]
                if (i, j) in cambios:
                    fondo = COLORES["pivote_elemento"]
                elif k is not None and (i == k or j == k):
                    fondo = COLORES["pivote_fila"]
                elif i == j:
                    fondo = COLORES["agotada"]
                else:
                    fondo = None
                color = COLORES["descartado"] if valor is None else None
                t.setItem(
                    i,
                    j,
                    _item(
                        INFINITO if valor is None else distancia(valor),
                        fondo=fondo,
                        color=color,
                        negrita=(i, j) in cambios,
                    ),
                )
