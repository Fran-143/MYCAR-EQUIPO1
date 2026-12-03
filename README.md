# 🚘 MyCar — Sistema de gestión y mantenimiento vehicular

**Universidad Tecnológica del Perú | Curso Integrador I: Sistemas - Software | Equipo 1 | 2026-II**

## 📌 Descripción del proyecto

MyCar es una aplicación móvil Android desarrollada para facilitar la gestión, el control y el seguimiento del mantenimiento vehicular.

La aplicación permite centralizar la información de los vehículos, registrar mantenimientos, consultar el historial de kilometraje, gestionar documentación vehicular y recibir alertas preventivas.

Su objetivo es contribuir a una mejor planificación del mantenimiento, reduciendo el riesgo de olvidar servicios importantes y facilitando el acceso a la información del vehículo.

## 📱 Descarga de la aplicación

- Versión instalada de referencia: **1.0.56**
- VersionCode: 158
- Plataforma: Android
- Application ID: com.mycar.app
- APK de entrega final: MyCar-1.0.56-vc158-release.apk

[Consultar versiones disponibles y descargar APK](https://github.com/Fran-143/MYCAR-EQUIPO1/releases)

## ⚙️ Funcionalidades principales

| Módulo | Funcionalidades |
|---|---|
| Usuarios | Registro, autenticación, recuperación de acceso y gestión del perfil. |
| Vehículos | Registro, consulta, actualización y gestión de vehículos. |
| Kilometraje | Registro, historial, correcciones y recordatorios. |
| Mantenimiento | Registro, consulta, edición e historial de servicios realizados. |
| Alertas | Programación y seguimiento de alertas preventivas. |
| Talleres | Registro, consulta y gestión de talleres. |
| Documentos vehiculares | Gestión de SOAT, TIVE y licencia de conducir. |
| Suscripciones | Gestión de planes Free y Premium. |
| Notificaciones | Consulta de avisos y configuración de preferencias. |
| Administración | Gestión de usuarios, catálogos e incidencias. |
| Soporte | Registro y seguimiento de solicitudes de asistencia. |

El alcance específico de cada funcionalidad se encuentra documentado en el catálogo de requerimientos del proyecto.

## 🏗️ Arquitectura del sistema

MyCar utiliza una arquitectura cliente-servidor con separación de responsabilidades entre la aplicación móvil, los servicios de negocio y la persistencia de datos.

- **Frontend:** Android, Kotlin y Jetpack Compose.
- **Backend:** Java y Spring Boot.
- **Comunicación:** API REST mediante HTTPS y JSON.
- **Arquitectura móvil:** MVVM.
- **Persistencia:** patrón DAO y Spring JDBC.
- **Base de datos:** PostgreSQL.
- **Migraciones:** Flyway.

## 🛠️ Stack tecnológico

| Tecnología | Finalidad |
|---|---|
| Kotlin | Desarrollo de la aplicación móvil. |
| Jetpack Compose | Construcción de interfaces. |
| Retrofit | Comunicación con la API REST. |
| Java 21 | Desarrollo del backend. |
| Spring Boot | Servicios y lógica de negocio. |
| Spring JDBC | Acceso a datos. |
| PostgreSQL | Almacenamiento de información. |
| Flyway | Control de migraciones de base de datos. |
| Neon | Alojamiento de PostgreSQL. |
| Render | Despliegue del backend. |
| Docker | Contenerización del servicio. |
| Supabase | Almacenamiento de imágenes y archivos. |
| Firebase Cloud Messaging | Notificaciones push. |
| Cloudflare | Automatización de tareas programadas. |
| GitHub Actions | Integración continua. |
| Git y GitHub | Control de versiones. |

## 📂 Estructura del repositorio

- `android/` — Aplicación móvil y pruebas Android.
- `backend/` — API REST, servicios, DAO y pruebas del backend.
- `cloudflare/` — Automatización de tareas.
- `dist/` — Artefactos de distribución.
- `docs/` — Documentación técnica.
- `scripts/` — Scripts de automatización.
- `.github/workflows/` — Flujos de integración continua.

## 🧪 Pruebas de software

El proyecto incorpora pruebas unitarias, pruebas de integración y verificaciones funcionales.

Resultados registrados en la evaluación del workspace correspondiente a la versión 1.0.56:

| Entorno | Aprobadas | Fallidas | Omitidas |
|---|---:|---:|---:|
| Backend — Maven | 657 | 0 | 219 |
| Android — Gradle | 353 | 0 | 0 |
| Total | 1010 | 0 | 219 |

Las pruebas omitidas corresponden a condiciones específicas del entorno de integración.

Adicionalmente, una ejecución histórica de PostgreSQL aislado registró 881 pruebas aprobadas.

Los resultados corresponden a sus respectivos entornos de ejecución y no constituyen una certificación de todas las funcionalidades del APK distribuido.

## 🔐 Seguridad

El sistema incorpora mecanismos de protección como:

- Autenticación mediante JWT.
- Autorización según perfiles y permisos.
- Protección de contraseñas mediante Argon2id.
- Autenticación multifactor administrativa.
- Validación de datos de entrada.
- Consultas SQL parametrizadas.
- Control de acceso a recursos propios.
- Comunicación segura mediante HTTPS.
- Gestión y revocación de sesiones.

## 🌿 Control de versiones

El desarrollo se gestiona mediante Git y GitHub, utilizando ramas para la implementación de funcionalidades, correcciones, integración y despliegue.

- `main`: rama principal de integración.
- `fix/*`: correcciones.
- `ops/*`: tareas operativas.
- `cierre/*`: consolidación de entregables.
- `deploy/render-free`: despliegue del backend.

Las versiones distribuibles se publican mediante GitHub Releases.

## 👥 Equipo de desarrollo

| Integrante | Módulos asignados |
|---|---|
| Francesca | Vehículos, kilometraje, TIVE, administración y soporte. |
| Nayu | Mantenimiento, alertas e historial. |
| Elsa | Usuarios, autenticación, perfil y licencia. |
| Sebastián | Suscripciones, SOAT, talleres y notificaciones. |

## 🎓 Información académica

- Universidad Tecnológica del Perú.
- Carrera: Ingeniería de Sistemas.
- Curso: Curso Integrador I — Sistemas - Software.
- Sección: 39134.
- Grupo: 1.
- Periodo académico: 2026-II.

Proyecto desarrollado con fines académicos.
