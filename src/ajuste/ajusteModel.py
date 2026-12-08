import os
from datetime import datetime
from util.database import Database

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DB_PATH = os.path.join(ROOT_DIR, "CompanyDB.db")

DIAS_SEMANA = {
    1: "Lunes",
    2: "Martes",
    3: "Miércoles",
    4: "Jueves",
    5: "Viernes",
    6: "Sábado",
    7: "Domingo",
}


class ajusteModel:
    def __init__(self, db_path=DEFAULT_DB_PATH):
        self.db = Database(db_path)

    def obtener_categorias(self):
        """Devuelve todas las categorías disponibles para el filtro."""
        query = "SELECT id_categoria, nombre FROM Categoria ORDER BY id_categoria ASC"
        return self.db.executeQuery(query)

    def listar_actividades(self, id_categoria=None, nivel=None, dia=None):
        """Lista las actividades (activas y canceladas) aplicando filtros opcionales."""
        query = """
            SELECT
                a.id_actividad,
                o.anio AS anio_oferta,
                c.nombre AS categoria,
                a.nivel,
                a.dia_actividad,
                a.hora_inicio,
                a.hora_fin,
                i.nombre AS instalacion,
                a.plazas,
                a.estado,
                (SELECT COUNT(*) FROM Inscripcion ins
                 WHERE ins.id_actividad = a.id_actividad AND ins.estado = 'confirmada') AS inscritos_confirmados,
                (SELECT COUNT(*) FROM Inscripcion ins
                 WHERE ins.id_actividad = a.id_actividad AND ins.estado = 'en espera') AS en_espera
            FROM Actividad a
            JOIN Oferta o ON a.id_oferta = o.id_oferta
            JOIN Categoria c ON a.id_categoria = c.id_categoria
            LEFT JOIN Instalacion i ON a.id_instalacion = i.id_instalacion
            WHERE 1=1
        """
        params = []
        if id_categoria is not None:
            query += " AND a.id_categoria = ?"
            params.append(id_categoria)
        if nivel is not None:
            query += " AND UPPER(a.nivel) = UPPER(?)"
            params.append(nivel)
        if dia is not None:
            query += " AND a.dia_actividad = ?"
            params.append(dia)

        query += " ORDER BY a.estado ASC, a.id_actividad ASC"
        return self.db.executeQuery(query, *params)

    def obtener_actividad_por_id(self, id_actividad: int):
        """Obtiene todos los datos actuales de una actividad concreta."""
        query = """
            SELECT
                a.id_actividad,
                a.id_oferta,
                o.anio AS anio_oferta,
                a.id_categoria,
                c.nombre AS categoria,
                a.id_instalacion,
                i.nombre AS instalacion,
                a.nivel,
                a.dia_actividad,
                a.hora_inicio,
                a.hora_fin,
                a.plazas,
                a.fecha_inicio,
                a.fecha_fin,
                a.precio_socio,
                a.precio_no_socio,
                a.estado,
                (SELECT COUNT(*) FROM Inscripcion ins
                 WHERE ins.id_actividad = a.id_actividad AND ins.estado = 'confirmada') AS inscritos_confirmados,
                (SELECT COUNT(*) FROM Inscripcion ins
                 WHERE ins.id_actividad = a.id_actividad AND ins.estado = 'en espera') AS en_espera
            FROM Actividad a
            JOIN Oferta o ON a.id_oferta = o.id_oferta
            JOIN Categoria c ON a.id_categoria = c.id_categoria
            LEFT JOIN Instalacion i ON a.id_instalacion = i.id_instalacion
            WHERE a.id_actividad = ?
        """
        res = self.db.executeQuery(query, id_actividad)
        return res[0] if res else None

    def obtener_instalaciones(self):
        """Devuelve todas las instalaciones disponibles."""
        query = "SELECT id_instalacion, nombre FROM Instalacion ORDER BY id_instalacion ASC"
        return self.db.executeQuery(query)

    def validar_horas(self, hora_inicio: str, hora_fin: str):
        """Valida formato HH:MM y que la hora de inicio sea anterior a la de fin."""
        try:
            if len(hora_inicio) != 5 or len(hora_fin) != 5:
                raise ValueError
            t_inicio = datetime.strptime(hora_inicio, "%H:%M")
            t_fin = datetime.strptime(hora_fin, "%H:%M")
        except ValueError:
            raise ValueError("Formato de hora inválido. Debe ser HH:MM (ej. 09:30).")

        if t_inicio >= t_fin:
            raise ValueError("La hora de inicio debe ser anterior a la hora de fin.")

    def comprobar_solapamiento_instalacion(
        self,
        id_instalacion,
        id_oferta: int,
        dias: list,
        hora_inicio: str,
        hora_fin: str,
        id_actividad_excluir: int,
        fecha_inicio=None,
        fecha_fin=None,
    ):
        """
        Comprueba si existe otra actividad activa en la misma instalación, oferta y día
        con franja horaria solapada. Devuelve la actividad en conflicto o None.
        """
        if id_instalacion is None:
            return None

        for dia in dias:
            query = """
                SELECT
                    a.id_actividad,
                    c.nombre AS categoria,
                    a.nivel,
                    a.dia_actividad,
                    a.hora_inicio,
                    a.hora_fin,
                    a.fecha_inicio,
                    a.fecha_fin
                FROM Actividad a
                JOIN Categoria c ON a.id_categoria = c.id_categoria
                WHERE a.id_instalacion = ?
                  AND a.id_oferta = ?
                  AND a.dia_actividad = ?
                  AND a.estado = 'activa'
                  AND a.id_actividad != ?
                  AND a.hora_inicio < ?
                  AND a.hora_fin > ?
            """
            conflictos = self.db.executeQuery(
                query,
                id_instalacion,
                id_oferta,
                dia,
                id_actividad_excluir,
                hora_fin,
                hora_inicio,
            )
            for conf in conflictos:
                # Si ambas tienen fechas de impartición, comprobar también si se solapan en fechas
                if fecha_inicio and fecha_fin and conf["fecha_inicio"] and conf["fecha_fin"]:
                    if not (fecha_inicio <= conf["fecha_fin"] and fecha_fin >= conf["fecha_inicio"]):
                        continue
                return conf
        return None

    def modificar_actividad(
        self,
        id_actividad: int,
        nuevo_nivel,
        nuevos_dias: list,
        nueva_hora_inicio: str,
        nueva_hora_fin: str,
        nuevas_plazas: int,
        nueva_id_instalacion,
    ):
        """
        Modifica los datos de una actividad aplicando todas las validaciones de negocio.
        Devuelve la lista de IDs actualizados/creados.
        """
        actual = self.obtener_actividad_por_id(id_actividad)
        if not actual:
            raise ValueError("La actividad seleccionada no existe.")

        if actual["estado"] == "cancelada":
            raise ValueError("No se puede modificar una actividad que ya está cancelada.")

        if not nuevos_dias:
            raise ValueError("Debe indicar al menos un día de la semana (1 a 7).")

        for d in nuevos_dias:
            if d not in DIAS_SEMANA:
                raise ValueError(f"Día inválido ({d}). Debe estar entre 1 (Lunes) y 7 (Domingo).")

        self.validar_horas(nueva_hora_inicio, nueva_hora_fin)

        if nuevas_plazas < 0:
            raise ValueError("El número de plazas no puede ser negativo.")

        inscritos = actual["inscritos_confirmados"]
        if nuevas_plazas < inscritos:
            raise ValueError(
                f"No se puede reducir el número de plazas a {nuevas_plazas} porque ya hay {inscritos} inscritos confirmados."
            )

        conflicto = self.comprobar_solapamiento_instalacion(
            id_instalacion=nueva_id_instalacion,
            id_oferta=actual["id_oferta"],
            dias=nuevos_dias,
            hora_inicio=nueva_hora_inicio,
            hora_fin=nueva_hora_fin,
            id_actividad_excluir=id_actividad,
            fecha_inicio=actual["fecha_inicio"],
            fecha_fin=actual["fecha_fin"],
        )
        if conflicto:
            dia_txt = DIAS_SEMANA.get(conflicto["dia_actividad"], str(conflicto["dia_actividad"]))
            nivel_txt = f" ({conflicto['nivel']})" if conflicto["nivel"] else ""
            raise ValueError(
                f"Solapamiento en la instalación con la actividad #{conflicto['id_actividad']} "
                f"[{conflicto['categoria']}{nivel_txt}] el {dia_txt} de {conflicto['hora_inicio']} a {conflicto['hora_fin']}."
            )

        # Actualizar la actividad principal con el primer día indicado
        query_update = """
            UPDATE Actividad
            SET nivel = ?,
                dia_actividad = ?,
                hora_inicio = ?,
                hora_fin = ?,
                plazas = ?,
                id_instalacion = ?
            WHERE id_actividad = ?
        """
        self.db.executeUpdateQuery(
            query_update,
            nuevo_nivel,
            nuevos_dias[0],
            nueva_hora_inicio,
            nueva_hora_fin,
            nuevas_plazas,
            nueva_id_instalacion,
            id_actividad,
        )

        ids_resultantes = [id_actividad]

        # Si se indicaron varios días (misma hora para todos los días), crear los días adicionales
        if len(nuevos_dias) > 1:
            query_insert = """
                INSERT INTO Actividad (
                    id_oferta, id_categoria, id_instalacion, nivel,
                    hora_inicio, hora_fin, dia_actividad, plazas,
                    fecha_inicio, fecha_fin, precio_socio, precio_no_socio, estado
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'activa')
            """
            for dia_extra in nuevos_dias[1:]:
                self.db.executeUpdateQuery(
                    query_insert,
                    actual["id_oferta"],
                    actual["id_categoria"],
                    nueva_id_instalacion,
                    nuevo_nivel,
                    nueva_hora_inicio,
                    nueva_hora_fin,
                    dia_extra,
                    nuevas_plazas,
                    actual["fecha_inicio"],
                    actual["fecha_fin"],
                    actual["precio_socio"],
                    actual["precio_no_socio"],
                )
                res_id = self.db.executeQuery("SELECT MAX(id_actividad) AS max_id FROM Actividad")
                if res_id and res_id[0]["max_id"]:
                    ids_resultantes.append(res_id[0]["max_id"])

        return ids_resultantes

    def cancelar_actividad(self, id_actividad: int):
        """
        Cancela una actividad sin eliminarla de la BD:
        - Cambia estado de la actividad a 'cancelada'.
        - Libera el hueco en la instalación (id_instalacion = NULL).
        - Pasa sus inscripciones activas o en espera a estado 'cancelada'.
        """
        actual = self.obtener_actividad_por_id(id_actividad)
        if not actual:
            raise ValueError("La actividad seleccionada no existe.")

        if actual["estado"] == "cancelada":
            raise ValueError("Esta actividad ya se encuentra cancelada.")

        confirmadas = actual["inscritos_confirmados"]
        en_espera = actual["en_espera"]

        self.db.executeUpdateQuery(
            "UPDATE Actividad SET estado = 'cancelada', id_instalacion = NULL WHERE id_actividad = ?",
            id_actividad,
        )

        self.db.executeUpdateQuery(
            "UPDATE Inscripcion SET estado = 'cancelada' WHERE id_actividad = ? AND estado IN ('confirmada', 'en espera')",
            id_actividad,
        )

        return {
            "actividad": self.obtener_actividad_por_id(id_actividad),
            "confirmadas_canceladas": confirmadas,
            "espera_canceladas": en_espera,
        }