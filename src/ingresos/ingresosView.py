from tabulate import tabulate

from util.unexpectedException import UnexpectedException
from util.validation import ValidationError, validate_month
from .ingresosModel import ingresosModel, TIPOS_CLIENTE


class Cancelado(Exception):
    """El usuario ha cancelado la consulta."""


class ingresosView:
    def __init__(self, db_name="CompanyDB.db"):
        self.model = ingresosModel(db_name)

    def run(self):
        try:
            self.consultar()
        except Cancelado:
            print("Operación cancelada.")
        except UnexpectedException:
            print("Error de acceso a la base de datos. Inténtelo de nuevo.\n")

    def consultar(self):
        print("\n==========================================")
        print("   CONSULTAR INGRESOS DE LAS ACTIVIDADES")
        print("==========================================")
        print("Indique los filtros (Enter para omitirlo, 'c' para cancelar).")

        desde, hasta = self._pedir_periodo()
        tipo = self._pedir_tipo_cliente()

        resumen = self.model.resumen_ingresos(desde, hasta, tipo)
        self._mostrar(resumen, desde, hasta, tipo)

    # ---------- Lectura de filtros ----------

    @staticmethod
    def _leer(mensaje):
        texto = input(mensaje).strip()
        if texto.lower() == 'c':
            raise Cancelado()
        return texto

    def _pedir_mes(self, mensaje):
        while True:
            texto = self._leer(mensaje)
            if not texto:
                return None
            try:
                return validate_month(texto)
            except ValidationError as e:
                print(f"  {e}")

    def _pedir_periodo(self):
        meses = self.model.listar_meses()
        disponibles = ", ".join(f"{m['anio']}-{m['mes']:02d}" for m in meses) or "ninguno"
        print(f"Meses con remesa emitida: {disponibles}")
        while True:
            desde = self._pedir_mes("Desde el mes (AAAA-MM): ")
            hasta = self._pedir_mes("Hasta el mes (AAAA-MM): ")
            if desde is not None and hasta is not None and hasta < desde:
                print("  El mes final no puede ser anterior al mes inicial.")
                continue
            return desde, hasta

    def _pedir_tipo_cliente(self):
        print("Tipo de cliente:")
        for n, tipo in enumerate(TIPOS_CLIENTE, start=1):
            print(f"  {n}. {tipo.capitalize()}")
        while True:
            texto = self._leer("Seleccione una opción: ")
            if not texto:
                return None
            if texto.isdigit() and 1 <= int(texto) <= len(TIPOS_CLIENTE):
                return TIPOS_CLIENTE[int(texto) - 1]
            print(f"  La opción debe estar entre 1 y {len(TIPOS_CLIENTE)}.")

    # ---------- Resultado ----------

    @staticmethod
    def _describir_filtros(desde, hasta, tipo):
        periodo_desde = f"{desde[0]}-{desde[1]:02d}" if desde else "inicio"
        periodo_hasta = f"{hasta[0]}-{hasta[1]:02d}" if hasta else "actualidad"
        cliente = tipo.capitalize() if tipo else "Todos"
        return f"Periodo: {periodo_desde} a {periodo_hasta} | Tipo de cliente: {cliente}"

    def _mostrar(self, resumen, desde, hasta, tipo):
        print(f"\n{self._describir_filtros(desde, hasta, tipo)}")
        if not resumen:
            print("No hay ingresos registrados con esos filtros.\n")
            return

        filas = [[pos, f["actividad"], f["num_recibos"], f"{f['ingresos']:.2f} €",
                  f"{f['pendiente']:.2f} €", f"{f['devuelto']:.2f} €"]
                 for pos, f in enumerate(resumen, start=1)]
        print(tabulate(filas, headers=["#", "Actividad", "Recibos", "Ingresos (cobrado)",
                                       "Pendiente de cobro", "Devuelto"],
                       tablefmt="grid"))

        totales = self.model.calcular_totales(resumen)
        print(f"\nTotal ingresado      : {totales['ingresos']:.2f} €")
        print(f"Pendiente de cobro   : {totales['pendiente']:.2f} €")
        print(f"Total devuelto       : {totales['devuelto']:.2f} €\n")
