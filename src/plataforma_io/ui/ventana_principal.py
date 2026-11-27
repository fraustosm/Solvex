"""Ventana principal: inicio, captura de datos y resolución paso a paso."""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QMessageBox, QStackedWidget

from plataforma_io import NOMBRE_APP, SUBTITULO_APP
from plataforma_io.motor.base import ProblemaInvalido
from plataforma_io.motor.registro import FAMILIA_GRAFOS, FAMILIA_LINEAL, FAMILIA_TRANSPORTE, METODOS
from plataforma_io.ui.pantallas.captura_grafo import PantallaCapturaGrafo
from plataforma_io.ui.pantallas.captura_lineal import PantallaCapturaLineal
from plataforma_io.ui.pantallas.captura_transporte import PantallaCapturaTransporte
from plataforma_io.ui.pantallas.inicio import PantallaInicio
from plataforma_io.ui.pantallas.resolucion import PantallaResolucion


class VentanaPrincipal(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{NOMBRE_APP} · {SUBTITULO_APP}")
        self.setMinimumSize(1024, 700)
        self.resize(1280, 800)

        self.inicio = PantallaInicio()
        self.captura = PantallaCapturaTransporte()
        self.captura_lineal = PantallaCapturaLineal()
        self.captura_grafo = PantallaCapturaGrafo()
        self.resolucion = PantallaResolucion()
        self._pila = QStackedWidget()
        for pantalla in (
            self.inicio,
            self.captura,
            self.captura_lineal,
            self.captura_grafo,
            self.resolucion,
        ):
            self._pila.addWidget(pantalla)
        self.setCentralWidget(self._pila)
        self._clave_actual = ""
        self._capturas = {
            FAMILIA_TRANSPORTE: self.captura,
            FAMILIA_LINEAL: self.captura_lineal,
            FAMILIA_GRAFOS: self.captura_grafo,
        }
        self._captura_actual = self.captura

        self.inicio.metodo_elegido.connect(self.abrir_metodo)
        for captura in self._capturas.values():
            captura.regresar.connect(self.mostrar_inicio)
            captura.resolver_solicitado.connect(self._resolver)
        self.resolucion.regresar.connect(self.mostrar_inicio)
        self.resolucion.editar_datos.connect(self._volver_a_captura)

    def mostrar_inicio(self) -> None:
        self.resolucion.reproductor.detener()
        self._pila.setCurrentWidget(self.inicio)

    def _volver_a_captura(self) -> None:
        self.resolucion.reproductor.detener()
        self._pila.setCurrentWidget(self._captura_actual)

    def abrir_metodo(self, clave: str) -> None:
        info = METODOS[clave]
        if not info.implementado:
            QMessageBox.information(
                self,
                "En desarrollo",
                f"El método «{info.nombre}» se implementará en una etapa posterior del proyecto.",
            )
            return
        self._clave_actual = clave
        self._captura_actual = self._capturas[info.familia]
        self._captura_actual.configurar(clave, info.nombre)
        self._pila.setCurrentWidget(self._captura_actual)

    def _resolver(self, problema: object) -> None:
        info = METODOS[self._clave_actual]
        try:
            solucion = info.clase(problema).resolver()
        except ProblemaInvalido as exc:
            self._captura_actual.mostrar_error("\n".join(e.mensaje for e in exc.errores))
            return
        self.resolucion.cargar(f"{info.familia} · {info.nombre}", info.familia, solucion)
        self._pila.setCurrentWidget(self.resolucion)
