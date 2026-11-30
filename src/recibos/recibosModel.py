from util.database import Database

ESTADOS_RECIBO = ["emitido", "cobrado", "devuelto"]

_SELECT_RECIBOS = """
    SELECT r.id_recibo, p.dni_nie, p.nombre,
           c.nombre || COALESCE(' ' || a.nivel, '') AS actividad,
           r.importe, r.fecha_emision, r.estado, re.anio, re.mes
    FROM Recibo r
    JOIN Remesa re ON r.id_remesa = re.id_remesa
    JOIN Inscripcion i ON r.id_inscripcion = i.id_inscripcion
    JOIN Persona p ON i.id_persona = p.id_persona
    JOIN Actividad a ON i.id_actividad = a.id_actividad
    JOIN Categoria c ON a.id_categoria = c.id_categoria
"""


class recibosModel:
    def __init__(self, db_name="CompanyDB.db"):
        self.db = Database(db_name)

    def listar_meses(self):
        """Meses (año, mes) de los que se ha emitido alguna remesa."""
        return self.db.executeQuery("SELECT anio, mes FROM Remesa ORDER BY anio, mes")

    def listar_actividades(self):
        """Actividades que tienen algún recibo emitido."""
        return self.db.executeQuery("""
            SELECT DISTINCT a.id_actividad, c.nombre || COALESCE(' ' || a.nivel, '') AS actividad
            FROM Recibo r
            JOIN Inscripcion i ON r.id_inscripcion = i.id_inscripcion
            JOIN Actividad a ON i.id_actividad = a.id_actividad
            JOIN Categoria c ON a.id_categoria = c.id_categoria
            ORDER BY a.id_actividad
        """)

    def buscar_recibos(self, anio: int | None = None, mes: int | None = None,
                       id_actividad: int | None = None, persona: str | None = None,
                       estado: str | None = None):
        """
        Devuelve los recibos que cumplen todos los filtros indicados (los que son None se ignoran).
        'persona' busca por DNI/NIE exacto o por parte del nombre.
        """
        condiciones, args = [], []
        if anio is not None and mes is not None:
            condiciones.append("re.anio = ? AND re.mes = ?")
            args += [anio, mes]
        if id_actividad is not None:
            condiciones.append("a.id_actividad = ?")
            args.append(id_actividad)
        if persona:
            condiciones.append("(UPPER(p.dni_nie) = UPPER(?) OR p.nombre LIKE ?)")
            args += [persona, f"%{persona}%"]
        if estado is not None:
            condiciones.append("r.estado = ?")
            args.append(estado)

        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        return self.db.executeQuery(f"{_SELECT_RECIBOS} {where} ORDER BY r.id_recibo", *args)

    @staticmethod
    def calcular_totales(recibos):
        """Suma los importes de los recibos agrupados por su estado."""
        totales = {estado: 0.0 for estado in ESTADOS_RECIBO}
        for r in recibos:
            totales[r["estado"]] += r["importe"]
        return totales
