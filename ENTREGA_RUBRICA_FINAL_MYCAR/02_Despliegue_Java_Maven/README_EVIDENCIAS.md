# 02 — Despliegue Java / Maven

## Hechos verificados
- `backend/pom.xml` — Java 21, spring-boot-maven-plugin, actuator
- `Dockerfile` raíz — `mvn -B -Dmaven.test.skip=true package` → JRE 21
- Profiles `neon,render`
- Health LIVE UP (auditoría)

## Procedimiento build (referencia)
```
cd backend
./mvnw -B -DskipTests package
# o imagen:
docker build -t mycar-backend .
```

## Capturas pendientes (humanas)
| Pantalla | Lugar | Mostrar | Criterio |
|---|---|---|---|
| Render service | Dashboard Render | Service live + last deploy | C2 |
| Env vars (nombres) | Render | Lista nombres sin valores | C2 |
| Logs deploy | Render | Arranque Spring sin secretos | C2 |
| Taller 80% | Material curso | Avance/observaciones | C2 |
