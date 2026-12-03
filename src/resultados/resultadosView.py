from tabulate import tabulate

from util.unexpectedException import UnexpectedException
from remesa.remesaModel import MESES
from .resultadosModel import resultadosModel, FicheroNoValido


class Cancelado(Exception):
    """El usuario ha cancelado la importación."""


class resultadosView:
    def __init__(self, db_name="CompanyDB.db"):
        self.model = resultadosModel(db_name)

    def run(self):
        try:
            self.importar()
        except Cancelado:
            print("Operación cancelada. No se ha aplicado ningún cambio.")
        except UnexpectedException:
            print("Error de acceso a la base de datos. Inténtelo de nuevo.\n")

    def importar(self):
        print("\n==========================================")
        print("   IMPORTAR FICHERO DE RESULTADOS DEL BANCO")
        print("==========================================")

        remesa = self._pedir_remesa()
        if remesa is None:
            return
        lineas_fichero = self._pedir_fichero(remesa["mes"])

        lineas = self.model.validar(remesa["id_remesa"], lineas_fichero)
        validas = [l for l in lineas if l.valida]
        rechazadas = [l for l in lineas if not l.valida]

        print(f"\nLíneas leídas: {len(lineas)}  |  Correctas: {len(validas)}  |  Rechazadas: {len(rechazadas)}")
        self._mostrar_rechazadas(rechazadas)

        if validas and not self._confirmar(len(validas)):
            raise Cancelado()

        resumen = self.model.aplicar(remesa["id_remesa"], lineas)
        self._mostrar_resumen(remesa, resumen)

    # ---------- Entrada de datos ----------

    @staticmethod
    def _leer(mensaje):
        texto = input(mensaje).strip()
        if texto.lower() == 'c':
            raise Cancelado()
        return texto

    def _pedir_remesa(self):
        remesas = self.model.listar_remesas()
        if not remesas:
            print("No hay ninguna remesa emitida.")
            return None

        filas = [[n, f"{MESES[r['mes'] - 1].capitalize()} {r['anio']}", r["fecha_emision"],
                  r["recibos"], r["pendientes"]] for n, r in enumerate(remesas, start=1)]
        print(tabulate(filas, headers=["#", "Remesa", "Emitida", "Recibos", "Pendientes"], tablefmt="simple"))

        while True:
            texto = self._leer("Seleccione la remesa ('c' para cancelar): ")
            if texto.isdigit() and 1 <= int(texto) <= len(remesas):
                return remesas[int(texto) - 1]
            print(f"  La opción debe estar entre 1 y {len(remesas)}.")

    def _pedir_fichero(self, mes):
        defecto = self.model.nombre_fichero_defecto(mes)
        while True:
            texto = self._leer(f"Fichero de resultados (Enter = {defecto}): ") or defecto
            try:
                lineas = self.model.leer_fichero(self.model.resolver_ruta(texto))
            except FicheroNoValido as e:
                print(f"  {e}")
                continue
            if not lineas:
                print("  El fichero está vacío.")
                continue
            return lineas

    def _confirmar(self, n_validas):
        while True:
            texto = self._leer(f"¿Aplicar los resultados de las {n_validas} líneas correctas? (s/n): ").lower()
            if texto in ("s", "n"):
                return texto == "s"
            print("  Responda 's' o 'n'.")

    # ---------- Resultado ----------

    @staticmethod
    def _mostrar_rechazadas(rechazadas):
        if not rechazadas:
            return
        print("\nLíneas rechazadas (no se aplicarán):")
        filas = [[l.num_linea, l.texto, "\n".join(l.errores)] for l in rechazadas]
        print(tabulate(filas, headers=["Línea", "Contenido", "Motivo"], tablefmt="grid"))

    @staticmethod
    def _mostrar_resumen(remesa, r):
        print("\n==========================================")
        print(f"  RESUMEN IMPORTACIÓN {MESES[remesa['mes'] - 1].upper()} {remesa['anio']}")
        print("==========================================")
        print(f"Recibos cobrados   : {r.cobrados}")
        print(f"Recibos devueltos  : {r.devueltos}")
        print(f"Líneas rechazadas  : {r.rechazadas}")
        print(f"Importe cobrado    : {r.importe_cobrado:.2f} €")
        print(f"Importe devuelto   : {r.importe_devuelto:.2f} €")
        print(f"Importe pendiente  : {r.importe_pendiente:.2f} € ({r.pendientes} recibos siguen emitidos)\n")
