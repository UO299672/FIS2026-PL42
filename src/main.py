import os
import sys

# Asegurar que el directorio 'src' esté en el path de Python
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from util.database import Database
from calendario.calendarioView import calendarioView
from inscripcion.inscripcionView import inscripcionView
from cancelacion.cancelacionView import cancelacionView
from view.actividadView import add_actividad
from periodos.periodosView import periodosView
from oferta.ofertaView import ofertaView
from consulta.consultaView import consultaView
from asignacion.asignacionView import asignacionView
from remesa.remesaView import remesaView
from comparar_demanda.comparar_demandaView import comparar_demandaView
from recibos.recibosView import recibosView
from ajuste.ajusteView import ajusteView
from ingresos.ingresosView import ingresosView
from demanda.demandaView import demandaView
from importacion.importacionView import importacionView
from resultados.resultadosView import resultadosView

ROOT_DIR = os.path.dirname(SRC_DIR)
DB_PATH = os.path.join(ROOT_DIR, "CompanyDB.db")
SCHEMA_PATH = os.path.join(ROOT_DIR, "resources", "schema.sql")
DATA_PATH = os.path.join(ROOT_DIR, "resources", "data.sql")


def initialize_database():
    db = Database(DB_PATH)
    db.executeScript(SCHEMA_PATH)
    db.executeScript(DATA_PATH)


def main():
    try:
        initialize_database()
    except Exception as e:
        print(f"Error al inicializar la base de datos: {e}")

    while True:
        print("\n==========================================")
        print("          CENTRO DEPORTIVO                ")
        print("==========================================")
        print("1. Inscribirse en una actividad")
        print("2. Cancelar una inscripción")
        print("3. Añadir una actividad")
        print("4. Calendario de instalaciones")
        print("5. Definir periodos de inscripción de una oferta")
        print("6. Consultar la oferta de actividades")
        print("7. Consultar actividades e inscripciones")
        print("8. Asignar una instalación a una actividad")
        print("9. Emitir la remesa mensual de recibos")
        print("10. Comparar demanda de actividades con plazas ofertadas")
        print("11. Consultar los recibos emitidos")
        print("12. Modificar o cancelar una actividad")
        print("13. Consultar los ingresos de las actividades")
        print("14. Consultar la demanda por día y franja horaria")
        print("15. Importar inscripciones desde un fichero CSV")
        print("16. Importar el fichero de resultados del banco")
        print("0. Salir")

        choice = input("Seleccione una opción: ").strip()

        if choice == '1':
            try:
                inscripcionView().run()
            except Exception as e:
                print(f"Error en el módulo de inscripción: {e}")
        elif choice == '2':
            try:
                cancelacionView().ejecutar()
            except Exception as e:
                print(f"Error en el módulo de cancelación: {e}")
        elif choice == '3':
            try:
                add_actividad(Database(DB_PATH))
            except Exception as e:
                print(f"Error al añadir la actividad: {e}")
        elif choice == '4':
            try:
                calendarioView().run()
            except Exception as e:
                print(f"Error al mostrar el calendario: {e}")
        elif choice == '5':
            try:
                periodosView().run()
            except Exception as e:
                print(f"Error en el módulo de periodos de inscripción: {e}")
        elif choice == '6':
            try:
                ofertaView().ejecutar()
            except Exception as e:
                print(f"Error en la consulta de oferta: {e}")
        elif choice == '7':
            try:
                consultaView().run()
            except Exception as e:
                print(f"Error en el módulo de consulta: {e}")
        elif choice == '8':
            try:
                asignacionView().run()
            except Exception as e:
                print(f"Error en el módulo de asignación de instalaciones: {e}")
        elif choice == '9':
            try:
                remesaView().run()
            except Exception as e:
                print(f"Error en el módulo de remesas: {e}")
        elif choice == '10':
            try:
                comparar_demandaView(DB_PATH).run()
            except Exception as e:
                print(f"Error en módulo de análisis de demanda: {e}")
        elif choice == '11':
            try:
                recibosView().run()
            except Exception as e:
                print(f"Error en el módulo de consulta de recibos: {e}")
        elif choice == '12':
            try:
                ajusteView().run()
            except Exception as e:
                print(f"Error en el módulo de modificación/cancelación de actividades: {e}")
        elif choice == '13':
            try:
                ingresosView().run()
            except Exception as e:
                print(f"Error en el módulo de consulta de ingresos: {e}")
        elif choice == '14':
            try:
                demandaView().run()
            except Exception as e:
                print(f"Error en la consulta de demanda: {e}")
        elif choice == '15':
            try:
                importacionView(DB_PATH).run()
            except Exception as e:
                print(f"Error en la importación del fichero CSV: {e}")
        elif choice == '16':
            try:
                resultadosView().run()
            except Exception as e:
                print(f"Error en el módulo de importación de resultados: {e}")
        elif choice == '0':
            print("Saliendo del programa...\n")
            break
        else:
            print("Opción inválida. Inténtelo de nuevo.\n")


if __name__ == "__main__":
    main()
