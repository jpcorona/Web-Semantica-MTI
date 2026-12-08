# AgenticOps — Andina Distribución

Asistente de operaciones (empresa ficticia) para el curso **Evaluación, Observabilidad y LLMOps**:
FastAPI + agente con RAG y herramientas, golden dataset, guardrails, trazas y CI/CD hacia **Azure Container Apps**.

> Proyecto educativo. Funciona sin claves ni pagos en modo `mock`. La automatización despliega sobre recursos Azure existentes; revisa permisos, secretos, red, costos y seguridad antes de usarlo fuera del laboratorio.

## Local (macOS / zsh)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
```

### Conectar el agente con OpenAI

Crea tu archivo local a partir de la plantilla. El archivo `.env` está excluido de Git y no se incluye en el ZIP del proyecto. No pegues claves en el código, en `.env.example`, en GitHub ni en chats. Si una clave real fue publicada o compartida, revócala y genera otra.

```bash
cp .env.example .env
```

Edita `.env` localmente y añade tu clave:

```dotenv
OPENAI_API_KEY=tu_clave_nueva
```

En dos terminales, desde la raíz del proyecto:

```bash
.venv/bin/python -m uvicorn app.api:app --reload
```

```bash
API_URL=http://127.0.0.1:8000 .venv/bin/streamlit run frontend/app.py
```

Abre <http://127.0.0.1:8501>. El backend usa `gpt-4.1-mini` por defecto; puedes
cambiarlo con `LLM_MODEL` en `.env`. Las llamadas a OpenAI pueden generar cargos
según tu cuenta y uso.

## Datadog en Azure Container Apps

El backend puede exportar trazas APM con `ddtrace-run`, logs JSON de metadatos a
Datadog Logs y métricas DogStatsD de solicitudes, latencia, llamadas a herramientas
y tokens OpenAI, coste estimado y velocidad de respuesta. Los logs enviados a
Datadog no contienen preguntas, respuestas ni argumentos de herramientas. Los
tokens y spans de OpenAI pueden revelar información de uso; configura la retención
y el acceso de Datadog según tus políticas.

### Dashboard de Grafana

El dashboard `dashboards/agenticops-overview.json` consulta las métricas de Datadog
mediante el datasource oficial de Datadog para Grafana. En Grafana configura un
datasource Datadog con una API key y una Application key guardadas como secretos;
después ve a **Dashboards → Import**, carga el JSON y selecciona ese datasource.
Muestra consultas, gasto estimado, latencia, velocidad aproximada de respuesta,
uso por modelo y tokens. Espera a que lleguen métricas nuevas tras desplegar la
instrumentación; los datos históricos anteriores no incluyen coste ni velocidad.

El coste es una estimación con tarifa de referencia para `gpt-4.1-mini` de USD 0.40
por millón de tokens de entrada y USD 1.60 por millón de tokens de salida. Puedes
ajustarla con `LLM_INPUT_COST_USD_PER_1M_TOKENS` y
`LLM_OUTPUT_COST_USD_PER_1M_TOKENS`. Para modelos desconocidos o endpoints OpenAI
compatibles no se emite una métrica de coste. La velocidad es tokens de salida
divididos por la latencia total del agente; no es una medición de streaming del
proveedor.

Para habilitarlo en Azure necesitas una cuenta Datadog, su sitio (`DD_SITE`) y una
API key nueva. No guardes esa clave en Git, `.env.example` ni en el código. Desde
zsh, introdúcela de forma oculta y guárdala como secreto de la Container App:

```zsh
set -a
source deploy/azure-cicd.env
set +a
read -s "DD_KEY?Datadog API key: "
echo
az containerapp secret set \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --secrets "datadog-api-key=$DD_KEY" \
  --output none
unset DD_KEY
```

Configura `DD_API_KEY=secretref:datadog-api-key`, `DD_SITE` con el sitio de tu
organización, `DD_ENV=azure`, `DD_SERVICE=agenticops-api`,
`DD_AGENT_HOST=127.0.0.1` y `DD_TRACE_AGENT_URL=http://127.0.0.1:8126`.
El contenedor del backend ya inicia con `ddtrace-run`. Para que APM y DogStatsD
lleguen a Datadog, agrega el Datadog Agent como contenedor sidecar de la misma
Container App, con `DD_API_KEY` referenciada al mismo secreto, `DD_APM_ENABLED=true`,
`DD_DOGSTATSD_NON_LOCAL_TRAFFIC=true` y puertos 8126/TCP y 8125/UDP accesibles en
la réplica. Azure Container Apps ejecuta los sidecars junto al contenedor principal.

Los logs se envían directamente al intake de Datadog por HTTPS y no dependen de la
recolección de logs del sidecar. Si todavía no creaste la cuenta o el secreto, la
integración permanece inactiva y no interfiere con el chat.

## CI/CD hacia Azure Container Apps

El workflow existente `.github/workflows/ci.yml` fue ampliado para realizar **CI y CD**:

1. En cada Pull Request ejecuta pytest y verifica la sintaxis Python.
2. En `push` a `main`, primero ejecuta las mismas pruebas.
3. Si las pruebas pasan, GitHub Actions se autentica en Azure mediante OIDC.
4. Construye las imágenes de FastAPI y Streamlit, las publica en Azure Container Registry (ACR) y actualiza las dos Container Apps existentes.
5. Espera a que las nuevas revisiones estén listas y comprueba el endpoint de salud de Streamlit cuando el ingress es público.

### Recursos que debes identificar antes de ejecutar

El código no inventa ni crea nombres de infraestructura. Debes completar los nombres reales de tu suscripción en `deploy/azure-cicd.env`. El archivo de ejemplo incluye los nombres de las dos aplicaciones esperadas (`agenticops-api` y `agenticops-web`), pero debes confirmarlos en Azure Portal o con Azure CLI.

```bash
cp deploy/azure-cicd.env.example deploy/azure-cicd.env
code deploy/azure-cicd.env
```

Completa `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP`, `AZURE_ACR_NAME` y `AZURE_ACR_RESOURCE_GROUP`. Si ACR y Container Apps están en el mismo grupo de recursos, repite el mismo valor. Confirma también los nombres de FastAPI y Streamlit. El archivo local está excluido de Git.

### Preparar el Mac

```bash
brew install azure-cli gh
az extension add --name containerapp --upgrade
az login
gh auth login
```

Docker Desktop **no es necesario en el Mac para este pipeline**: las imágenes se construyen en el runner hospedado de GitHub Actions.

### Revisar sin modificar Azure

```bash
chmod +x scripts/azure/*.sh
./scripts/azure/preflight.sh
```

Este comando es de solo lectura. Confirma la suscripción, el Resource Group, el ACR, las dos Container Apps, su modo de revisiones y la variable `API_URL` de Streamlit. La variable `API_URL` debe apuntar al endpoint interno de FastAPI (por ejemplo `http://agenticops-api` si ambas apps comparten el mismo entorno); no puede permanecer en `localhost` ni `127.0.0.1`.

Si ambas aplicaciones están en el mismo Container Apps Environment, puedes usar el nombre corto interno recomendado por Azure. Configúralo una sola vez si `API_URL` no está establecida:

```bash
set -a
source deploy/azure-cicd.env
set +a

az containerapp update \
  --name "$AZURE_WEB_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --set-env-vars "API_URL=http://$AZURE_API_CONTAINER_APP"
```

Ejecuta este ejemplo solo después de cargar las variables del archivo `deploy/azure-cicd.env` en tu terminal y confirmar que ambas apps comparten el mismo Container Apps Environment. Azure resuelve el nombre corto `http://<APP_NAME>` para llamadas internas entre aplicaciones del mismo entorno. Si están en entornos diferentes, utiliza el FQDN interno y valida la conectividad de red antes de desplegar. Verifica además que el backend tenga ingress interno y el frontend ingress público, según la arquitectura definida para el laboratorio.

### Configurar identidades y permisos

Cuando el preflight esté correcto, ejecuta:

```bash
./scripts/azure/prepare-cicd.sh
```

El script pide confirmación antes de realizar cambios. Habilita identidad administrada de sistema en las dos Container Apps para que puedan extraer imágenes privadas de ACR; crea o reutiliza una identidad asignada por el usuario para GitHub Actions; configura una credencial federada OIDC; asigna permisos a ACR, al Resource Group, al entorno y a las dos aplicaciones; y guarda secretos y variables en el repositorio mediante GitHub CLI.

El script detecta si ACR usa RBAC clásico o permisos de repositorio ABAC y selecciona los roles correspondientes. En modo ABAC, los roles Writer/Reader sin condición aplican a todos los repositorios del ACR; puedes restringirlos posteriormente con condiciones por repositorio.

La identidad de GitHub recibe Reader en el Resource Group, el entorno de Container Apps y ACR; permiso de push en ACR; y Container Apps Contributor en las dos aplicaciones. Este último rol permite administrar las apps asignadas, incluida su eliminación, por lo que se limita a esos dos recursos. La cuenta que ejecuta el script necesita permisos para crear identidades y asignaciones RBAC (por ejemplo, Managed Identity Contributor y User Access Administrator/Owner en los ámbitos correspondientes). Si no los tienes, solicita la preparación a un administrador.

### Configuración OIDC de este repositorio

El repositorio configurado en el proyecto es `jpcorona/agentic-ops-azure-cicd`. Fue creado después del 15 de julio de 2026, por lo que GitHub usa el formato de subject OIDC inmutable con ID del propietario y del repositorio. El script obtiene los identificadores desde GitHub API y genera el subject de `main`; no debes reemplazarlo por el formato antiguo basado solo en nombres.

### Secrets y variables que crea el script

**GitHub Secrets** (valores de identidad): `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`.

**GitHub Variables** (nombres de infraestructura): `AZURE_RESOURCE_GROUP`, `AZURE_ACR_NAME`, `AZURE_ACR_RESOURCE_GROUP`, `AZURE_API_CONTAINER_APP`, `AZURE_WEB_CONTAINER_APP`.

No se guarda un `AZURE_CLIENT_SECRET`: la autenticación usa OIDC y tokens de corta duración.

### Publicar el workflow

Después de revisar los cambios y ejecutar las pruebas localmente:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q

git status
git add .
git commit -m "Agrega CI/CD hacia Azure Container Apps"
git push origin main
```

El `git add .` se usa aquí después de verificar que `deploy/azure-cicd.env`, `.env`, `.venv` y archivos locales estén ignorados. Revisa siempre `git status` antes del commit.

### Cómo funciona el pipeline

- **Pull Request:** ejecuta pruebas, pero no despliega.
- **Push a `main`:** ejecuta pruebas y, si pasan, despliega.
- **Tag de imagen:** usa el SHA completo del commit para identificar exactamente el código desplegado.
- **FastAPI:** se construye desde el `Dockerfile` de la raíz. `APP_VERSION` recibe el SHA del commit.
- **Streamlit:** se construye desde `frontend/Dockerfile` usando `frontend/` como contexto.
- **Azure Container Apps:** el workflow actualiza únicamente la imagen. Conserva las variables de entorno y los secretos que ya están configurados en cada Container App.
- **Revisiones:** el workflow espera que `latestRevisionName` coincida con `latestReadyRevisionName`. Para este pipeline de aula se exige modo `Single`; si las apps usan `Multiple`, se detiene para no dejar una revisión nueva sin tráfico.

### Verificar y revisar logs

```bash
./scripts/azure/verify-deployment.sh
```

El script muestra estado, revisión, FQDN, revisiones recientes y logs de consola de ambas aplicaciones. También puedes consultar directamente:

```bash
az containerapp logs show -n agenticops-api -g "$AZURE_RESOURCE_GROUP" --type console --tail 100
az containerapp logs show -n agenticops-web -g "$AZURE_RESOURCE_GROUP" --type console --tail 100
```

### Límites del laboratorio

- El pipeline actualiza aplicaciones existentes; no crea ni elimina Container Apps, ACR o entornos.
- No modifica `API_URL`, claves OpenAI, secretos de Datadog, ingress, CPU, memoria ni reglas de escalado.
- El backend se valida por estado de revisión de Azure porque su ingress se espera interno; el frontend se prueba por HTTP si su ingress es público.
- Si el despliegue falla, revisa GitHub Actions y los logs de Container Apps antes de repetirlo.
- El workflow no borra imágenes antiguas ni elimina recursos; revisa retención y costos de ACR/Container Apps por separado.

La compatibilidad de metadatos con Google Cloud Run se conserva en `app/cloud.py` para no romper las pruebas y ejercicios previos; el flujo de CI/CD de este repositorio ahora apunta a Azure Container Apps.

## Compatibilidad heredada con Google Cloud Run

Las variables `K_SERVICE`, `K_REVISION` y el encabezado `X-Cloud-Trace-Context` siguen soportados por `app/cloud.py` para mantener los ejercicios de la clase anterior. No forman parte del pipeline Azure descrito arriba.

## Guion docente de la clase

El guion literal, con pasos para Mac/VS Code, explicaciones de cada comando, lectura del workflow, práctica de fallo controlado y diagnóstico, está en [`docs/CI_CD_AZURE.md`](docs/CI_CD_AZURE.md).

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | estado, versión desplegada y proveedor LLM |
| POST | `/chat` | `{"question": "..."}` → respuesta, fuentes, herramientas, `trace_id` |

## Workshop LLMOps — Centro de control

Consulta [el guion de 120 minutos](docs/CLASE_LLMOPS_120_MIN.md). Arranca el backend y frontend como indica el guion; en Streamlit aparecen las páginas Dashboard LLMOps y Evaluación de calidad. El endpoint `GET /metrics/summary` entrega metadatos sin texto de conversación. Los reportes de evaluación se importan desde `results/`. Uso local y privado; no incluye autenticación ni almacenamiento distribuido.
