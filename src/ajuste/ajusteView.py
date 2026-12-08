from tabulate import tabulate
from ajuste.ajusteModel import ajusteModel, DIAS_SEMANA


class ajusteView:
    def __init__(self, db_path=None):
        self.model = ajusteModel(db_path) if db_path else ajusteModel()

    def _formatear_dia(self, dia_num: int) -> str:
        return f"{dia_num} ({DIAS_SEMANA.get(dia_num, 'Desconocido')})"

    def _parsear_dias(self, texto: str, dias_actuales: list) -> list:
        """
        Permite introducir un día (ej. '2') o varios separados por coma (ej. '1,3,5').
        Si se deja vacío (Intro), mantiene el día actual.
        """
        texto = texto.strip()
        if not texto:
            return dias_actuales

        mapa_nombres = {
            "lunes": 1,
            "martes": 2,
            "miercoles": 3,
            "miércoles": 3,
            "jueves": 4,
            "viernes": 5,
            "sabado": 6,
            "sábado": 6,
            "domingo": 7,
        }

        dias = []
        for parte in texto.split(","):
            item = parte.strip().lower()
            if not item:
                continue
            if item.isdigit():
                val = int(item)
            elif item in mapa_nombres:
                val = mapa_nombres[item]
            else:
                raise ValueError(f"Día no reconocido: '{parte.strip()}'. Use números del 1 al 7.")

            if val < 1 or val > 7:
                raise ValueError("Los días de la semana deben estar entre 1 (Lunes) y 7 (Domingo).")
            if val not in dias:
                dias.append(val)

        if not dias:
            raise ValueError("Debe indicar al menos un día válido.")
        return dias

    def _mostrar_datos_actualizados(self, ids_actividades: list, titulo: str):
        """Muestra todos los datos actualizados exigidos por la HU tras modificar o cancelar."""
        filas = []
        for act_id in ids_actividades:
            act = self.model.obtener_actividad_por_id(act_id)
            if not act:
                continue
            instalacion_txt = act["instalacion"] if act["instalacion"] else "Sin asignar (hueco liberado)"
            filas.append([
                act["id_actividad"],
                act["categoria"],
                act["nivel"] or "Sin nivel",
                self._formatear_dia(act["dia_actividad"]),
                act["hora_inicio"],
                act["hora_fin"],
                act["plazas"],
                instalacion_txt,
                act["estado"].capitalize(),
            ])

        print(f"\n==========================================")
        print(f"   {titulo}")
        print(f"==========================================")
        headers = [
            "ID",
            "Categoría",
            "Nivel",
            "Día",
            "Hora Inicio",
            "Hora Fin",
            "Plazas",
            "Instalación",
            "Estado",
        ]
        print(tabulate(filas, headers=headers, tablefmt="grid"))

    def run(self):
        print("\n==========================================")
        print("   MODIFICAR O CANCELAR UNA ACTIVIDAD     ")
        print("==========================================")

        # Filtros opcionales antes de listar actividades
        print("\n--- FILTROS DE BÚSQUEDA (Opcional: pulse Intro para ver todas) ---")
        categorias = self.model.obtener_categorias()
        print("Categorías disponibles:")
        for c in categorias:
            print(f"  [{c['id_categoria']}] {c['nombre']}")

        cat_txt = input("Seleccione ID de Categoría (Intro para omitir): ").strip()
        if cat_txt == "":
            id_categoria = None
        elif cat_txt.isdigit():
            id_categoria = int(cat_txt)
        else:
            print("❌ El ID de categoría debe ser numérico.")
            return

        nivel_txt = input("Seleccione Nivel (ej. Inicial, Intermedio, Avanzado - Intro para omitir): ").strip()
        nivel = nivel_txt if nivel_txt else None

        dia_txt = input("Seleccione Día de la semana (1=Lun ... 7=Dom - Intro para omitir): ").strip()
        if dia_txt == "":
            dia = None
        elif dia_txt.isdigit() and 1 <= int(dia_txt) <= 7:
            dia = int(dia_txt)
        else:
            print("❌ El día debe ser un número entre 1 y 7.")
            return

        actividades = self.model.listar_actividades(id_categoria=id_categoria, nivel=nivel, dia=dia)
        if not actividades:
            print("ℹ️ No hay actividades que coincidan con los filtros seleccionados.")
            return

        tabla = []
        for a in actividades:
            tabla.append([
                a["id_actividad"],
                a["anio_oferta"],
                a["categoria"],
                a["nivel"] or "Sin nivel",
                self._formatear_dia(a["dia_actividad"]),
                f"{a['hora_inicio']} - {a['hora_fin']}",
                a["instalacion"] or "Sin asignar",
                f"{a['inscritos_confirmados']}/{a['plazas']} (Espera: {a['en_espera']})",
                a["estado"].capitalize(),
            ])

        headers = [
            "ID",
            "Oferta",
            "Categoría",
            "Nivel",
            "Día",
            "Horario",
            "Instalación",
            "Ocupación",
            "Estado",
        ]
        print(tabulate(tabla, headers=headers, tablefmt="grid"))

        id_txt = input("\nSeleccione el ID de la actividad (0 para volver): ").strip()
        if not id_txt.isdigit():
            print("❌ Debe introducir un ID numérico válido.")
            return

        id_actividad = int(id_txt)
        if id_actividad == 0:
            return

        actividad = self.model.obtener_actividad_por_id(id_actividad)
        if not actividad:
            print("❌ No existe ninguna actividad con ese ID.")
            return

        if actividad["estado"] == "cancelada":
            print("ℹ️ Esta actividad ya está en estado 'Cancelada' y no admite modificaciones ni nueva cancelación.")
            return

        print(f"\nActividad seleccionada: #{actividad['id_actividad']} - {actividad['categoria']} ({actividad['nivel'] or 'Sin nivel'})")
        print("1. Modificar actividad")
        print("2. Cancelar actividad")
        print("0. Volver")
        accion = input("Elija una opción: ").strip()

        if accion == "1":
            self._flujo_modificar(actividad)
        elif accion == "2":
            self._flujo_cancelar(actividad)
        elif accion == "0":
            return
        else:
            print("❌ Opción inválida.")

    def _flujo_modificar(self, actividad: dict):
        print("\n--- MODIFICACIÓN DE ACTIVIDAD ---")
        print("(Pulse Intro para mantener el valor actual de cada campo)\n")

        # 1. Nivel
        nivel_actual = actividad["nivel"]
        entrada_nivel = input(f"Nivel [{nivel_actual or 'Sin nivel'}] (escriba '-' para dejar sin nivel): ").strip()
        if entrada_nivel == "":
            nuevo_nivel = nivel_actual
        elif entrada_nivel == "-":
            nuevo_nivel = None
        else:
            nuevo_nivel = entrada_nivel

        # 2. Días (1=Lunes ... 7=Domingo; permite varios separados por coma con la misma hora)
        dia_actual = actividad["dia_actividad"]
        entrada_dias = input(
            f"Día/s (1=Lun ... 7=Dom, separados por coma si son varios) [{dia_actual} - {DIAS_SEMANA[dia_actual]}]: "
        )
        try:
            nuevos_dias = self._parsear_dias(entrada_dias, [dia_actual])
        except ValueError as e:
            print(f"❌ {e}")
            return

        # 3. Hora de inicio y fin (misma hora para todos los días)
        hora_inicio_actual = actividad["hora_inicio"]
        hora_fin_actual = actividad["hora_fin"]
        nueva_hora_inicio = input(f"Hora de inicio (HH:MM) [{hora_inicio_actual}]: ").strip() or hora_inicio_actual
        nueva_hora_fin = input(f"Hora de fin (HH:MM) [{hora_fin_actual}]: ").strip() or hora_fin_actual

        try:
            self.model.validar_horas(nueva_hora_inicio, nueva_hora_fin)
        except ValueError as e:
            print(f"❌ {e}")
            return

        # 4. Número de plazas
        plazas_actuales = actividad["plazas"]
        inscritos = actividad["inscritos_confirmados"]
        entrada_plazas = input(f"Número de plazas (inscritos actuales: {inscritos}) [{plazas_actuales}]: ").strip()
        if entrada_plazas == "":
            nuevas_plazas = plazas_actuales
        elif entrada_plazas.isdigit():
            nuevas_plazas = int(entrada_plazas)
        else:
            print("❌ El número de plazas debe ser un entero positivo o cero.")
            return

        if nuevas_plazas < inscritos:
            print(f"❌ No se puede reducir el número de plazas a {nuevas_plazas} porque ya hay {inscritos} inscritos confirmados.")
            return

        # 5. Instalación
        instalaciones = self.model.obtener_instalaciones()
        print("\nInstalaciones disponibles:")
        print("  [0] Sin asignar")
        for inst in instalaciones:
            print(f"  [{inst['id_instalacion']}] {inst['nombre']}")

        inst_actual = actividad["id_instalacion"]
        inst_actual_txt = f"{inst_actual} ({actividad['instalacion']})" if inst_actual else "0 (Sin asignar)"
        entrada_inst = input(f"Seleccione ID de instalación [{inst_actual_txt}]: ").strip()

        if entrada_inst == "":
            nueva_id_instalacion = inst_actual
        elif entrada_inst == "0":
            nueva_id_instalacion = None
        elif entrada_inst.isdigit():
            ids_validos = {inst["id_instalacion"] for inst in instalaciones}
            if int(entrada_inst) not in ids_validos:
                print("❌ El ID de instalación seleccionado no existe.")
                return
            nueva_id_instalacion = int(entrada_inst)
        else:
            print("❌ Debe introducir un ID numérico de instalación válido.")
            return

        # 6. Confirmación explícita si hay inscripciones y cambian días u horario
        total_inscripciones = actividad["inscritos_confirmados"] + actividad["en_espera"]
        cambio_dias = nuevos_dias != [dia_actual]
        cambio_horario = (nueva_hora_inicio != hora_inicio_actual) or (nueva_hora_fin != hora_fin_actual)

        if total_inscripciones > 0 and (cambio_dias or cambio_horario):
            print(
                f"\n⚠️ AVISO: Esta actividad ya tiene {actividad['inscritos_confirmados']} inscripción/es confirmada/s "
                f"y {actividad['en_espera']} en lista de espera."
            )
            conf = input("Va a modificar los días u horario. ¿Confirma explícitamente este cambio? (s/n): ").strip().lower()
            if conf != "s":
                print("Modificación cancelada por el responsable.")
                return

        try:
            ids_actualizados = self.model.modificar_actividad(
                id_actividad=actividad["id_actividad"],
                nuevo_nivel=nuevo_nivel,
                nuevos_dias=nuevos_dias,
                nueva_hora_inicio=nueva_hora_inicio,
                nueva_hora_fin=nueva_hora_fin,
                nuevas_plazas=nuevas_plazas,
                nueva_id_instalacion=nueva_id_instalacion,
            )
            print("\n✅ Actividad modificada correctamente.")
            self._mostrar_datos_actualizados(ids_actualizados, "DATOS ACTUALIZADOS DE LA ACTIVIDAD")
        except ValueError as e:
            print(f"❌ {e}")

    def _flujo_cancelar(self, actividad: dict):
        print("\n--- CANCELACIÓN DE ACTIVIDAD ---")
        confirmadas = actividad["inscritos_confirmados"]
        en_espera = actividad["en_espera"]

        if confirmadas > 0 or en_espera > 0:
            print(
                f"⚠️ La actividad tiene {confirmadas} inscripción/es confirmada/s "
                f"y {en_espera} persona/s en lista de espera."
            )

        conf = input(
            f"¿Está seguro de que desea cancelar la actividad #{actividad['id_actividad']} "
            f"({actividad['categoria']})? No se eliminará, pasará a estado 'Cancelada' (s/n): "
        ).strip().lower()

        if conf != "s":
            print("Operación cancelada por el responsable.")
            return

        try:
            resultado = self.model.cancelar_actividad(actividad["id_actividad"])
            print("\n✅ Actividad cancelada correctamente (conservada en el sistema con estado 'Cancelada' y hueco liberado).")
            if resultado["confirmadas_canceladas"] > 0 or resultado["espera_canceladas"] > 0:
                print(
                    f"ℹ️ Inscripciones actualizadas a 'Cancelada': "
                    f"{resultado['confirmadas_canceladas']} confirmada/s y {resultado['espera_canceladas']} en espera."
                )
            self._mostrar_datos_actualizados([actividad["id_actividad"]], "DATOS ACTUALIZADOS DE LA ACTIVIDAD")
        except ValueError as e:
            print(f"❌ {e}")