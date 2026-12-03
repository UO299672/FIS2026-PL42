import csv
import os
import re
from datetime import datetime

from util.database import Database
from util.validation import ValidationError, validate_time
from calendario.calendarioModel import _normalizar

SEPARADOR = ";"
COLUMNAS = ["dni_nie", "nombre", "actividad", "nivel", "dia",
            "hora_inicio", "hora_fin", "estado", "fecha_solicitud"]
OBLIGATORIAS = [c for c in COLUMNAS if c != "nivel"]
ESTADOS = ["confirmada", "en espera", "cancelada"]
ESTADO_CONFIRMADA = "confirmada"
ESTADO_CANCELADA = "cancelada"

# Las personas que no existen en el sistema se crean como no socios (el CSV no informa del tipo)
TIPO_PERSONA_NUEVA = "no socio"

FORMATO_HORA = "HH:MM"
FORMATO_FECHA_HORA = "YYYY-MM-DD HH:MM:SS"


def inconsistencia(linea, columna, motivo):
    return {"linea": linea, "columna": columna, "motivo": motivo}


def validar_hora(valor: str) -> bool:
    """HH:MM estricto (dos dígitos en cada parte) y hora real."""
    if not re.fullmatch(r"\d{2}:\d{2}", valor):
        return False
    try:
        validate_time(valor)
    except ValidationError:
        return False
    return True


def validar_fecha_hora(valor: str) -> bool:
    """YYYY-MM-DD HH:MM:SS estricto y fecha/hora reales."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", valor):
        return False
    try:
        datetime.strptime(valor, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return False
    return True


def validar_dia(valor: str) -> bool:
    return valor.isdigit() and 1 <= int(valor) <= 7


def validar_anio(valor: str) -> bool:
    return bool(re.fullmatch(r"\d{4}", valor.strip()))


def temporada_desde_nombre(ruta: str):
    """
    Deduce la temporada a partir del nombre del fichero (p. ej. inscripciones_2025_2026.csv).
    Devuelve (año de inicio, etiqueta) -> (2025, '2025/2026'), o None si el nombre no la indica.
    Si el nombre contiene dos años deben ser consecutivos.
    """
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    coincidencia = re.search(r"(?<!\d)(\d{4})(?:[_\-/](\d{4}))?(?!\d)", nombre)
    if not coincidencia:
        return None
    inicio = int(coincidencia.group(1))
    fin = coincidencia.group(2)
    if fin is None:
        return inicio, str(inicio)
    if int(fin) != inicio + 1:
        return None
    return inicio, f"{inicio}/{fin}"


def descartadas_por_linea(inconsistencias):
    """Agrupa las inconsistencias por línea: una entrada {'linea', 'motivo'} por cada fila descartada."""
    por_linea = {}
    for i in inconsistencias:
        motivo = i["motivo"] if i["columna"] == "-" else f"{i['columna']}: {i['motivo']}"
        por_linea.setdefault(i["linea"], []).append(motivo)
    return [{"linea": linea, "motivo": "; ".join(motivos)} for linea, motivos in sorted(por_linea.items())]


class importacionModel:
    """Valida un fichero CSV de inscripciones de una temporada anterior e importa sus filas correctas."""

    def __init__(self, db_name="CompanyDB.db"):
        self.db = Database(db_name)

    def analizar_fichero(self, ruta: str):
        """
        Lee y valida el fichero. Devuelve (filas leídas, filas válidas, inconsistencias):
          - filas válidas: lista de (línea, datos) de las filas sin ninguna inconsistencia
          - inconsistencias: lista de diccionarios con 'linea', 'columna' y 'motivo'
        No modifica la base de datos.
        Lanza ValidationError / OSError si el fichero no se puede leer.
        """
        try:
            with open(ruta, "r", encoding="utf-8-sig", newline="") as fichero:
                lector = csv.reader(fichero, delimiter=SEPARADOR)
                return self._validar(lector)
        except UnicodeDecodeError as error:
            raise ValidationError("El fichero no está codificado en UTF-8.") from error
        except csv.Error as error:
            raise ValidationError(f"El fichero no es un CSV válido: {error}") from error

    def _validar(self, lector):
        cabecera = next(lector, None)
        if cabecera is None:
            return 0, [], [inconsistencia(1, "-", "el fichero está vacío")]

        cabecera = [c.strip().lower() for c in cabecera]
        faltan = [c for c in COLUMNAS if c not in cabecera]
        if faltan:
            return 0, [], [inconsistencia(1, c, "falta la columna en la cabecera") for c in faltan]

        indice = {c: cabecera.index(c) for c in COLUMNAS}
        inconsistencias = []
        filas_datos = []   # (línea, datos) de las filas con el número de columnas correcto
        vistas = {}        # clave de inscripción -> primera línea en la que aparece
        filas = 0

        for fila in lector:
            if not any(campo.strip() for campo in fila):
                continue  # línea en blanco
            linea = lector.line_num
            filas += 1
            if len(fila) != len(cabecera):
                inconsistencias.append(inconsistencia(
                    linea, "-", f"número de columnas incorrecto (se esperaban {len(cabecera)}, hay {len(fila)})"))
                continue
            datos = {c: fila[indice[c]].strip() for c in COLUMNAS}
            filas_datos.append((linea, datos))
            inconsistencias += self._validar_fila(linea, datos)
            inconsistencias += self._comprobar_repetida(linea, datos, vistas)

        inconsistencias.sort(key=lambda i: i["linea"])
        con_error = {i["linea"] for i in inconsistencias}
        validas = [(linea, datos) for linea, datos in filas_datos if linea not in con_error]
        return filas, validas, inconsistencias

    @staticmethod
    def _validar_fila(linea, datos):
        errores = []

        # Campos obligatorios vacíos
        for columna in OBLIGATORIAS:
            if not datos[columna]:
                errores.append(inconsistencia(linea, columna, "campo obligatorio vacío"))

        # Datos incorrectos (solo si el campo no está vacío; el vacío ya se ha informado)
        horas_validas = {}
        for columna in ("hora_inicio", "hora_fin"):
            valor = datos[columna]
            if valor:
                horas_validas[columna] = validar_hora(valor)
                if not horas_validas[columna]:
                    errores.append(inconsistencia(linea, columna,
                                                  f"formato de hora no válido '{valor}' (debe ser {FORMATO_HORA})"))
        if horas_validas.get("hora_inicio") and horas_validas.get("hora_fin") \
                and datos["hora_inicio"] >= datos["hora_fin"]:
            errores.append(inconsistencia(linea, "hora_inicio",
                                          f"la hora de inicio ({datos['hora_inicio']}) no es anterior "
                                          f"a la de fin ({datos['hora_fin']})"))

        if datos["fecha_solicitud"] and not validar_fecha_hora(datos["fecha_solicitud"]):
            errores.append(inconsistencia(linea, "fecha_solicitud",
                                          f"formato de fecha no válido '{datos['fecha_solicitud']}' "
                                          f"(debe ser {FORMATO_FECHA_HORA})"))

        if datos["dia"] and not validar_dia(datos["dia"]):
            errores.append(inconsistencia(linea, "dia",
                                          f"día fuera de rango '{datos['dia']}' (debe ser un entero de 1 a 7)"))

        if datos["estado"] and datos["estado"] not in ESTADOS:
            errores.append(inconsistencia(linea, "estado",
                                          f"estado desconocido '{datos['estado']}' "
                                          f"(debe ser {', '.join(ESTADOS)})"))
        return errores

    @staticmethod
    def _comprobar_repetida(linea, datos, vistas):
        """Una misma persona no puede estar inscrita (sin cancelar) dos veces en la misma actividad."""
        if datos["estado"].lower() == ESTADO_CANCELADA:
            return []
        campos = [datos["dni_nie"], datos["actividad"], datos["nivel"], datos["dia"],
                  datos["hora_inicio"], datos["hora_fin"]]
        # Sin DNI/NIE o sin los datos de la actividad no se puede identificar la inscripción
        if not all(campos[i] for i in (0, 1, 3, 4, 5)):
            return []
        clave = tuple(_normalizar(c) for c in campos)
        if clave in vistas:
            return [inconsistencia(linea, "dni_nie",
                                   f"inscripción repetida: {datos['dni_nie']} ya está inscrita en la misma "
                                   f"actividad (línea {vistas[clave]})")]
        vistas[clave] = linea
        return []


    def existe_temporada(self, anio: int) -> bool:
        return bool(self.db.executeQuery("SELECT 1 FROM Oferta WHERE anio = ?", anio))

    def importar(self, anio: int, filas):
        """
        Importa las filas (lista de (línea, datos), ya validadas) en la temporada indicada.
        Se hace en una única transacción: si falla algo no se guarda nada.
        - Si la temporada no existe se crea; si existe se reutiliza.
        - Las personas, categorías y actividades que no existen se crean asociadas a la oferta de esa temporada.
        - Se descartan las inscripciones (no canceladas) que ya existen en la temporada.
        Devuelve un resumen con las filas importadas y descartadas y lo que se ha creado.
        """
        plazas = self._confirmadas_por_actividad(filas)
        resumen = {"importadas": 0, "descartadas": [], "temporada_creada": False,
                   "personas_creadas": 0, "categorias_creadas": 0, "actividades_creadas": 0}

        with self.db.transaction() as curs:
            curs.execute("SELECT id_oferta FROM Oferta WHERE anio = ?", (anio,))
            oferta = curs.fetchone()
            if oferta:
                id_oferta = oferta["id_oferta"]
            else:
                curs.execute("INSERT INTO Oferta (anio) VALUES (?)", (anio,))
                id_oferta = curs.lastrowid
                resumen["temporada_creada"] = True

            curs.execute("SELECT id_categoria, nombre FROM Categoria")
            categorias = {_normalizar(f["nombre"]): f["id_categoria"] for f in curs.fetchall()}

            curs.execute("SELECT id_persona, dni_nie FROM Persona")
            personas = {f["dni_nie"].upper(): f["id_persona"] for f in curs.fetchall()}

            curs.execute("SELECT id_actividad, id_categoria, nivel, dia_actividad, hora_inicio, hora_fin "
                         "FROM Actividad WHERE id_oferta = ? ORDER BY id_actividad", (id_oferta,))
            actividades = {}
            for f in curs.fetchall():
                clave = (f["id_categoria"], _normalizar(f["nivel"] or ""), f["dia_actividad"],
                         f["hora_inicio"], f["hora_fin"])
                actividades.setdefault(clave, f["id_actividad"])

            curs.execute("SELECT i.id_persona, i.id_actividad FROM Inscripcion i "
                         "JOIN Actividad a ON a.id_actividad = i.id_actividad "
                         "WHERE a.id_oferta = ? AND i.estado <> ?", (id_oferta, ESTADO_CANCELADA))
            inscritas = {(f["id_persona"], f["id_actividad"]) for f in curs.fetchall()}

            for linea, d in filas:
                # Categoría
                clave_categoria = _normalizar(d["actividad"])
                id_categoria = categorias.get(clave_categoria)
                if id_categoria is None:
                    curs.execute("INSERT INTO Categoria (nombre) VALUES (?)", (d["actividad"],))
                    id_categoria = categorias[clave_categoria] = curs.lastrowid
                    resumen["categorias_creadas"] += 1

                # Persona
                dni = d["dni_nie"].upper()
                id_persona = personas.get(dni)
                if id_persona is None:
                    curs.execute("INSERT INTO Persona (dni_nie, nombre, tipo, numero_socio) VALUES (?, ?, ?, NULL)",
                                 (dni, d["nombre"], TIPO_PERSONA_NUEVA))
                    id_persona = personas[dni] = curs.lastrowid
                    resumen["personas_creadas"] += 1

                # Actividad de la oferta de la temporada
                dia = int(d["dia"])
                clave_actividad = (id_categoria, _normalizar(d["nivel"]), dia, d["hora_inicio"], d["hora_fin"])
                id_actividad = actividades.get(clave_actividad)
                if id_actividad is None:
                    clave_plazas = (clave_categoria, _normalizar(d["nivel"]), dia, d["hora_inicio"], d["hora_fin"])
                    curs.execute(
                        "INSERT INTO Actividad (id_oferta, id_categoria, id_instalacion, nivel, hora_inicio, "
                        "hora_fin, dia_actividad, plazas) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)",
                        (id_oferta, id_categoria, d["nivel"] or None, d["hora_inicio"], d["hora_fin"], dia,
                         plazas[clave_plazas]))
                    id_actividad = actividades[clave_actividad] = curs.lastrowid
                    resumen["actividades_creadas"] += 1

                # Inscripción (las canceladas se importan siempre; no ocupan plaza)
                if d["estado"] != ESTADO_CANCELADA:
                    if (id_persona, id_actividad) in inscritas:
                        resumen["descartadas"].append({
                            "linea": linea,
                            "motivo": f"dni_nie: {d['dni_nie']} ya tiene una inscripción en esa actividad "
                                      f"en la temporada {anio}"})
                        continue
                    inscritas.add((id_persona, id_actividad))
                curs.execute("INSERT INTO Inscripcion (id_persona, id_actividad, estado, fecha_solicitud) "
                             "VALUES (?, ?, ?, ?)", (id_persona, id_actividad, d["estado"], d["fecha_solicitud"]))
                resumen["importadas"] += 1

        return resumen

    @staticmethod
    def _confirmadas_por_actividad(filas):
        """Plazas de las actividades nuevas: número de inscripciones confirmadas que aparecen en el fichero."""
        plazas = {}
        for _, d in filas:
            clave = (_normalizar(d["actividad"]), _normalizar(d["nivel"]), int(d["dia"]),
                     d["hora_inicio"], d["hora_fin"])
            plazas[clave] = plazas.get(clave, 0) + (1 if d["estado"] == ESTADO_CONFIRMADA else 0)
        return plazas


    @staticmethod
    def guardar_constancia(ruta_csv: str, descartadas):
        """
        Deja constancia de las filas descartadas en un fichero <nombre>_descartadas.csv junto al original.
        Devuelve la ruta creada, o None si no hay descartadas o no se ha podido escribir.
        """
        if not descartadas:
            return None
        base, _ = os.path.splitext(ruta_csv)
        ruta = f"{base}_descartadas.csv"
        try:
            with open(ruta, "w", encoding="utf-8-sig", newline="") as fichero:
                escritor = csv.writer(fichero, delimiter=SEPARADOR)
                escritor.writerow(["linea", "motivo"])
                for d in sorted(descartadas, key=lambda x: x["linea"]):
                    escritor.writerow([d["linea"], d["motivo"]])
        except OSError:
            return None
        return ruta
