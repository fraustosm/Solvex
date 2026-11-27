"""Método Simplex (una fase) con tablas exactas y un paso por cada decisión.

Resuelve problemas de maximización o minimización cuyas restricciones, una vez normalizadas, son
todas de tipo ``≤`` con lado derecho no negativo: la base inicial son las variables de holgura y
el origen es una solución básica factible. Los problemas con restricciones ``≥`` o ``=`` (que
requieren variables artificiales) corresponden al método de Dos Fases.

Reglas (sección 6.1 del documento de diseño):

* Variable entrante: coeficiente más negativo de la fila objetivo (Dantzig); empate → menor índice.
* Variable saliente: razón mínima ``bᵢ / aᵢⱼ`` con ``aᵢⱼ > 0``; empate → la variable básica de menor
  índice (la solución siguiente es degenerada).
* Salvaguarda contra el ciclado: tras un pivote degenerado (razón 0, el objetivo no mejora) la
  siguiente selección usa la regla de Bland (menor índice) hasta que el objetivo vuelva a mejorar.
  Con ``regla="bland"`` se usa Bland siempre.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from plataforma_io.motor.base import Metodo
from plataforma_io.motor.lineal.notacion import (
    MENOS,
    nombre_s,
    nombre_x,
    numero,
    numero_p,
    polinomio,
)
from plataforma_io.motor.lineal.problema import ProblemaLineal, Relacion, Restriccion
from plataforma_io.motor.lineal.region import calcular_region
from plataforma_io.motor.lineal.tabla import Tabla
from plataforma_io.motor.modelos import (
    ErrorValidacion,
    Paso,
    Solucion,
    TipoSolucion,
    formatear,
)
from plataforma_io.motor.transporte.notacion import sub

MAX_ITERACIONES = 1000
_VOLTEO = {Relacion.MENOR_IGUAL: Relacion.MAYOR_IGUAL, Relacion.MAYOR_IGUAL: Relacion.MENOR_IGUAL}


def normalizar(r: Restriccion) -> tuple[tuple[Fraction, ...], Relacion, Fraction, bool]:
    """Lleva la restricción a lado derecho no negativo: ``(coeficientes, relación, b, volteada)``.

    Se multiplica por −1 (y se invierte la relación) cuando ``b < 0`` o cuando es ``≥`` con
    ``b = 0``, pues esta última equivale a una ``≤`` con ``b = 0`` y no necesita artificial.
    """
    voltear = r.lado_derecho < 0 or (r.relacion is Relacion.MAYOR_IGUAL and r.lado_derecho == 0)
    if not voltear:
        return r.coeficientes, r.relacion, r.lado_derecho, False
    return (
        tuple(-c for c in r.coeficientes),
        _VOLTEO.get(r.relacion, r.relacion),
        -r.lado_derecho,
        True,
    )


@dataclass(frozen=True)
class _Iteracion:
    """Resultado de una fase: pivotes hechos, si hubo degeneración y la columna no acotada."""

    iteraciones: int
    degenerada: bool
    no_acotada: int | None


class Simplex(Metodo):
    """Simplex con tabla de fracciones; ``regla`` es ``"dantzig"`` (con Bland de salvaguarda)."""

    nombre = "Método Simplex"
    problema: ProblemaLineal

    def __init__(self, problema: ProblemaLineal, regla: str = "dantzig") -> None:
        super().__init__(problema)
        if regla not in ("dantzig", "bland"):
            raise ValueError("La regla debe ser 'dantzig' o 'bland'.")
        self.regla = regla
        self._obj = "Z"  # nombre de la función objetivo de la fase en curso (Z o W)
        self._prefijo = ""  # encabezado de los títulos de pasos («Fase II · »)

    # ------------------------------------------------------------------ validación
    def validar(self) -> list[ErrorValidacion]:
        errores = self._validar_estructura()
        for k, r in enumerate(self.problema.restricciones, start=1):
            if (
                len(r.coeficientes) == self.problema.n_variables
                and normalizar(r)[1] is not Relacion.MENOR_IGUAL
            ):
                errores.append(
                    ErrorValidacion(
                        f"restriccion_{k}",
                        f"La restricción {k} es de tipo ≥ o = y requiere variables artificiales: "
                        "resuélvala con el método de Dos Fases.",
                    )
                )
        return errores

    def _validar_estructura(self) -> list[ErrorValidacion]:
        """Errores de forma (comunes al Simplex y a Dos Fases): sin variables, sin restricciones…"""
        p = self.problema
        errores: list[ErrorValidacion] = []
        if p.n_variables == 0:
            errores.append(ErrorValidacion("objetivo", "Se requiere al menos una variable."))
        if not p.restricciones:
            errores.append(
                ErrorValidacion("restricciones", "Se requiere al menos una restricción.")
            )
        for k, r in enumerate(p.restricciones, start=1):
            if len(r.coeficientes) != p.n_variables:
                errores.append(
                    ErrorValidacion(
                        f"restriccion_{k}",
                        f"La restricción {k} debe tener {p.n_variables} coeficientes.",
                    )
                )
                continue
        return errores

    # ------------------------------------------------------------------ resolución
    def resolver(self) -> Solucion:
        self._exigir_valido()
        p = self.problema
        n, m = p.n_variables, len(p.restricciones)
        normalizadas = [normalizar(r) for r in p.restricciones]
        nombres = (*(nombre_x(j) for j in range(n)), *(nombre_s(k) for k in range(m)))
        signo = 1 if p.maximizar else -1  # Z′ = signo·Z; se maximiza Z′
        etiqueta_z = "Z" if p.maximizar else "Z′"
        coef_z = [-signo * c for c in p.objetivo]  # fila objetivo: −c′ⱼ

        filas = [[*coef_z, *[Fraction(0)] * m, Fraction(0)]]
        for k, (coef, _, b, _) in enumerate(normalizadas):
            holgura = [Fraction(1) if i == k else Fraction(0) for i in range(m)]
            filas.append([*coef, *holgura, b])
        tabla = Tabla(nombres, filas, [n + k for k in range(m)])

        region = calcular_region(p)
        recorrido: list[tuple[Fraction, ...]] = [self._punto(tabla, n)]

        def valor_z() -> Fraction:
            return signo * tabla.valor_objetivo()

        def estado(**extra: object) -> dict[str, object]:
            base: dict[str, object] = {
                "nombres": nombres,
                "base": tuple(tabla.base),
                "tabla": tabla.instantanea(),
                "etiqueta_z": etiqueta_z,
                "n_originales": n,
                "punto": self._punto(tabla, n),
                "recorrido": tuple(recorrido),
                "region": region,
                "objetivo": p.objetivo,
                "maximizar": p.maximizar,
                "valor_z": valor_z(),
                "nombre_obj": "Z",
                "fase": None,
                "artificiales": (),
                "razones": None,
                "columna_pivote": None,
                "fila_pivote": None,
            }
            return {**base, **extra}

        pasos: list[Paso] = [self._paso_inicial(p, normalizadas, estado(), signo, nombres)]
        mensajes: list[str] = []
        res = self._iterar(
            tabla,
            pasos,
            estado=estado,
            valor=valor_z,
            etiqueta_z=etiqueta_z,
            obj="Z",
            prefijo="",
            recorrido=recorrido,
            n=n,
        )
        iteraciones, degenerada = res.iteraciones, res.degenerada
        if res.no_acotada is not None:
            mensajes.append(
                "Solución no acotada: la función objetivo puede mejorar indefinidamente "
                f"aumentando {tabla.nombres[res.no_acotada]}."
            )
            return Solucion(
                tipo=TipoSolucion.NO_ACOTADA,
                valores={
                    "iteraciones": iteraciones,
                    "columna_no_acotada": nombres[res.no_acotada],
                },
                objetivo=None,
                pasos=pasos,
                mensajes=mensajes,
            )

        # --- Tabla óptima
        valores = tabla.valores()
        alternativos = [
            tabla.nombres[j]
            for j in range(tabla.n_columnas)
            if j not in tabla.base and tabla.filas[0][j] == 0
        ]
        if any(v == 0 for i, v in enumerate(valores) if i in tabla.base):
            degenerada = True
        holguras = tuple(valores[n + k] for k in range(m))
        sombra = tuple(
            signo * (-1 if normalizadas[k][3] else 1) * tabla.filas[0][n + k] for k in range(m)
        )
        z = valor_z()
        pasos.append(
            self._paso_optimo(
                len(pasos) + 1,
                p,
                tabla,
                normalizadas,
                valores[:n],
                holguras,
                sombra,
                z,
                alternativos,
                degenerada,
                etiqueta_z,
                estado(),
            )
        )
        if alternativos:
            mensajes.append(
                "Óptimos alternativos: "
                + ", ".join(alternativos)
                + " no es básica y tiene coeficiente 0 en la fila objetivo."
            )
        if degenerada:
            mensajes.append(
                "Se detectó degeneración: hubo empate en la razón mínima o una variable básica "
                "con valor 0."
            )
        return Solucion(
            tipo=TipoSolucion.OPTIMA,
            valores={
                "x": tuple(valores[:n]),
                "holguras": holguras,
                "precios_sombra": sombra,
                "base": tuple(tabla.nombres[j] for j in tabla.base),
                "degenerada": degenerada,
                "optimos_alternativos": alternativos,
                "iteraciones": iteraciones,
            },
            objetivo=z,
            pasos=pasos,
            mensajes=mensajes,
        )

    # ------------------------------------------------------------------ iteraciones
    def _iterar(
        self,
        tabla: Tabla,
        pasos: list[Paso],
        *,
        estado: Callable[..., dict[str, object]],
        valor: Callable[[], Fraction],
        etiqueta_z: str,
        obj: str,
        prefijo: str,
        recorrido: list[tuple[Fraction, ...]],
        n: int,
    ) -> _Iteracion:
        """Pivotea hasta el óptimo o hasta detectar que no está acotado (una fase del Simplex).

        ``estado(**extra)`` construye el ``estado`` de cada paso, ``valor()`` da el valor actual de
        la función objetivo de la fase (``obj``: ``Z`` o ``W``) y ``prefijo`` encabeza los títulos
        (por ejemplo ``Fase II · ``). Agrega los pasos a ``pasos``.
        """
        self._obj, self._prefijo = obj, prefijo
        degenerada = False
        estancado = False  # el pivote anterior fue degenerado (razón 0)
        iteraciones = 0
        while True:
            if iteraciones >= MAX_ITERACIONES:
                raise RuntimeError("Se superó el número máximo de iteraciones del Simplex.")
            fila0 = tabla.filas[0]
            negativos = [j for j in range(tabla.n_columnas) if fila0[j] < 0]
            if not negativos:
                return _Iteracion(iteraciones, degenerada, None)
            iteraciones += 1
            usar_bland = self.regla == "bland" or estancado
            entrante, nota_entrante = self._elegir_entrante(tabla, negativos, usar_bland, estancado)
            razones = self._razones(tabla, entrante)
            positivas = [(r, i) for i, r in enumerate(razones) if r is not None]
            if not positivas:
                pasos.append(
                    self._paso_no_acotado(
                        len(pasos) + 1,
                        tabla,
                        entrante,
                        etiqueta_z,
                        nota_entrante,
                        iteraciones,
                        estado(columna_pivote=entrante),
                    )
                )
                return _Iteracion(iteraciones - 1, degenerada, entrante)
            minima = min(r for r, _ in positivas)
            empatadas = [i for r, i in positivas if r == minima]
            saliente = min(empatadas, key=lambda i: tabla.base[i])
            if len(empatadas) > 1 or minima == 0:
                degenerada = True
            pasos.append(
                self._paso_seleccion(
                    len(pasos) + 1,
                    tabla,
                    iteraciones,
                    etiqueta_z,
                    entrante,
                    nota_entrante,
                    razones,
                    minima,
                    empatadas,
                    saliente,
                    estado(razones=tuple(razones), columna_pivote=entrante, fila_pivote=saliente),
                )
            )
            variable_saliente = tabla.base[saliente]
            valor_antes = valor()
            pivote = tabla.filas[saliente + 1][entrante]
            operaciones = tabla.pivotear(saliente, entrante)
            estancado = minima == 0 and self.regla == "dantzig"
            recorrido.append(self._punto(tabla, n))
            pasos.append(
                self._paso_pivoteo(
                    len(pasos) + 1,
                    tabla,
                    iteraciones,
                    etiqueta_z,
                    entrante,
                    saliente,
                    variable_saliente,
                    pivote,
                    operaciones,
                    valor_antes,
                    valor(),
                    estado(columna_pivote=entrante, fila_pivote=saliente),
                )
            )

    # ------------------------------------------------------------------ selección
    @staticmethod
    def _punto(tabla: Tabla, n: int) -> tuple[Fraction, ...]:
        return tuple(tabla.valores()[:n])

    @staticmethod
    def _elegir_entrante(
        tabla: Tabla, negativos: list[int], usar_bland: bool, estancado: bool
    ) -> tuple[int, str]:
        fila0 = tabla.filas[0]
        if usar_bland:
            j = negativos[0]
            motivo = (
                "el pivote anterior fue degenerado (razón 0), se aplica la regla de Bland para "
                "evitar ciclos"
                if estancado
                else "regla de Bland"
            )
            return j, f"{motivo}: se toma la variable de menor índice con coeficiente negativo."
        menor = min(fila0[j] for j in negativos)
        candidatos = [j for j in negativos if fila0[j] == menor]
        nota = "regla de Dantzig: el coeficiente más negativo."
        if len(candidatos) > 1:
            nota += (
                f" Empate entre {', '.join(tabla.nombres[j] for j in candidatos)}: se toma la de "
                "menor índice."
            )
        return candidatos[0], nota

    @staticmethod
    def _razones(tabla: Tabla, columna: int) -> list[Fraction | None]:
        return [
            tabla.lado_derecho(i) / tabla.filas[i + 1][columna]
            if tabla.filas[i + 1][columna] > 0
            else None
            for i in range(tabla.n_restricciones)
        ]

    # ------------------------------------------------------------------ textos
    @staticmethod
    def _describir_restriccion(
        coef: tuple[Fraction, ...], rel: str, b: Fraction, nombres: list[str]
    ) -> str:
        simbolo = {"<=": "≤", ">=": "≥"}.get(rel, rel)
        return f"{polinomio(coef, nombres)} {simbolo} {numero(b)}"

    def _paso_inicial(
        self,
        p: ProblemaLineal,
        normalizadas: list[tuple[tuple[Fraction, ...], Relacion, Fraction, bool]],
        estado: dict[str, object],
        signo: int,
        nombres: tuple[str, ...],
    ) -> Paso:
        n, m = p.n_variables, len(p.restricciones)
        xs = [nombre_x(j) for j in range(n)]
        verbo = "Maximizar" if p.maximizar else "Minimizar"
        lineas = [f"Problema: {verbo} Z = {polinomio(p.objetivo, xs)}", "sujeto a:"]
        for k, r in enumerate(p.restricciones, start=1):
            lineas.append(
                f"   ({k}) "
                + self._describir_restriccion(r.coeficientes, r.relacion.value, r.lado_derecho, xs)
            )
        lineas.append(f"   {', '.join(xs)} ≥ 0")
        lineas.append("")
        lineas.append("Forma estándar (RF-11):")
        if not p.maximizar:
            neg = polinomio([-c for c in p.objetivo], xs)
            lineas.append(f"   Minimizar Z equivale a maximizar Z′ = −Z = {neg}; al final Z = −Z′.")
        for k, (_, _, _, volteada) in enumerate(normalizadas):
            if volteada:
                lineas.append(
                    f"   La restricción ({k + 1}) se multiplicó por {MENOS}1 para que su lado "
                    f"derecho sea no negativo (la relación pasó a ≤)."
                )
        for k, (coef, _, b, _) in enumerate(normalizadas):
            lineas.append(
                f"   ({k + 1}) {polinomio([*coef, Fraction(1)], [*xs, nombre_s(k)])} = {numero(b)}"
            )
        obj = [-signo * c for c in p.objetivo]
        z = "Z" if p.maximizar else "Z′"
        lineas.append(f"   {polinomio([Fraction(1), *obj], [z, *xs])} = 0")
        lineas.append(
            f"Variables agregadas: {', '.join(nombre_s(k) for k in range(m))} (holgura, una por "
            "restricción ≤)."
        )
        basicas = ", ".join(f"{nombre_s(k)} = {numero(normalizadas[k][2])}" for k in range(m))
        lineas.append(
            f"Solución básica factible inicial: básicas {basicas}; no básicas "
            f"{', '.join(xs)} = 0; Z = 0."
        )
        return Paso(
            indice=1,
            titulo="Problema y forma estándar",
            explicacion="\n".join(lineas),
            estado=estado,
        )

    def _paso_seleccion(
        self,
        indice: int,
        tabla: Tabla,
        k: int,
        etiqueta_z: str,
        entrante: int,
        nota_entrante: str,
        razones: list[Fraction | None],
        minima: Fraction,
        empatadas: list[int],
        saliente: int,
        estado: dict[str, object],
    ) -> Paso:
        nombres = tabla.nombres
        fila0 = tabla.filas[0]
        negativos = ", ".join(
            f"{nombres[j]} ({numero(fila0[j])})" for j in range(len(nombres)) if fila0[j] < 0
        )
        partes = [
            f"Iteración {k}. Fila {etiqueta_z}: hay coeficientes negativos ({negativos}); la "
            "solución actual no es óptima.",
            f"1) Variable entrante: {nombres[entrante]} ({numero(fila0[entrante])}), "
            f"{nota_entrante}",
            f"2) Razón mínima θ = b / a, con a = coeficiente de la columna {nombres[entrante]} "
            "(solo "
            "filas con a > 0):",
        ]
        for i, r in enumerate(razones):
            fila = tabla.filas[i + 1]
            etiqueta = nombres[tabla.base[i]]
            if r is None:
                partes.append(
                    f"   fila {etiqueta}: coeficiente {numero(fila[entrante])} ≤ 0, no se considera"
                )
            else:
                marca = "  ← mínima" if i in empatadas else ""
                partes.append(
                    f"   fila {etiqueta}: {numero_p(fila[-1])} / {numero_p(fila[entrante])} = "
                    f"{numero(r)}{marca}"
                )
        partes.append(
            f"   θ* = mín{{{', '.join(numero(r) for r in razones if r is not None)}}} = "
            f"{numero(minima)}"
        )
        if len(empatadas) > 1:
            cand = ", ".join(nombres[tabla.base[i]] for i in empatadas)
            partes.append(
                f"   Empate en la razón mínima entre {cand}: se sale la de menor índice "
                f"({nombres[tabla.base[saliente]]}). La siguiente solución será degenerada."
            )
        elif minima == 0:
            partes.append(
                f"   La razón mínima es 0: el pivote es degenerado "
                f"(el valor de {self._obj} no mejora)."
            )
        pivote = tabla.filas[saliente + 1][entrante]
        partes.append(
            f"3) Variable saliente: {nombres[tabla.base[saliente]]}. Elemento pivote: "
            f"{numero(pivote)} (fila {nombres[tabla.base[saliente]]}, columna {nombres[entrante]})."
        )
        return Paso(
            indice=indice,
            titulo=f"{self._prefijo}Iteración {k}: elegir pivote ({nombres[entrante]} entra, "
            f"{nombres[tabla.base[saliente]]} sale)",
            explicacion="\n".join(partes),
            estado=estado,
            resaltados=((saliente + 1, entrante),),
        )

    def _paso_pivoteo(
        self,
        indice: int,
        tabla: Tabla,
        k: int,
        etiqueta_z: str,
        entrante: int,
        saliente: int,
        variable_saliente: int,
        pivote: Fraction,
        operaciones: list[tuple[int, Fraction]],
        z_antes: Fraction,
        z_despues: Fraction,
        estado: dict[str, object],
    ) -> Paso:
        nombres = tabla.nombres
        e, s = nombres[entrante], nombres[variable_saliente]

        partes = [
            f"{self._prefijo}Iteración {k}: pivoteo de Gauss-Jordan; {e} entra a la base "
            f"y {s} sale.",
            f"   F({s}) ← F({s}) / {numero_p(pivote)}   (la fila del pivote queda con 1 en la "
            f"columna {e} y pasa a ser la fila de {e})",
        ]
        for r, factor in operaciones:
            nombre_fila = etiqueta_z if r == 0 else nombres[tabla.base[r - 1]]
            signo = MENOS if factor > 0 else "+"
            magnitud = abs(factor)
            coef = "" if magnitud == 1 else f"{formatear(magnitud)}·"
            partes.append(
                f"   F({nombre_fila}) ← F({nombre_fila}) {signo} {coef}F({e})   "
                f"(anula el coeficiente {numero(factor)} de la columna {e})"
            )
        sin_cambio = [
            nombres[tabla.base[i]]
            for i in range(tabla.n_restricciones)
            if i != saliente and (i + 1) not in {r for r, _ in operaciones}
        ]
        if sin_cambio:
            partes.append(
                f"   Sin cambio (coeficiente 0 en la columna {e}): {', '.join(sin_cambio)}."
            )
        valores = tabla.valores()
        basicas = ", ".join(f"{nombres[j]} = {numero(valores[j])}" for j in tabla.base)
        partes.append(f"Nueva solución básica: {basicas}; las demás variables valen 0.")
        mejora = z_despues - z_antes
        partes.append(
            f"{self._obj} = {numero(z_despues)} (antes {numero(z_antes)}"
            + (
                f", cambio {numero(mejora)})."
                if mejora != 0
                else "; no cambió: pivote degenerado)."
            )
        )
        return Paso(
            indice=indice,
            titulo=f"{self._prefijo}Iteración {k}: pivotear",
            explicacion="\n".join(partes),
            estado=estado,
            resaltados=((saliente + 1, entrante),),
        )

    def _paso_no_acotado(
        self,
        indice: int,
        tabla: Tabla,
        entrante: int,
        etiqueta_z: str,
        nota: str,
        k: int,
        estado: dict[str, object],
    ) -> Paso:
        e = tabla.nombres[entrante]
        columna = ", ".join(
            f"{tabla.nombres[tabla.base[i]]}: {numero(tabla.filas[i + 1][entrante])}"
            for i in range(tabla.n_restricciones)
        )
        return Paso(
            indice=indice,
            titulo=f"{self._prefijo}Solución no acotada",
            explicacion=(
                f"Iteración {k}. Variable entrante: {e} ({numero(tabla.filas[0][entrante])}), "
                f"{nota}\n"
                f"Columna de {e} en las restricciones: {columna}. Ninguna entrada es positiva, "
                "así que no existe razón θ: ninguna restricción limita el aumento de "
                f"{e}.\nPuede aumentarse {e} sin límite manteniendo la factibilidad y mejorando "
                f"{self._obj} en cada unidad: el problema es no acotado y no tiene solución "
                "óptima finita."
            ),
            estado=estado,
            resaltados=tuple((i + 1, entrante) for i in range(tabla.n_restricciones)),
        )

    def _paso_optimo(
        self,
        indice: int,
        p: ProblemaLineal,
        tabla: Tabla,
        normalizadas: list[tuple[tuple[Fraction, ...], Relacion, Fraction, bool]],
        x: list[Fraction],
        holguras: tuple[Fraction, ...],
        sombra: tuple[Fraction, ...],
        z: Fraction,
        alternativos: list[str],
        degenerada: bool,
        etiqueta_z: str,
        estado: dict[str, object],
        nombres_holgura: list[str | None] | None = None,
    ) -> Paso:
        n, m = p.n_variables, len(p.restricciones)
        etiquetas = nombres_holgura or [nombre_s(k) for k in range(m)]
        partes = [
            f"Prueba de optimalidad: todos los coeficientes de la fila {etiqueta_z} son ≥ 0; "
            "ninguna variable no básica puede mejorar el objetivo. La solución es óptima.",
            "Solución óptima: "
            + ", ".join(f"{nombre_x(j)} = {numero(x[j])}" for j in range(n))
            + ".",
            f"Valor óptimo: Z = {numero(z)}"
            + ("" if p.maximizar else f" (Z′ = {numero(-z)}, Z = −Z′)")
            + ".",
            "Holguras y excesos (RF-15): "
            + "; ".join(
                (
                    f"restricción {k + 1} es una igualdad (siempre activa)"
                    if etiquetas[k] is None
                    else f"{etiquetas[k]} = {numero(holguras[k])}"
                    + (" (restricción activa)" if holguras[k] == 0 else " (con holgura)")
                )
                for k in range(m)
            )
            + ".",
            "Precios sombra yᵢ = variación de Z por cada unidad adicional del lado derecho de la "
            "restricción i (válido mientras la base siga siendo óptima): "
            + "; ".join(f"y{sub(k + 1)} = {numero(sombra[k])}" for k in range(m))
            + ".",
        ]
        if alternativos:
            partes.append(
                f"Óptimos alternativos: {', '.join(alternativos)} no es básica y su coeficiente en "
                "la fila objetivo es 0; al pivotear en esa columna se obtiene otra solución con el "
                "mismo valor óptimo (y toda combinación convexa de ambas)."
            )
        if degenerada:
            partes.append(
                "Degeneración: se detectó un empate en la razón mínima o una variable básica con "
                "valor 0."
            )
        return Paso(
            indice=indice,
            titulo="Solución óptima",
            explicacion="\n".join(partes),
            estado={**estado, "final": True},
        )
