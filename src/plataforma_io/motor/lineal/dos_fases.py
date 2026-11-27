"""Método de las Dos Fases: Simplex para restricciones ≤, ≥ e = con variables artificiales.

* **Forma estándar**: cada ≤ recibe una holgura ``sₖ``; cada ≥ un exceso ``eₖ`` (con signo −) y una
  artificial ``aₖ``; cada = una artificial ``aₖ``. Los lados derechos se llevan a valores ≥ 0.
* **Fase I**: se minimiza ``W = Σ aₖ`` partiendo de la base formada por holguras y artificiales. Si
  el mínimo es ``W* > 0`` el problema es infactible; si es 0, se tiene una solución básica
  factible del problema original.
* **Transición**: las artificiales que sigan en la base (con valor 0) se sacan pivoteando en una
  columna no artificial de su fila; si la fila no tiene ninguna, la restricción es redundante y se
  elimina.
* **Fase II**: se descartan las columnas artificiales, se restituye la función objetivo original
  y se continúa con el Simplex desde esa base.

Reutiliza del Simplex la tabla, la normalización y las reglas de entrada y salida (Dantzig con
Bland contra el ciclado).
"""

from __future__ import annotations

from collections.abc import Callable
from fractions import Fraction

from plataforma_io.motor.lineal.notacion import (
    MENOS,
    nombre_a,
    nombre_e,
    nombre_s,
    nombre_x,
    numero,
    polinomio,
)
from plataforma_io.motor.lineal.problema import ProblemaLineal, Relacion, Restriccion
from plataforma_io.motor.lineal.region import calcular_region
from plataforma_io.motor.lineal.simplex import Simplex, normalizar
from plataforma_io.motor.lineal.tabla import Tabla, resolver_sistema
from plataforma_io.motor.modelos import ErrorValidacion, Paso, Solucion, TipoSolucion, formatear

Normalizada = tuple[tuple[Fraction, ...], Relacion, Fraction, bool]


class DosFases(Simplex):
    """Dos Fases; acepta restricciones ≤, ≥ e = de cualquier signo en el lado derecho."""

    nombre = "Dos Fases"

    def validar(self) -> list[ErrorValidacion]:
        return self._validar_estructura()

    # ------------------------------------------------------------------ resolución
    def resolver(self) -> Solucion:
        self._exigir_valido()
        p = self.problema
        n, m = p.n_variables, len(p.restricciones)
        normalizadas = [normalizar(r) for r in p.restricciones]
        signo = 1 if p.maximizar else -1  # Z′ = signo·Z; se maximiza Z′
        etiqueta_z = "Z" if p.maximizar else "Z′"
        xs = [nombre_x(j) for j in range(n)]

        # --- Columnas: x, holguras/excesos y, al final, artificiales
        nombres: list[str] = list(xs)
        col_h: dict[int, int] = {}
        for k, (_, rel, _, _) in enumerate(normalizadas):
            if rel is Relacion.MENOR_IGUAL:
                nombres.append(nombre_s(k))
                col_h[k] = len(nombres) - 1
            elif rel is Relacion.MAYOR_IGUAL:
                nombres.append(nombre_e(k))
                col_h[k] = len(nombres) - 1
        n_base = len(nombres)
        col_a: dict[int, int] = {}
        for k, (_, rel, _, _) in enumerate(normalizadas):
            if rel is not Relacion.MENOR_IGUAL:
                nombres.append(nombre_a(k))
                col_a[k] = len(nombres) - 1
        total = len(nombres)
        columnas_art = tuple(col_a.values())

        cero, uno = Fraction(0), Fraction(1)
        filas: list[list[Fraction]] = []
        base: list[int] = []
        for k, (coef, rel, b, _) in enumerate(normalizadas):
            fila = [*coef, *[cero] * (total - n), b]
            if k in col_h:
                fila[col_h[k]] = uno if rel is Relacion.MENOR_IGUAL else -uno
            if k in col_a:
                fila[col_a[k]] = uno
            filas.append(fila)
            base.append(col_a[k] if k in col_a else col_h[k])
        costos = [signo * c for c in p.objetivo]  # coeficientes de Z′ (se maximiza)
        a0 = [fila[:n_base] for fila in filas]  # columnas de x, s y e (para precios sombra)
        origen = list(range(m))  # restricción original de cada fila de la tabla

        fila_w = [*[cero] * n_base, *[uno] * len(col_a), cero]
        fila_z = [*(-c for c in costos), *[cero] * (total - n), cero]
        hay_artificiales = bool(col_a)
        tabla = Tabla(tuple(nombres), [fila_w if hay_artificiales else fila_z, *filas], base)

        region = calcular_region(p)
        recorrido: list[tuple[Fraction, ...]] = [self._punto(tabla, n)]

        def valor_w() -> Fraction:
            return -tabla.valor_objetivo()

        def valor_z() -> Fraction:
            return signo * tabla.valor_objetivo()

        def construir(fase: int) -> Callable[..., dict[str, object]]:
            fase_1 = fase == 1

            def estado(**extra: object) -> dict[str, object]:
                base_estado: dict[str, object] = {
                    "nombres": tabla.nombres,
                    "base": tuple(tabla.base),
                    "tabla": tabla.instantanea(),
                    "etiqueta_z": "W′" if fase_1 else etiqueta_z,
                    "n_originales": n,
                    "punto": self._punto(tabla, n),
                    "recorrido": tuple(recorrido),
                    "region": region,
                    "objetivo": p.objetivo,
                    "maximizar": p.maximizar,
                    "valor_z": valor_w() if fase_1 else valor_z(),
                    "nombre_obj": "W" if fase_1 else "Z",
                    "fase": fase,
                    "artificiales": tuple(j for j in columnas_art if j < tabla.n_columnas)
                    if fase_1
                    else (),
                    "razones": None,
                    "columna_pivote": None,
                    "fila_pivote": None,
                }
                return {**base_estado, **extra}

            return estado

        estado = construir(1 if hay_artificiales else 2)
        pasos: list[Paso] = [
            self._paso_inicial_dos_fases(p, normalizadas, col_h, col_a, estado(), nombres)
        ]
        mensajes: list[str] = []
        degenerada = False
        iter_1 = 0
        redundantes: list[int] = []

        # ================================================================ Fase I
        if hay_artificiales:
            filas_art = [i for i, j in enumerate(tabla.base) if j in columnas_art]
            for i in filas_art:
                tabla.filas[0] = [
                    a - b for a, b in zip(tabla.filas[0], tabla.filas[i + 1], strict=True)
                ]
            nombres_a = ", ".join(nombres[tabla.base[i]] for i in filas_art)
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo="Fase I: preparar la fila W′",
                    explicacion=(
                        "Fase I: minimizar W = "
                        + polinomio([uno] * len(col_a), [nombres[j] for j in columnas_art])
                        + " equivale a maximizar W′ = −W.\n"
                        "La fila W′ debe tener 0 en las columnas de las variables básicas; como "
                        f"{nombres_a} son básicas, se eliminan sus coeficientes:\n"
                        + "\n".join(
                            f"   F(W′) ← F(W′) {MENOS} F({nombres[tabla.base[i]]})"
                            for i in filas_art
                        )
                        + f"\nValor inicial: W = {numero(valor_w())} (suma de las artificiales)."
                    ),
                    estado=estado(),
                )
            )
            resultado = self._iterar(
                tabla,
                pasos,
                estado=estado,
                valor=valor_w,
                etiqueta_z="W′",
                obj="W",
                prefijo="Fase I · ",
                recorrido=recorrido,
                n=n,
            )
            iter_1 = resultado.iteraciones
            degenerada = resultado.degenerada
            w = valor_w()
            if w > 0:
                pasos.append(
                    Paso(
                        indice=len(pasos) + 1,
                        titulo="Fin de la Fase I: problema infactible",
                        explicacion=(
                            f"La Fase I terminó con W* = {numero(w)} > 0: no es posible anular "
                            "todas las variables artificiales. Eso significa que ningún punto "
                            "cumple a la vez todas las restricciones: el problema es infactible "
                            "y no hay solución óptima."
                        ),
                        estado=estado(final=True),
                    )
                )
                mensajes.append(f"Problema infactible: la Fase I terminó con W* = {numero(w)} > 0.")
                return Solucion(
                    tipo=TipoSolucion.INFACTIBLE,
                    valores={"w_fase1": w, "iteraciones_fase1": iter_1},
                    objetivo=None,
                    pasos=pasos,
                    mensajes=mensajes,
                )
            pasos.append(
                Paso(
                    indice=len(pasos) + 1,
                    titulo="Fin de la Fase I: problema factible",
                    explicacion=(
                        "La Fase I terminó con W* = 0: existe una solución básica factible del "
                        "problema original. Transición a la Fase II: se sacarán las artificiales "
                        "de la base (si alguna sigue en ella con valor 0), se descartarán sus "
                        "columnas y se restituirá la función objetivo original."
                    ),
                    estado=estado(final=False),
                )
            )
            # Artificiales que siguen en la base (valor 0)
            i = 0
            while i < tabla.n_restricciones:
                if tabla.base[i] not in columnas_art:
                    i += 1
                    continue
                sale = nombres[tabla.base[i]]
                columna = next(
                    (j for j in range(n_base) if tabla.filas[i + 1][j] != 0),
                    None,
                )
                if columna is None:
                    k_orig = origen[i]
                    redundantes.append(k_orig + 1)
                    tabla.eliminar_fila(i)
                    del origen[i]
                    pasos.append(
                        Paso(
                            indice=len(pasos) + 1,
                            titulo=f"Transición: restricción {k_orig + 1} redundante",
                            explicacion=(
                                f"La artificial {sale} sigue en la base con valor 0 y su fila "
                                "no tiene coeficientes distintos de 0 en las columnas de las "
                                f"demás variables: la restricción {k_orig + 1} es combinación de "
                                "las otras (redundante). Se elimina la fila."
                            ),
                            estado=estado(),
                        )
                    )
                    continue
                pivote = tabla.filas[i + 1][columna]
                tabla.pivotear(i, columna)
                pasos.append(
                    Paso(
                        indice=len(pasos) + 1,
                        titulo=f"Transición: sacar {sale} de la base ({nombres[columna]} entra)",
                        explicacion=(
                            f"La artificial {sale} sigue en la base con valor 0. Se pivotea en la "
                            f"columna {nombres[columna]} de su fila (elemento {numero(pivote)}); "
                            "como el lado derecho es 0, las demás variables no cambian de valor."
                        ),
                        estado=estado(columna_pivote=columna, fila_pivote=i),
                        resaltados=((i + 1, columna),),
                    )
                )
                i += 1

            # ---- Inicio de la Fase II: sin artificiales y con el objetivo original
            tabla.eliminar_columnas(set(columnas_art))
        # Fila objetivo original (maximizar Z′): −c′ y pivotes para anular las columnas básicas
        tabla.filas[0] = [*(-c for c in costos), *[cero] * (tabla.n_columnas - n), cero]
        operaciones_z: list[str] = []
        for i, j in enumerate(tabla.base):
            f = tabla.filas[0][j]
            if f != 0:
                tabla.filas[0] = [
                    a - f * b for a, b in zip(tabla.filas[0], tabla.filas[i + 1], strict=True)
                ]
                signo_op = MENOS if f > 0 else "+"
                mult = "" if abs(f) == 1 else f"{formatear(abs(f))}·"
                operaciones_z.append(
                    f"   F({etiqueta_z}) ← F({etiqueta_z}) {signo_op} {mult}F({tabla.nombres[j]})"
                )
        estado = construir(2)
        verbo = "Maximizar" if p.maximizar else "Minimizar"
        partes_ii = [
            f"{'Fase II: ' if hay_artificiales else ''}se restituye la función objetivo original "
            f"({verbo} Z = {polinomio(p.objetivo, xs)})"
            + ("" if p.maximizar else f"; como se maximiza Z′ = −Z, la fila es {etiqueta_z}")
            + (
                " y se descartan las columnas artificiales."
                if hay_artificiales
                else " y se parte de la base de holguras."
            ),
            "Las variables básicas deben tener 0 en la fila objetivo"
            + (":" if operaciones_z else "; ya lo cumplen, no hay operaciones que hacer."),
            *operaciones_z,
            f"Solución básica factible de partida: Z = {numero(valor_z())}.",
        ]
        pasos.append(
            Paso(
                indice=len(pasos) + 1,
                titulo="Inicio de la Fase II" if hay_artificiales else "Preparar la fila objetivo",
                explicacion="\n".join(partes_ii),
                estado=estado(),
            )
        )

        # ================================================================ Fase II
        resultado = self._iterar(
            tabla,
            pasos,
            estado=estado,
            valor=valor_z,
            etiqueta_z=etiqueta_z,
            obj="Z",
            prefijo="Fase II · ",
            recorrido=recorrido,
            n=n,
        )
        degenerada = degenerada or resultado.degenerada
        if resultado.no_acotada is not None:
            mensajes.append(
                "Solución no acotada: la función objetivo puede mejorar indefinidamente "
                f"aumentando {tabla.nombres[resultado.no_acotada]}."
            )
            return Solucion(
                tipo=TipoSolucion.NO_ACOTADA,
                valores={
                    "iteraciones": iter_1 + resultado.iteraciones,
                    "iteraciones_fase1": iter_1,
                    "columna_no_acotada": tabla.nombres[resultado.no_acotada],
                },
                objetivo=None,
                pasos=pasos,
                mensajes=mensajes,
            )

        # ---- Tabla óptima
        valores = tabla.valores()
        x = valores[:n]
        alternativos = [
            tabla.nombres[j]
            for j in range(tabla.n_columnas)
            if j not in tabla.base and tabla.filas[0][j] == 0
        ]
        if any(valores[j] == 0 for j in tabla.base):
            degenerada = True
        holguras = tuple(self._holgura(p.restricciones[k], x) for k in range(m))
        etiquetas_h: list[str | None] = [
            nombre_s(k)
            if p.restricciones[k].relacion is Relacion.MENOR_IGUAL
            else nombre_e(k)
            if p.restricciones[k].relacion is Relacion.MAYOR_IGUAL
            else None
            for k in range(m)
        ]
        sombra = self._precios_sombra(
            m, origen, a0, tabla.base, costos, normalizadas, signo, n_base
        )
        z = valor_z()
        pasos.append(
            self._paso_optimo(
                len(pasos) + 1,
                p,
                tabla,
                normalizadas,
                x,
                holguras,
                sombra,
                z,
                alternativos,
                degenerada,
                etiqueta_z,
                estado(),
                etiquetas_h,
            )
        )
        if redundantes:
            mensajes.append(
                "Restricciones redundantes eliminadas: "
                + ", ".join(str(k) for k in redundantes)
                + "."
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
                "x": tuple(x),
                "holguras": holguras,
                "precios_sombra": sombra,
                "base": tuple(tabla.nombres[j] for j in tabla.base),
                "degenerada": degenerada,
                "optimos_alternativos": alternativos,
                "redundantes": redundantes,
                "iteraciones": iter_1 + resultado.iteraciones,
                "iteraciones_fase1": iter_1,
                "w_fase1": Fraction(0),
            },
            objetivo=z,
            pasos=pasos,
            mensajes=mensajes,
        )

    # ------------------------------------------------------------------ cálculos
    @staticmethod
    def _holgura(restriccion: Restriccion, x: list[Fraction]) -> Fraction:
        """Holgura (≤), exceso (≥) o 0 (=) de la restricción original en el punto ``x``."""
        lado = sum((c * v for c, v in zip(restriccion.coeficientes, x, strict=True)), Fraction(0))
        if restriccion.relacion is Relacion.MENOR_IGUAL:
            return restriccion.lado_derecho - lado
        if restriccion.relacion is Relacion.MAYOR_IGUAL:
            return lado - restriccion.lado_derecho
        return Fraction(0)

    @staticmethod
    def _precios_sombra(
        m: int,
        origen: list[int],
        a0: list[list[Fraction]],
        base: list[int],
        costos: list[Fraction],
        normalizadas: list[Normalizada],
        signo: int,
        n_base: int,
    ) -> tuple[Fraction, ...]:
        """Precios sombra ``y = c_B B⁻¹`` resueltos con la base final (exacto).

        ``B`` se arma con las columnas básicas de la forma estándar original, así que también
        funciona para igualdades, cuya artificial ya no está en la tabla. Una restricción
        redundante (eliminada) tiene precio sombra 0.
        """
        n = len(costos)
        c_b = [costos[j] if j < n else Fraction(0) for j in base]
        matriz = [[a0[k][j] for k in origen] for j in base]  # B transpuesta
        y = resolver_sistema(matriz, c_b)
        sombra = [Fraction(0)] * m
        for pos, k in enumerate(origen):
            sombra[k] = signo * (-1 if normalizadas[k][3] else 1) * y[pos]
        return tuple(sombra)

    # ------------------------------------------------------------------ textos
    def _paso_inicial_dos_fases(
        self,
        p: ProblemaLineal,
        normalizadas: list[Normalizada],
        col_h: dict[int, int],
        col_a: dict[int, int],
        estado: dict[str, object],
        nombres: list[str],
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
        lineas += [f"   {', '.join(xs)} ≥ 0", "", "Forma estándar (RF-11):"]
        if not p.maximizar:
            lineas.append(
                f"   Minimizar Z equivale a maximizar Z′ = −Z = "
                f"{polinomio([-c for c in p.objetivo], xs)}; al final Z = −Z′."
            )
        for k, (_, _, _, volteada) in enumerate(normalizadas):
            if volteada:
                lineas.append(
                    f"   La restricción ({k + 1}) se multiplicó por {MENOS}1 para que su lado "
                    "derecho sea no negativo (el sentido de la desigualdad se invirtió)."
                )
        for k, (coef, rel, b, _) in enumerate(normalizadas):
            terminos = [*coef]
            nom = list(xs)
            if k in col_h:
                terminos.append(Fraction(1) if rel is Relacion.MENOR_IGUAL else Fraction(-1))
                nom.append(nombres[col_h[k]])
            if k in col_a:
                terminos.append(Fraction(1))
                nom.append(nombres[col_a[k]])
            lineas.append(f"   ({k + 1}) {polinomio(terminos, nom)} = {numero(b)}")
        agregadas = []
        holguras = [nombres[col_h[k]] for k in col_h if normalizadas[k][1] is Relacion.MENOR_IGUAL]
        excesos = [nombres[col_h[k]] for k in col_h if normalizadas[k][1] is Relacion.MAYOR_IGUAL]
        artificiales = [nombres[j] for j in col_a.values()]
        if holguras:
            agregadas.append(f"holgura {', '.join(holguras)} (restricciones ≤)")
        if excesos:
            agregadas.append(f"exceso {', '.join(excesos)} (restricciones ≥, se restan)")
        if artificiales:
            agregadas.append(
                f"artificial {', '.join(artificiales)} (restricciones ≥ e =, sin variable básica "
                "inicial)"
            )
        lineas.append("Variables agregadas: " + "; ".join(agregadas) + ".")
        if artificiales:
            suma_a = polinomio([Fraction(1)] * len(artificiales), artificiales)
            lineas.append(
                f"Fase I: minimizar W = {suma_a}. Si el mínimo es W* = 0 el problema es factible "
                "y la Fase II optimiza Z desde esa base; si W* > 0 es infactible."
            )
            base_ini = ", ".join(
                f"{nombres[col_a[k] if k in col_a else col_h[k]]} = {numero(normalizadas[k][2])}"
                for k in range(m)
            )
            w0 = sum((normalizadas[k][2] for k in col_a), Fraction(0))
            lineas.append(f"Base inicial: {base_ini}; no básicas: las demás = 0. W = {numero(w0)}.")
        else:
            lineas.append(
                "Todas las restricciones son ≤ con lado derecho no negativo: no se necesitan "
                "variables artificiales. Se omite la Fase I y se pasa directamente a la Fase II "
                "(equivale al Simplex)."
            )
            base_ini = ", ".join(
                f"{nombres[col_h[k]]} = {numero(normalizadas[k][2])}" for k in range(m)
            )
            lineas.append(f"Base inicial: {base_ini}; no básicas: las demás = 0. Z = 0.")
        return Paso(
            indice=1,
            titulo="Problema y forma estándar",
            explicacion="\n".join(lineas),
            estado=estado,
        )
