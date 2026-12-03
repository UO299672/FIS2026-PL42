import os
from dataclasses import dataclass, field
from datetime import datetime

from util.database import Database
from util.paths import OUTPUT_DIR
from remesa.remesaModel import MESES

RESULTADOS_VALIDOS = ("cobrado", "devuelto")
SEPARADOR = ";"
FORMATO_FECHA = "%Y-%m-%d"


class FicheroNoValido(Exception):
    """El fichero de resultados no existe o no se puede leer."""


@dataclass
class LineaResultado:
    """Una línea del fichero de resultados ya interpretada."""
    num_linea: int
    texto: str
    id_recibo: int | None = None
    resultado: str | None = None
    fecha: str | None = None
    motivo: str | None = None
    importe: float = 0.0
    errores: list[str] = field(default_factory=list)

    @property
    def valida(self) -> bool:
        return not self.errores


@dataclass
class ResumenImportacion:
    cobrados: int
    devueltos: int
    rechazadas: int
    importe_cobrado: float
    importe_devuelto: float
    pendientes: int
    importe_pendiente: float


class resultadosModel:
    def __init__(self, db_name="CompanyDB.db"):
        self.db = Database(db_name)

    # ---------- Consultas ----------

    def listar_remesas(self):
        """Remesas emitidas con el número de recibos y cuántos siguen pendientes ('emitido')."""
        return self.db.executeQuery("""
            SELECT re.id_remesa, re.anio, re.mes, re.fecha_emision,
                   COUNT(r.id_recibo) AS recibos,
                   COALESCE(SUM(CASE WHEN r.estado = 'emitido' THEN 1 END), 0) AS pendientes
            FROM Remesa re
            LEFT JOIN Recibo r ON r.id_remesa = re.id_remesa
            GROUP BY re.id_remesa
            ORDER BY re.anio, re.mes
        """)

    def _recibos_por_id(self, ids):
        if not ids:
            return {}
        marcas = ",".join("?" * len(ids))
        filas = self.db.executeQuery(
            f"SELECT id_recibo, id_remesa, importe, fecha_emision, estado FROM Recibo WHERE id_recibo IN ({marcas})",
            *ids)
        return {f["id_recibo"]: f for f in filas}

    def pendiente_remesa(self, id_remesa: int):
        """Número e importe de los recibos de la remesa que siguen como 'emitido'."""
        fila = self.db.executeQuery("""
            SELECT COUNT(*) AS recibos, COALESCE(SUM(importe), 0) AS importe
            FROM Recibo WHERE id_remesa = ? AND estado = 'emitido'
        """, id_remesa)[0]
        return fila["recibos"], fila["importe"]

    # ---------- Fichero ----------

    @staticmethod
    def nombre_fichero_defecto(mes: int) -> str:
        return os.path.join(OUTPUT_DIR, f"resultado_{MESES[mes - 1]}.txt")

    @staticmethod
    def resolver_ruta(ruta: str) -> str:
        """Admite rutas absolutas, relativas (p. ej. doc/resultado_octubre.txt) o solo el nombre de un fichero de outputs."""
        ruta = ruta.strip().strip('"').strip("'")
        if not os.path.isabs(ruta) and not os.path.exists(ruta):
            en_outputs = os.path.join(OUTPUT_DIR, ruta)
            if os.path.exists(en_outputs):
                return en_outputs
        return ruta

    @staticmethod
    def leer_fichero(ruta: str) -> list[tuple[int, str]]:
        """Devuelve las líneas no vacías del fichero junto con su número de línea."""
        if not os.path.isfile(ruta):
            raise FicheroNoValido(
                f"No se encuentra el fichero '{ruta}'.\n"
                "  Indique la ruta del fichero que ha devuelto el banco (p. ej. doc/resultado_octubre.txt)\n"
                "  o cópielo en la carpeta outputs.")
        try:
            with open(ruta, "r", encoding="utf-8-sig") as f:
                return [(n, linea.strip()) for n, linea in enumerate(f, start=1) if linea.strip()]
        except (OSError, UnicodeDecodeError) as e:
            raise FicheroNoValido(f"No se puede leer el fichero '{ruta}': {e}") from e

    # ---------- Validación ----------

    @staticmethod
    def _interpretar(num_linea: int, texto: str) -> LineaResultado:
        """Separa los campos de la línea y comprueba su formato (sin consultar la base de datos)."""
        linea = LineaResultado(num_linea, texto)
        campos = [c.strip() for c in texto.split(SEPARADOR)]
        if len(campos) < 3 or len(campos) > 4:
            linea.errores.append(
                "Formato incorrecto: se esperaba 'nº recibo;resultado;fecha[;motivo]'.")
            return linea

        num, resultado, fecha = campos[0], campos[1].lower(), campos[2]
        linea.motivo = campos[3] if len(campos) == 4 and campos[3] else None

        if num.isdigit():
            linea.id_recibo = int(num)
        else:
            linea.errores.append(f"El número de recibo '{num}' no es válido.")

        if resultado in RESULTADOS_VALIDOS:
            linea.resultado = resultado
        else:
            linea.errores.append(f"Resultado '{campos[1]}' no válido: debe ser 'cobrado' o 'devuelto'.")

        try:
            linea.fecha = datetime.strptime(fecha, FORMATO_FECHA).strftime(FORMATO_FECHA)
        except ValueError:
            linea.errores.append(f"La fecha '{fecha}' no tiene un formato correcto (AAAA-MM-DD).")

        if linea.resultado == "devuelto" and not linea.motivo:
            linea.errores.append("Un recibo devuelto debe indicar el motivo de la devolución.")
        if linea.resultado == "cobrado":
            linea.motivo = None  # el motivo solo tiene sentido en las devoluciones
        return linea

    def validar(self, id_remesa: int, lineas_fichero: list[tuple[int, str]]) -> list[LineaResultado]:
        """
        Valida todas las líneas del fichero sin modificar nada en la base de datos.
        Cada línea queda con la lista de motivos por los que se rechaza (vacía si es correcta).
        """
        lineas = [self._interpretar(n, texto) for n, texto in lineas_fichero]

        apariciones = {}
        for l in lineas:
            if l.id_recibo is not None:
                apariciones[l.id_recibo] = apariciones.get(l.id_recibo, 0) + 1

        recibos = self._recibos_por_id(list(apariciones))

        for l in lineas:
            if l.id_recibo is None:
                continue
            recibo = recibos.get(l.id_recibo)
            if recibo is None:
                l.errores.append(f"El recibo {l.id_recibo} no corresponde a ningún recibo emitido por el centro.")
                continue
            l.importe = recibo["importe"]
            if recibo["id_remesa"] != id_remesa:
                l.errores.append(f"El recibo {l.id_recibo} no pertenece a la remesa seleccionada.")
            if apariciones[l.id_recibo] > 1:
                l.errores.append(f"El recibo {l.id_recibo} aparece repetido en el fichero.")
            if recibo["estado"] != "emitido":
                l.errores.append(
                    f"El recibo {l.id_recibo} ya fue procesado en una importación anterior (estado '{recibo['estado']}').")
            if l.fecha is not None and l.fecha < recibo["fecha_emision"]:
                l.errores.append(
                    f"La fecha {l.fecha} es anterior a la emisión del recibo ({recibo['fecha_emision']}).")
        return lineas

    # ---------- Aplicación ----------

    def aplicar(self, id_remesa: int, lineas: list[LineaResultado]) -> ResumenImportacion:
        """Aplica en una única transacción los resultados de las líneas válidas y devuelve el resumen."""
        validas = [l for l in lineas if l.valida]
        sentencias = [(
            """UPDATE Recibo SET estado = ?, fecha_resultado = ?, motivo_devolucion = ?
               WHERE id_recibo = ? AND estado = 'emitido'""",
            (l.resultado, l.fecha, l.motivo, l.id_recibo)) for l in validas]
        if sentencias:
            self.db.executeTransaction(sentencias)

        cobrados = [l for l in validas if l.resultado == "cobrado"]
        devueltos = [l for l in validas if l.resultado == "devuelto"]
        pendientes, importe_pendiente = self.pendiente_remesa(id_remesa)
        return ResumenImportacion(
            cobrados=len(cobrados),
            devueltos=len(devueltos),
            rechazadas=len(lineas) - len(validas),
            importe_cobrado=sum(l.importe for l in cobrados),
            importe_devuelto=sum(l.importe for l in devueltos),
            pendientes=pendientes,
            importe_pendiente=importe_pendiente,
        )
