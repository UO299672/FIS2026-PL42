from tabulate import tabulate

from util.unexpectedException import UnexpectedException
from util.validation import ValidationError, validate_month
from remesa.remesaModel import MESES
from .recibosModel import recibosModel, ESTADOS_RECIBO


class Cancelado(Exception):
    """El usuario ha cancelado la consulta."""


class recibosView:
    def __init__(self, db_name="CompanyDB.db"):
        self.model = recibosModel(db_name)

    def run(self):
        try:
            self.consultar()
        except Cancelado:
            print("Operación cancelada.")
        except UnexpectedException:
            print("Error de acceso a la base de datos. Inténtelo de nuevo.\n")

    def consultar(self):
        print("\n==========================================")
        print("        CONSULTAR RECIBOS EMITIDOS")
        print("==========================================")
        print("Indique los filtros (Enter para omitirlo, 'c' para cancelar).")

        anio, mes = self._pedir_mes()
        id_actividad = self._pedir_actividad()
        persona = self._leer("DNI/NIE o nombre de la persona: ") or None
        estado = self._pedir_opcion("Estados del recibo:", [e.capitalize() for e in ESTADOS_RECIBO])
        if estado is not None:
            estado = ESTADOS_RECIBO[estado]

        recibos = self.model.buscar_recibos(anio, mes, id_actividad, persona, estado)
        self._mostrar(recibos)

    # ---------- Lectura de filtros ----------

    @staticmethod
    def _leer(mensaje):
        texto = input(mensaje).strip()
        if texto.lower() == 'c':
            raise Cancelado()
        return texto

    def _pedir_mes(self):
        meses = self.model.listar_meses()
        disponibles = ", ".join(f"{m['anio']}-{m['mes']:02d}" for m in meses) or "ninguno"
        print(f"Meses con remesa emitida: {disponibles}")
        while True:
            texto = self._leer("Mes (AAAA-MM): ")
            if not texto:
                return None, None
            try:
                return validate_month(texto)
            except ValidationError as e:
                print(f"  {e}")

    def _pedir_actividad(self):
        actividades = self.model.listar_actividades()
        indice = self._pedir_opcion("Actividades con recibos:", [a["actividad"] for a in actividades])
        return None if indice is None else actividades[indice]["id_actividad"]

    def _pedir_opcion(self, titulo, opciones):
        """Muestra las opciones numeradas y devuelve el índice elegido (o None si se omite)."""
        if not opciones:
            return None
        print(titulo)
        for n, opcion in enumerate(opciones, start=1):
            print(f"  {n}. {opcion}")
        while True:
            texto = self._leer("Seleccione una opción: ")
            if not texto:
                return None
            if texto.isdigit() and 1 <= int(texto) <= len(opciones):
                return int(texto) - 1
            print(f"  La opción debe estar entre 1 y {len(opciones)}.")

    # ---------- Resultado ----------

    def _mostrar(self, recibos):
        if not recibos:
            print("\nNo se han encontrado recibos con esos filtros.\n")
            return

        filas = [[r["id_recibo"], f"{r['nombre']} ({r['dni_nie']})", r["actividad"],
                  f"{r['importe']:.2f} €", r["fecha_emision"], r["estado"].capitalize()]
                 for r in recibos]
        print()
        print(tabulate(filas, headers=["Nº recibo", "Persona", "Actividad", "Importe", "Fecha", "Estado"],
                       tablefmt="grid"))

        totales = self.model.calcular_totales(recibos)
        print(f"\nRecibos encontrados : {len(recibos)}")
        print(f"Importe emitido     : {totales['emitido']:.2f} €")
        print(f"Importe cobrado     : {totales['cobrado']:.2f} €")
        print(f"Importe devuelto    : {totales['devuelto']:.2f} €\n")
