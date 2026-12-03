# Proyecto PL 4 Grupo 2

Aplicación de consola para la gestión de un centro deportivo: actividades, instalaciones,
inscripciones, listas de espera y cobro de recibos mediante remesas bancarias.

## Estructura

```
proyecto
├── pyproject.toml          Configuración del paquete y del comando `proyecto`
├── resources/
│   ├── schema.sql          Esquema de la base de datos (se borra y recrea en cada arranque)
│   └── data.sql            Carga inicial de datos de prueba
├── doc/
│   └── resultado_octubre.txt   Fichero de resultados del banco de ejemplo (opción 14)
├── outputs/                Ficheros generados por la aplicación (se crea al emitir una remesa)
└── src/                    Código fuente
    ├── main.py             Punto de entrada y menú principal
    ├── inscripcion/        1. Inscripción en actividades
    ├── cancelacion/        2. Cancelación de inscripciones
    ├── view/               3. Añadir actividades
    ├── calendario/         4. Calendario de ocupación de instalaciones
    ├── periodos/           5. Periodos de inscripción de una oferta
    ├── oferta/             6. Consulta de la oferta de actividades
    ├── consulta/           7. Consulta de actividades e inscripciones
    ├── asignacion/         8. Asignación de instalaciones
    ├── remesa/             9. Emisión de la remesa mensual de recibos
    ├── demanda/            10. Comparativa de demanda y plazas
    ├── recibos/            11. Consulta de recibos emitidos
    ├── ajuste/             12. Modificación y cancelación de actividades
    ├── ingresos/           13. Consulta de ingresos
    ├── demanda/            14. Consultar la demanda por día y franja horaria
    ├── importacion/        15. Importar inscripciones desde un fichero CSV
    ├── resultados/         16. Importación del fichero de resultados del banco
    ├── lista_espera/       Lógica de la lista de espera (compartida)
    └── util/               Acceso a datos, rutas, validaciones y excepciones
```

Cada funcionalidad sigue el patrón `xxxModel.py` (acceso a datos y reglas de negocio) +
`xxxView.py` (entrada y salida por consola).

## Requisitos

- Python 3.10+ (probado con 3.11)
- SQLite (incluido en la librería estándar)
- Dependencias externas: `tabulate` (se instala automáticamente con el paso siguiente)

## Instalación (entorno virtual)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e .
```

> Instala siempre en modo editable (`-e`): el programa se ejecuta directamente desde `src/`
> y necesita las carpetas `resources/` y `doc/` del proyecto.

## Ejecución

> **Importante:** ejecuta siempre el programa desde la **raíz del proyecto**
> (la carpeta que contiene `resources/` y `src/`). La base de datos y las rutas
> de los ficheros son relativas a esa carpeta.

```powershell
# Con el entorno virtual activado
. .\.venv\Scripts\Activate.ps1
proyecto

# Sin activar el entorno
.\.venv\Scripts\proyecto.exe

# Sin instalar el comando
python -m src.main
```

> Nota: en cada arranque se **borra y recrea** el esquema y se recargan los datos
> iniciales, así que cualquier cambio hecho durante una ejecución se pierde al volver
> a arrancar. La base de datos `CompanyDB.db` se crea en la raíz del proyecto y no se
> sube al repositorio. El menú se cierra siempre con la opción **0**.

## Opciones del menú

| Opción | Funcionalidad |
|---|---|
| 1 | Inscribirse en una actividad (o apuntarse a la lista de espera si está completa) |
| 2 | Cancelar una inscripción (se promociona al primero de la lista de espera) |
| 3 | Añadir una actividad a la próxima oferta |
| 4 | Ver el calendario mensual de ocupación de una instalación |
| 5 | Definir los periodos de inscripción de socios y no socios de una oferta |
| 6 | Consultar la oferta de actividades abiertas |
| 7 | Consultar una actividad (plazas, inscritos) o las inscripciones de una persona |
| 8 | Asignar una instalación a una actividad |
| 9 | Emitir la remesa mensual de recibos (genera `outputs/remesa_<mes>.txt`) |
| 10 | Comparar la demanda de las actividades con las plazas ofertadas |
| 11 | Consultar los recibos emitidos con filtros |
| 12 | Modificar o cancelar una actividad |
| 13 | Consultar los ingresos por actividad |
| 14 | Consultar la demanda por día y franja horaria |
| 15 | Importar inscripciones desde un fichero CSV |
| 16 | Importar el fichero de resultados que devuelve el banco |

## Datos de prueba

Las personas se identifican por DNI/NIE o, si son socios, por número de socio.

| Persona | DNI/NIE | Nº socio | Tipo |
|---|---|---|---|
| Ana García | 12345678A | 1001 | socio |
| Luis Pérez | 23456789B | 1002 | socio |
| Marta Díaz | 34567890C | 1003 | socio |
| Pablo Ruiz | 45678901D | 1004 | socio |
| Lucía Gómez | 56789012E | 1005 | socio |
| Carlos Vega | 67890123F | – | no socio |
| Elena Mora | 78901234G | – | no socio |
| Jorge Ramos | 89012345H | – | no socio |
| Sofía Müller | X1234567L | – | no socio |

Otros datos útiles para probar:

- **Ofertas:** 2026 (inscripciones abiertas hasta el 31/12/2026), 2027 (próxima oferta, donde
  se añaden las actividades nuevas de la opción 3) y 2028 (sin periodos definidos, para la opción 5).
- **Actividad 1** (Natación Inicial, 3 plazas): completa y con una persona en lista de espera.
- **Actividades 13 y 14:** sin instalación asignada, para probar la opción 8.
- **Remesas:** la de octubre de 2026 ya está emitida; la de noviembre de 2026 está pendiente
  de emitir (opción 9).
- **Recibos de octubre** pendientes de resultado (estado `emitido`): 10, 13 y 16.

## Fichero de resultados del banco (opción 14)

Tras emitir una remesa, el banco devuelve un fichero con el resultado de cada cobro.
Cada línea tiene los campos separados por `;`:

```
nº recibo;resultado;fecha;motivo
```

- `resultado`: `cobrado` o `devuelto`.
- `fecha`: formato `AAAA-MM-DD`, no anterior a la emisión del recibo.
- `motivo`: obligatorio solo en las devoluciones.

```
10;cobrado;2026-10-06
13;devuelto;2026-10-07;Fondos insuficientes
```

Para probarlo: opción **14**, remesa **Octubre 2026** y fichero `doc/resultado_octubre.txt`
(también se puede dejar el fichero en `outputs/resultado_<mes>.txt` y pulsar Enter).
Las líneas incorrectas se muestran con su motivo y no se aplican; los recibos de la remesa
que no aparecen en el fichero siguen como `emitido`.

## Validaciones

Las reglas de validación de entradas comunes están en `src/util/validation.py`.
