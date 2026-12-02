from util.database import Database

TIPOS_CLIENTE = ["socio", "no socio"]


class ingresosModel:
    def __init__(self, db_name="CompanyDB.db"):
        self.db = Database(db_name)

    def listar_meses(self):
        """Meses (año, mes) de los que se ha emitido alguna remesa."""
        return self.db.executeQuery("SELECT anio, mes FROM Remesa ORDER BY anio, mes")

    def resumen_ingresos(self, desde: tuple[int, int] | None = None, hasta: tuple[int, int] | None = None,
                         tipo_cliente: str | None = None):
        """
        Resumen de ingresos por actividad, ordenado de mayor a menor ingreso.
        - desde / hasta: (año, mes) de la remesa, ambos incluidos (None = sin límite).
        - tipo_cliente: 'socio' o 'no socio' (None = todos).
        Se consideran ingresos los recibos cobrados; se informa además de lo pendiente
        de cobro (emitido) y de lo devuelto.
        """
        condiciones, args = [], []
        if desde is not None:
            condiciones.append("(re.anio * 100 + re.mes) >= ?")
            args.append(desde[0] * 100 + desde[1])
        if hasta is not None:
            condiciones.append("(re.anio * 100 + re.mes) <= ?")
            args.append(hasta[0] * 100 + hasta[1])
        if tipo_cliente is not None:
            condiciones.append("p.tipo = ?")
            args.append(tipo_cliente)
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""

        return self.db.executeQuery(f"""
            SELECT a.id_actividad,
                   c.nombre || COALESCE(' ' || a.nivel, '') AS actividad,
                   COUNT(r.id_recibo) AS num_recibos,
                   COALESCE(SUM(CASE WHEN r.estado = 'cobrado'  THEN r.importe END), 0) AS ingresos,
                   COALESCE(SUM(CASE WHEN r.estado = 'emitido'  THEN r.importe END), 0) AS pendiente,
                   COALESCE(SUM(CASE WHEN r.estado = 'devuelto' THEN r.importe END), 0) AS devuelto
            FROM Recibo r
            JOIN Remesa re ON r.id_remesa = re.id_remesa
            JOIN Inscripcion i ON r.id_inscripcion = i.id_inscripcion
            JOIN Persona p ON i.id_persona = p.id_persona
            JOIN Actividad a ON i.id_actividad = a.id_actividad
            JOIN Categoria c ON a.id_categoria = c.id_categoria
            {where}
            GROUP BY a.id_actividad
            ORDER BY ingresos DESC, actividad
        """, *args)

    @staticmethod
    def calcular_totales(resumen):
        """Suma los ingresos, lo pendiente y lo devuelto de todas las actividades."""
        return {campo: sum(fila[campo] for fila in resumen) for campo in ("ingresos", "pendiente", "devuelto")}
