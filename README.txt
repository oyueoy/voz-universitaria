VOZ UNIVERSITARIA — PROTOTIPO DE DEMOSTRACIÓN PARA RENDER

Este proyecto es una demostración técnica. NO es un canal oficial de la UABCS
y NO está autorizado para recibir quejas reales ni información sensible.

FUNCIONES INCLUIDAS
- Registro de quejas y reportes de situaciones de riesgo.
- Título, categoría y descripción.
- Verificación de cuenta de demostración. El ID y la contraseña no se guardan
  junto con el reporte ni se muestran en el panel.
- Generación de folio aleatorio; la base de datos almacena el hash del folio.
- Consulta del estado del reporte por folio.
- Estados: Pendiente, En revisión, Canalizado y Archivado.
- Mensajería bidireccional por folio entre quien reporta y administración.
- Panel administrativo con reportes activos y archivados.
- Advertencia de que el prototipo no atiende emergencias.

REQUISITOS E INSTALACIÓN
1. Instala Python en Windows.
2. Abre CMD dentro de esta carpeta.
3. Ejecuta: py -m pip install -r requirements.txt
4. Ejecuta: py app.py
5. Abre: http://127.0.0.1:5000

DESPLIEGUE DE DEMOSTRACIÓN EN RENDER
- Este paquete está preparado técnicamente para un despliegue de prueba.
- En Render usa Build Command: pip install -r requirements.txt
- En Render usa Start Command: gunicorn app:app
- Configura las variables SECRET_KEY (cadena aleatoria larga), ADMIN_USER y ADMIN_PASSWORD (credenciales nuevas y únicas).
- No uses las credenciales predeterminadas en un servicio público.
- El archivo SQLite local no es almacenamiento persistente en Render Free: los datos pueden desaparecer al reiniciar, suspender o desplegar el servicio.
- Usa exclusivamente cuentas, folios y reportes ficticios. No cargues datos reales.

CUENTAS FICTICIAS DE ESTUDIANTE
IDs: A001, A002, A003
Contraseña: demo1234

PANEL ADMINISTRATIVO DE DEMOSTRACIÓN
URL: http://127.0.0.1:5000/admin/login
Usuario: admin
Contraseña: cambiar123

ADMINISTRAR ESTUDIANTES DE DEMOSTRACIÓN
- py estudiantes.py agregar A100
- py estudiantes.py importar lista.csv (columnas: id,contrasena)
- py estudiantes.py eliminar A100
- py estudiantes.py listar

NOTAS SOBRE EL ANONIMATO Y EL FOLIO
- El folio es una credencial de acceso al seguimiento. Cualquier persona que lo
  conozca puede consultar el reporte y enviar mensajes en este prototipo.
- El folio se muestra una sola vez al enviar el reporte. Debe guardarse de forma
  segura. No se almacena el folio en texto plano, sino su hash.
- La plataforma no pide un nombre, pero eso por sí solo NO garantiza anonimato
  absoluto. La infraestructura, registros, metadatos, copias de seguridad y
  detalles narrados en el propio reporte pueden permitir identificar a alguien.
- La verificación estudiantil actual usa una base local de IDs y hashes de
  contraseñas de demostración. Para una implementación real se debe estudiar
  una integración institucional autorizada que no revele la identidad a quienes
  atienden los reportes.

ADVERTENCIA DE SEGURIDAD
- No ingresar IDs reales, nombres, datos personales ni reportes reales.
- No usar este prototipo para recibir casos reales. El despliegue público solo debe ser una demostración temporal con datos completamente ficticios.
- Las credenciales predeterminadas admin/cambiar123 y la clave local de sesión
  NO deben utilizarse en el servicio público. En Render configura SECRET_KEY,
  ADMIN_USER y ADMIN_PASSWORD con valores nuevos, largos y únicos.
- Aunque Render proporcione HTTPS, todavía faltan controles de producción como
  protección CSRF, autenticación institucional, auditoría, política de retención
  y un protocolo de respuesta a incidentes.
- Antes de cualquier operación, la Defensoría y las áreas institucionales
  competentes deben revisar y aprobar privacidad, seguridad, responsables,
  plazos de atención, canalización, conservación de datos y atención de riesgos.
- Ante peligro inmediato, acudir a servicios de emergencia y autoridades
  competentes; no esperar respuesta mediante el folio.
