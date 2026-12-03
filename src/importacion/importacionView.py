import os

from tabulate import tabulate

from util.unexpectedException import UnexpectedException
from util.validation import ValidationError
from .importacionModel import (importacionModel, COLUMNAS, SEPARADOR, descartadas_por_linea,
                               temporada_desde_nombre, validar_anio)


class importacionView:
    def __init__(self, db_name="CompanyDB.db"):
        self.model = importacionModel(db_name)

    def run(self):
        try:
            self.importar_csv()
        except UnexpectedException:
            print("Se ha producido un error inesperado. No se ha importado ningún dato. Inténtelo de nuevo.\n")

    def importar_csv(self):
        print("\n==========================================")
        print("  IMPORTAR INSCRIPCIONES DESDE FICHERO CSV")
        print("==========================================")
        print(f"Formato: UTF-8, separador '{SEPARADOR}', una fila por inscripción.")
        print(f"Cabecera: {SEPARADOR.join(COLUMNAS)}")
        print("La temporada se toma del nombre del fichero (por ejemplo, inscripciones_2025_2026.csv).")

        ruta = input("\nRuta del fichero CSV ('c' para cancelar): ").strip().strip('"').strip("'")
        if ruta.lower() == 'c' or not ruta:
            print("Operación cancelada.\n")
            return
        if not os.path.isfile(ruta):
            print("No se ha encontrado ningún fichero en esa ruta.\n")
            return

        temporada = self._obtener_temporada(ruta)
        if temporada is None:
            print("Operación cancelada.\n")
            return
        anio, etiqueta = temporada

        # Validación previa (HU #36904): se hace siempre y de forma automática
        print(f"\nValidando el fichero para la temporada {etiqueta}...")
        try:
            leidas, validas, inconsistencias = self.model.analizar_fichero(ruta)
        except (ValidationError, OSError) as e:
            print(f"No se ha podido leer el fichero: {e}\n")
            return

        nombre = os.path.basename(ruta)
        self._mostrar_informe(nombre, leidas, inconsistencias)

        if inconsistencias:
            if not validas:
                print("No hay ninguna fila correcta que importar. Corrija el fichero e inténtelo de nuevo.\n")
                return
            if not self._elegir_importar_correctas(len(validas)):
                print("Importación cancelada. No se ha modificado ningún dato.\n")
                return
        elif not validas:
            print("El fichero no contiene filas de datos. No hay nada que importar.\n")
            return

        if self.model.existe_temporada(anio):
            if not self._confirmar_temporada_existente(etiqueta, anio):
                print("Importación cancelada. No se ha modificado ningún dato.\n")
                return

        resumen = self.model.importar(anio, validas)
        self._mostrar_resumen(ruta, etiqueta, leidas, inconsistencias, resumen)


    @staticmethod
    def _obtener_temporada(ruta):
        """Temporada deducida del nombre del fichero; si no se puede, se pide al usuario."""
        temporada = temporada_desde_nombre(ruta)
        if temporada:
            return temporada
        print("\nNo se ha podido deducir la temporada del nombre del fichero.")
        while True:
            valor = input("Año de inicio de la temporada (p. ej. 2025) ('c' para cancelar): ").strip()
            if valor.lower() == 'c':
                return None
            if validar_anio(valor):
                anio = int(valor)
                return anio, f"{anio}/{anio + 1}"
            print("El año debe tener 4 dígitos.")

    @staticmethod
    def _elegir_importar_correctas(num_correctas):
        print("El fichero tiene inconsistencias. ¿Qué desea hacer?")
        print(f"  1. Importar solo las filas correctas ({num_correctas}) y descartar el resto")
        print("  2. Cancelar la importación")
        while True:
            opcion = input("Seleccione una opción: ").strip()
            if opcion == '1':
                return True
            if opcion == '2':
                return False
            print("Opción inválida. Introduzca 1 o 2.")

    @staticmethod
    def _confirmar_temporada_existente(etiqueta, anio):
        print(f"\nAVISO: la temporada {etiqueta} ya existe en el sistema (oferta del año {anio}).")
        print("Se añadirán las inscripciones a la oferta existente; las inscripciones que ya estén "
              "registradas se descartarán.")
        while True:
            respuesta = input("¿Desea continuar con la importación? (s/n): ").strip().lower()
            if respuesta in ('s', 'si', 'sí'):
                return True
            if respuesta in ('n', 'no'):
                return False
            print("Responda 's' o 'n'.")


    @staticmethod
    def _mostrar_informe(nombre, filas, inconsistencias):
        print(f"\n=== Informe de validación: {nombre} ===")
        print(f"Filas de datos leídas: {filas}")
        if not inconsistencias:
            print("El fichero no contiene inconsistencias.\n")
            return
        print(f"Inconsistencias encontradas: {len(inconsistencias)}")
        filas_tabla = [[i["linea"], i["columna"], i["motivo"]] for i in inconsistencias]
        print(tabulate(filas_tabla, headers=["Línea", "Columna", "Motivo"], tablefmt="grid"))
        print()

    def _mostrar_resumen(self, ruta, etiqueta, leidas, inconsistencias, resumen):
        descartadas = descartadas_por_linea(inconsistencias) + resumen["descartadas"]
        descartadas.sort(key=lambda d: d["linea"])

        print("\n=== Resumen de la importación ===")
        print(f"Temporada: {etiqueta} ({'creada' if resumen['temporada_creada'] else 'ya existía'})")
        print(f"Filas leídas:      {leidas}")
        print(f"Filas importadas:  {resumen['importadas']}")
        print(f"Filas descartadas: {len(descartadas)}")
        print(f"Personas creadas:    {resumen['personas_creadas']}")
        print(f"Categorías creadas:  {resumen['categorias_creadas']}")
        print(f"Actividades creadas: {resumen['actividades_creadas']}")

        if descartadas:
            print("\nFilas descartadas:")
            print(tabulate([[d["linea"], d["motivo"]] for d in descartadas],
                           headers=["Línea", "Motivo"], tablefmt="grid"))
            constancia = self.model.guardar_constancia(ruta, descartadas)
            if constancia:
                print(f"Constancia de las filas descartadas guardada en: {constancia}")
            else:
                print("No se ha podido guardar el fichero de constancia de las filas descartadas.")
        print()
