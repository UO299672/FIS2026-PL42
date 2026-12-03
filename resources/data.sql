-- Carga inicial de datos. Se cargan de maestro a detalle

INSERT INTO Categoria (id_categoria, nombre) VALUES
(1, 'Natación'),
(2, 'Yoga'),
(3, 'Pilates'),
(4, 'Tenis'),
(5, 'Baloncesto'),
(6, 'Spinning');

INSERT INTO Instalacion (id_instalacion, nombre) VALUES
(1, 'Piscina'),
(2, 'Sala 1'),
(3, 'Pista de tenis'),
(4, 'Pabellón'),
(5, 'Gimnasio');   -- sin actividades: todo libre

INSERT INTO Oferta (id_oferta, anio, apertura_socios, cierre_socios, apertura_no_socios, cierre_no_socios) VALUES
(1, 2026, '2026-08-25', '2026-12-31', '2026-09-08', '2026-12-31'),
(2, 2027, '2027-08-25', '2027-09-05', '2027-09-08', '2027-09-20'),
(3, 2028, NULL, NULL, NULL, NULL);   -- periodos de inscripción sin definir

INSERT INTO Persona (id_persona, dni_nie, nombre, tipo, numero_socio, cuenta_bancaria) VALUES
(1, '12345678A', 'Ana García',      'socio',    1001, 'ES9121000418450200051332'),
(2, '23456789B', 'Luis Pérez',      'socio',    1002, 'ES7921000813610123456789'),
(3, '34567890C', 'Marta Díaz',      'socio',    1003, 'ES6000491500051234567892'),
(4, '45678901D', 'Pablo Ruiz',      'socio',    1004, 'ES1720852066623456789011'),
(5, '56789012E', 'Lucía Gómez',     'socio',    1005, 'ES4801822370420201234567'),
(6, '67890123F', 'Carlos Vega',     'no socio', NULL, 'ES2914650100722030876293'),
(7, '78901234G', 'Elena Mora',      'no socio', NULL, 'ES0700120345030000067890'),
(8, '89012345H', 'Jorge Ramos',     'no socio', NULL, 'ES5520385778983000760236'),
(9, 'X1234567L', 'Sofía Müller',    'no socio', NULL, 'ES3600750080390600013654');

-- dia_actividad: 1 = lunes ... 7 = domingo
-- fecha_inicio/fecha_fin: periodo en que se imparte; precio_socio/precio_no_socio: cuota mensual
INSERT INTO Actividad (id_actividad, id_oferta, id_categoria, id_instalacion, nivel, hora_inicio, hora_fin, dia_actividad, plazas, fecha_inicio, fecha_fin, precio_socio, precio_no_socio) VALUES
(1,  1, 1, 1, 'Inicial',    '09:00', '10:00', 1, 3, '2026-10-01', '2027-06-30', 20.00, 30.00),
(2,  1, 1, 1, 'Avanzado',   '18:00', '19:30', 1, 20, '2026-10-01', '2027-06-30', 20.00, 30.00),
(3,  1, 1, 1, 'Intermedio', '10:00', '11:00', 3, 10, '2026-10-01', '2027-06-30', 20.00, 30.00),
(4,  1, 1, 1, 'Inicial',    '17:00', '18:00', 5, 8, '2026-10-01', '2026-10-31', 20.00, 30.00),
(5,  1, 2, 2, 'Inicial',    '09:30', '11:00', 2, 15, '2026-10-01', '2027-06-30', 15.00, 25.00),
(6,  1, 3, 2, 'Intermedio', '18:00', '19:00', 4, 12, '2026-10-01', '2027-06-30', 15.00, 25.00),
(7,  1, 2, 2, 'Avanzado',   '10:00', '12:00', 6, 10, '2026-10-01', '2027-06-30', 15.00, 25.00),
(8,  1, 6, 2, NULL,         '19:00', '20:00', 1, 20, '2026-10-01', '2027-06-30', 18.00, 28.00),
(9,  1, 4, 3, 'Inicial',    '09:00', '10:30', 6, 4, '2026-10-01', '2027-06-30', 25.00, 40.00),
(10, 1, 4, 3, 'Avanzado',   '11:00', '12:30', 7, 4, '2026-10-01', '2027-06-30', 25.00, 40.00),
(11, 1, 5, 4, NULL,         '19:00', '21:00', 2, 20, '2026-10-01', '2027-06-30', 12.00, 20.00),
(12, 2, 1, 1, 'Inicial',    '09:00', '10:00', 1, 10, '2027-10-01', '2028-06-30', 20.00, 30.00),
-- Sin instalación asignada (pruebas de asignación de instalaciones)
(13, 1, 1, NULL, 'Inicial',  '09:00', '10:00', 1, 10, '2026-10-01', '2027-06-30', 20.00, 30.00),   -- misma categoría, nivel y horario que la 1: choca en Piscina
(14, 1, 3, NULL, 'Avanzado', '09:30', '10:30', 1, 12, '2026-10-01', '2027-06-30', 15.00, 25.00);   -- solapa con la 13 si ambas van a la misma instalación

-- Solo las inscripciones 'confirmada' ocupan plaza
INSERT INTO Inscripcion (id_inscripcion, id_persona, id_actividad, estado, fecha_solicitud) VALUES
(1,  1, 1, 'confirmada', '2026-08-26 10:00:00'),
(2,  2, 1, 'confirmada', '2026-08-26 10:05:00'),
(3,  3, 1, 'confirmada', '2026-08-26 10:10:00'),
(4,  4, 1, 'en espera',  '2026-08-26 10:15:00'),
(5,  1, 2, 'confirmada', '2026-08-27 09:00:00'),
(6,  5, 2, 'confirmada', '2026-08-27 09:30:00'),
(7,  2, 3, 'confirmada', '2026-08-27 11:00:00'),
(8,  6, 3, 'confirmada', '2026-09-08 09:00:00'),
(9,  7, 3, 'cancelada',  '2026-09-08 09:30:00'),
(10, 1, 5, 'confirmada', '2026-08-28 12:00:00'),
(11, 2, 5, 'confirmada', '2026-08-28 12:10:00'),
(12, 3, 5, 'confirmada', '2026-08-28 12:20:00'),
(13, 4, 5, 'confirmada', '2026-08-28 12:30:00'),
(14, 5, 6, 'confirmada', '2026-08-29 08:00:00'),
(15, 8, 7, 'confirmada', '2026-09-09 10:00:00'),
(16, 6, 8, 'confirmada', '2026-09-09 10:30:00'),
(17, 9, 9, 'confirmada', '2026-09-10 10:00:00'),
(18, 8, 9, 'confirmada', '2026-09-10 10:05:00'),
(19, 3, 10,'confirmada', '2026-08-30 10:00:00'),
(20, 4, 11,'confirmada', '2026-08-30 10:30:00'),
(21, 5, 11,'confirmada', '2026-08-30 10:40:00'),
(22, 6, 11,'en espera',  '2026-09-09 11:00:00');


-- Remesa de octubre de 2026 ya emitida (pruebas de consulta de recibos)
-- La remesa de noviembre queda sin emitir para poder probar la emisión
INSERT INTO Remesa (id_remesa, anio, mes, fecha_emision) VALUES
(1, 2026, 10, '2026-10-01');

-- estado: 'emitido' (pendiente de cobro), 'cobrado' o 'devuelto' (impagado)
INSERT INTO Recibo (id_recibo, id_remesa, id_inscripcion, importe, cuenta_bancaria, fecha_emision, estado) VALUES
(1,  1, 1,  20.00, 'ES9121000418450200051332', '2026-10-01', 'cobrado'),
(2,  1, 2,  20.00, 'ES7921000813610123456789', '2026-10-01', 'cobrado'),
(3,  1, 3,  20.00, 'ES6000491500051234567892', '2026-10-01', 'devuelto'),
(4,  1, 5,  20.00, 'ES9121000418450200051332', '2026-10-01', 'cobrado'),
(5,  1, 6,  20.00, 'ES4801822370420201234567', '2026-10-01', 'cobrado'),
(6,  1, 7,  20.00, 'ES7921000813610123456789', '2026-10-01', 'cobrado'),
(7,  1, 8,  30.00, 'ES2914650100722030876293', '2026-10-01', 'devuelto'),
(8,  1, 10, 15.00, 'ES9121000418450200051332', '2026-10-01', 'cobrado'),
(9,  1, 11, 15.00, 'ES7921000813610123456789', '2026-10-01', 'cobrado'),
(10, 1, 12, 15.00, 'ES6000491500051234567892', '2026-10-01', 'emitido'),
(11, 1, 13, 15.00, 'ES1720852066623456789011', '2026-10-01', 'cobrado'),
(12, 1, 14, 15.00, 'ES4801822370420201234567', '2026-10-01', 'cobrado'),
(13, 1, 15, 25.00, 'ES5520385778983000760236', '2026-10-01', 'emitido'),
(14, 1, 16, 28.00, 'ES2914650100722030876293', '2026-10-01', 'devuelto'),
(15, 1, 17, 40.00, 'ES3600750080390600013654', '2026-10-01', 'cobrado'),
(16, 1, 18, 40.00, 'ES5520385778983000760236', '2026-10-01', 'emitido'),
(17, 1, 19, 25.00, 'ES6000491500051234567892', '2026-10-01', 'cobrado'),
(18, 1, 20, 12.00, 'ES1720852066623456789011', '2026-10-01', 'cobrado'),
(19, 1, 21, 12.00, 'ES4801822370420201234567', '2026-10-01', 'cobrado');

-- Resultado ya importado de la remesa de octubre (los recibos 'emitido' siguen pendientes:
-- 10, 13 y 16, que pueden usarse para probar la importación del fichero de resultados)
UPDATE Recibo SET fecha_resultado = '2026-10-06' WHERE estado IN ('cobrado', 'devuelto');
UPDATE Recibo SET motivo_devolucion = 'Fondos insuficientes' WHERE id_recibo IN (3, 14);
UPDATE Recibo SET motivo_devolucion = 'Cuenta cancelada' WHERE id_recibo = 7;
