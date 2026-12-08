# Guion docente: CI/CD de AgenticOps hacia Azure Container Apps

**Curso 5: Evaluación, Observabilidad y LLMOps · Promoción 3**  
**Duración prevista: 2 horas · Modalidad: 100 % práctica**  
**Entorno: macOS + Visual Studio Code + Terminal integrada**

> Este guion continúa el proyecto real `agentic-ops-azure` que compartiste. No crea una aplicación nueva ni reemplaza FastAPI, Streamlit, RAG, datasets, evaluaciones o dashboards. La actividad convierte el workflow de pruebas que ya existía en un pipeline CI/CD que, después de aprobar las pruebas, publica las imágenes en ACR y actualiza las dos Container Apps existentes.

---

## Antes de comenzar: qué debe estar preparado

Abre el proyecto `agentic-ops-azure` en Visual Studio Code. Trabajaremos siempre desde la terminal integrada de VS Code en macOS.

El repositorio que aparece configurado en el `.git` del ZIP es:

```text
jpcorona/agentic-ops-azure-cicd
```

La rama principal es `main`.

El proyecto original ya contiene:

- Backend FastAPI y agente.
- Frontend Streamlit.
- RAG, documentos de conocimiento y herramientas.
- Datasets y evaluaciones.
- Pruebas automatizadas.
- Dockerfile del backend en la raíz.
- Dockerfile del frontend en `frontend/`.
- Workflow de CI en `.github/workflows/ci.yml`.
- Instrumentación de logs y Datadog.

En esta continuación se conservan esos componentes. Se amplía el workflow que ya existía; no se crea una segunda aplicación.

### Qué se agregó al proyecto

- Compatibilidad de metadatos de ejecución con Azure Container Apps.
- La ruta `/health` informa también la plataforma y la revisión.
- `APP_VERSION` puede recibir el SHA del commit durante el build de Docker.
- Un workflow que ejecuta pruebas, construye las dos imágenes, las publica en ACR y actualiza FastAPI y Streamlit.
- Scripts de preflight, preparación de identidades y verificación del despliegue.
- Configuración de ejemplo para los nombres reales de Azure.

La batería de pruebas pasó de 45 a **50 pruebas** después de agregar las pruebas de Azure. En esta copia de trabajo se ejecutaron las 50 pruebas y todas aprobaron.

### Lo que NO vamos a hacer

- No vamos a crear otra aplicación FastAPI.
- No vamos a volver a construir el frontend Streamlit.
- No vamos a desplegar manualmente con `az containerapp up`.
- No vamos a subir `.env`, claves, `.venv` ni credenciales a GitHub.
- No vamos a crear ni borrar Container Apps o ACR automáticamente.
- No vamos a modificar las variables de entorno y secretos que ya están configurados en Azure, excepto la configuración de autenticación de ACR que se prepara una sola vez.

---

## La idea que debes transmitir a los alumnos

### LEE LITERALMENTE

«Hasta ahora nosotros desarrollábamos nuestra aplicación en el Mac, subíamos el código a GitHub y podíamos ejecutar pruebas automáticas. Pero todavía nos faltaba un paso importante: cuando modificábamos el código, teníamos que entrar a Azure y actualizar manualmente las aplicaciones.

Hoy vamos a automatizar ese proceso.

La idea es sencilla: yo modifico una línea de código en Visual Studio Code, guardo el cambio y ejecuto `git push`. GitHub recibe el código, ejecuta las pruebas, construye las imágenes Docker, las publica en Azure Container Registry y finalmente actualiza nuestras aplicaciones en Azure Container Apps.

Eso es CI/CD.

CI significa integración continua. Es la parte que comprueba que el código funciona.

CD significa entrega o despliegue continuo. Es la parte que publica una versión nueva de nuestra aplicación.

No queremos que cualquier código defectuoso llegue a producción. Por eso, el despliegue solo podrá ejecutarse cuando las pruebas hayan terminado correctamente».

### Muestra esta arquitectura

```text
MAC + VISUAL STUDIO CODE
        |
        | git push
        v
GITHUB: repositorio AgenticOps
        |
        v
GITHUB ACTIONS
        |
        +---- 1. Instalar dependencias
        |
        +---- 2. Ejecutar pytest
        |
        +---- 3. Construir Docker FastAPI
        |
        +---- 4. Construir Docker Streamlit
        |
        v
AZURE CONTAINER REGISTRY
        |
        | imágenes etiquetadas con el SHA del commit
        v
AZURE CONTAINER APPS
        |
        +---- agenticops-api  (FastAPI)
        |
        +---- agenticops-web  (Streamlit)
```

### EXPLICA

«Fíjense que GitHub Actions no reemplaza a Azure. GitHub Actions automatiza el trabajo y Azure sigue ejecutando nuestras aplicaciones.

Azure Container Registry guarda las imágenes de los contenedores. Azure Container Apps ejecuta esas imágenes.

El pipeline no sube el código Python directamente a Container Apps. Primero lo empaqueta en imágenes Docker. Después publica esas imágenes en ACR y le indica a Container Apps qué imagen debe ejecutar».

---

# Parte 1. Abrir el proyecto correcto en Mac

### LEE LITERALMENTE

«Primero vamos a comprobar que estamos trabajando sobre el mismo proyecto de la clase anterior. No queremos abrir una carpeta nueva ni perder la conexión con nuestro repositorio de GitHub».

### EN VS CODE

1. Abre Visual Studio Code.
2. Selecciona **File → Open Folder**.
3. Abre la carpeta `agentic-ops-azure`.
4. Selecciona **Terminal → New Terminal**.

La terminal debe abrirse en la raíz del proyecto.

### EJECUTA

```bash
pwd
ls -la
git status
git branch --show-current
git remote -v
```

### EXPLICA CADA COMANDO

- `pwd`: muestra la carpeta donde estamos trabajando.
- `ls -la`: muestra los archivos, incluidos los ocultos.
- `git status`: informa si tenemos cambios pendientes.
- `git branch --show-current`: muestra la rama actual.
- `git remote -v`: muestra a qué repositorio remoto está conectado Git.

### RESULTADO ESPERADO

La rama debe ser `main` o la rama de trabajo que hayas elegido. El remoto esperado es:

```text
https://github.com/jpcorona/agentic-ops-azure-cicd.git
```

Si el remoto es distinto, detente y confirma que abriste la carpeta correcta. No cambies el remoto a ciegas.

### LEE LITERALMENTE

«Esta es una parte muy importante de trabajar profesionalmente. Antes de modificar un proyecto, siempre verificamos dónde estamos, en qué rama estamos y a qué repositorio vamos a enviar los cambios».

---

# Parte 2. Entender qué hace cada herramienta

### LEE LITERALMENTE

«Vamos a separar las responsabilidades. Git controla las versiones del código. GitHub almacena el repositorio remoto. GitHub Actions ejecuta automatizaciones. Docker empaqueta nuestra aplicación. Azure Container Registry almacena las imágenes. Azure Container Apps ejecuta los contenedores.

No son herramientas que hagan lo mismo. Cada una cumple una función distinta».

| Herramienta | Función en este laboratorio |
|---|---|
| Git | Historial y control de versiones |
| GitHub | Repositorio remoto |
| GitHub Actions | Automatización CI/CD |
| Docker | Construcción de imágenes |
| Azure Container Registry | Almacenamiento de imágenes |
| Azure Container Apps | Ejecución de FastAPI y Streamlit |
| OIDC | Autenticación de GitHub Actions en Azure sin contraseña fija |

### EXPLICA QUÉ ES UNA IMAGEN DOCKER

«Una imagen Docker es un paquete que contiene nuestra aplicación y lo necesario para ejecutarla: el código, las dependencias y la configuración de arranque.

En nuestro proyecto tenemos dos aplicaciones, por lo tanto construiremos dos imágenes:

- Una imagen para FastAPI.
- Otra imagen para Streamlit.

No necesitamos instalar Docker Desktop en el Mac para ejecutar este pipeline. Las imágenes se construirán en los servidores de GitHub Actions».

---

# Parte 3. Preparar las herramientas del Mac

### LEE LITERALMENTE

«Ahora vamos a comprobar las herramientas que necesitamos. Todo lo que haremos localmente se ejecutará desde la terminal integrada de Visual Studio Code».

### EJECUTA

```bash
python3 --version
git --version
az version
gh --version
```

### EXPLICA

- Python ejecuta el backend, las pruebas y los scripts del proyecto.
- Git permite registrar y publicar los cambios.
- `az` es Azure CLI, la herramienta para consultar y administrar Azure.
- `gh` es GitHub CLI, que nos permite consultar el repositorio y configurar sus secretos y variables.

Si falta Azure CLI o GitHub CLI y tienes Homebrew instalado:

```bash
brew install azure-cli gh
```

Actualiza el grupo de comandos de Container Apps:

```bash
az extension add --name containerapp --upgrade
```

Inicia sesión:

```bash
az login
gh auth login
```

### QUÉ DEBES VER

- Azure CLI debe mostrar una versión instalada.
- GitHub CLI debe confirmar la autenticación.
- Azure CLI debe permitir consultar la suscripción.

Comprueba:

```bash
az account show --output table
gh auth status
```

### ACLARACIÓN DOCENTE

«La sesión de Azure que abrimos en el Mac sirve para preparar la infraestructura y los permisos. Más adelante, cuando GitHub Actions ejecute el pipeline, no utilizará nuestra sesión personal del Mac. Se autenticará mediante OIDC».

---

# Parte 4. Identificar los recursos reales de Azure

**No inventes el nombre del Resource Group ni del ACR.** El ZIP confirma los nombres esperados de las aplicaciones, pero el grupo de recursos y el registro deben comprobarse en la suscripción del alumno.

### LEE LITERALMENTE

«Antes de automatizar un despliegue, debemos saber exactamente a qué recursos vamos a desplegar. No vamos a crear recursos nuevos por suposición. Primero vamos a consultar lo que ya existe».

### EJECUTA

```bash
az account list --output table
az group list --output table
```

Después selecciona la suscripción correcta:

```bash
az account set --subscription "ID_O_NOMBRE_DE_TU_SUSCRIPCION"
```

Lista los Container Apps del grupo de recursos que corresponda:

```bash
az containerapp list \
  --resource-group "NOMBRE_REAL_DEL_RESOURCE_GROUP" \
  --output table
```

Lista los registros ACR:

```bash
az acr list --output table
```

### EXPLICA

«El Resource Group es el contenedor lógico de recursos de Azure. Dentro podemos tener las aplicaciones, identidades, redes y otros servicios.

Azure Container Registry es un recurso diferente. Puede estar en el mismo Resource Group o en otro. Por eso nuestra configuración contempla ambos nombres por separado».

### NOMBRES ESPERADOS DEL PROYECTO

| Recurso | Nombre esperado | Qué confirmar |
|---|---|---|
| Backend | `agenticops-api` | Que exista y corresponda a FastAPI |
| Frontend | `agenticops-web` | Que exista y corresponda a Streamlit |
| Resource Group | No se fija aquí | Consultar Azure |
| ACR | No se fija aquí | Consultar Azure |
| Container Apps Environment | No se fija aquí | Consultar Azure |

**Importante:** el README original contenía un ejemplo de Resource Group con un nombre que no debemos asumir como correcto. Usa el valor real que aparezca en tu suscripción.

---

# Parte 5. Crear el archivo local de configuración

### LEE LITERALMENTE

«Para no escribir los nombres de infraestructura en todos los comandos, vamos a utilizar un archivo de configuración local.

Este archivo nos ayuda a reutilizar los mismos nombres. No es el archivo de secretos de OpenAI. Es una configuración de infraestructura que no queremos publicar en GitHub».

### EN VS CODE

En el explorador de archivos abre:

```text
deploy/azure-cicd.env.example
```

Copia el archivo con el nombre:

```text
deploy/azure-cicd.env
```

Puedes hacerlo desde la terminal:

```bash
cp deploy/azure-cicd.env.example deploy/azure-cicd.env
open -a "Visual Studio Code" deploy/azure-cicd.env
```

Si el comando `open -a` no abre VS Code, busca `deploy/azure-cicd.env` en el explorador de archivos de VS Code y ábrelo desde allí. Completa los valores reales:

```dotenv
AZURE_SUBSCRIPTION_ID=ID_REAL_DE_SUSCRIPCION
AZURE_RESOURCE_GROUP=RESOURCE_GROUP_REAL
AZURE_ACR_NAME=ACR_REAL
AZURE_ACR_RESOURCE_GROUP=RESOURCE_GROUP_DEL_ACR
AZURE_API_CONTAINER_APP=agenticops-api
AZURE_WEB_CONTAINER_APP=agenticops-web
AZURE_GITHUB_IDENTITY_NAME=agenticops-github-deploy
GITHUB_REPOSITORY=jpcorona/agentic-ops-azure-cicd
```

Si el ACR está en el mismo grupo de recursos que las Container Apps, escribe el mismo nombre en ambos campos.

### EXPLICA

«Este archivo se mantiene en nuestro Mac. Está excluido de Git mediante `.gitignore`. No lo subimos al repositorio. El workflow de GitHub recibe los nombres de los recursos mediante GitHub Variables y los identificadores de autenticación mediante GitHub Secrets».

Comprueba que Git lo ignora:

```bash
git check-ignore deploy/azure-cicd.env
```

El comando debe mostrar la ruta del archivo. Si no la muestra, detente y revisa `.gitignore`.

---

# Parte 6. Ejecutar el preflight de Azure

### LEE LITERALMENTE

«Ahora vamos a realizar una inspección previa. En operaciones reales no conviene ejecutar un despliegue sin validar primero los recursos de destino.

Este script solamente consulta Azure. No crea identidades, no asigna permisos y no actualiza aplicaciones».

### EJECUTA

```bash
chmod +x scripts/azure/*.sh
./scripts/azure/preflight.sh
```

### EXPLICA QUÉ COMPRUEBA

1. Que la sesión esté en la suscripción correcta.
2. Que el Resource Group exista.
3. Que el ACR exista.
4. Que las dos Container Apps existan.
5. Que podamos leer sus revisiones.
6. Que podamos conocer su modo de revisiones.
7. Que Streamlit tenga una variable `API_URL` configurada.

### QUÉ DEBES REVISAR

**Backend FastAPI**

Debe ser la aplicación `agenticops-api`. En la arquitectura prevista su ingress es interno.

**Frontend Streamlit**

Debe ser `agenticops-web`. En la arquitectura prevista su ingress es público.

**API_URL**

Streamlit no debe intentar llamar a `127.0.0.1:8000` cuando está desplegado en Azure. Debe llamar al endpoint interno de FastAPI, por ejemplo `http://agenticops-api` cuando ambas apps comparten el mismo entorno.

### LEE LITERALMENTE

«Cuando ejecutamos una aplicación local, `127.0.0.1` significa nuestro propio computador. Pero cuando Streamlit y FastAPI están en dos contenedores distintos, `127.0.0.1` dentro del frontend ya no apunta al backend. Por eso necesitamos configurar la dirección interna del backend».

Si `API_URL` no está configurada y ambas aplicaciones comparten el mismo Container Apps Environment, puedes utilizar el nombre corto interno de FastAPI:

```bash
set -a
source deploy/azure-cicd.env
set +a

echo "http://$AZURE_API_CONTAINER_APP"
```

Comprueba el valor con el equipo antes de modificar la configuración de Streamlit. Si ambas aplicaciones comparten el mismo Container Apps Environment, configura el nombre corto interno:

```bash
az containerapp update \
  --name "$AZURE_WEB_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --set-env-vars "API_URL=http://$AZURE_API_CONTAINER_APP"
```

Azure admite llamar a otra Container App del mismo entorno mediante `http://<APP_NAME>`. Si las aplicaciones están en entornos distintos, no uses el nombre corto: valida el FQDN interno y la conectividad de red antes de configurar `API_URL`.

Este comando modifica la configuración de la aplicación y puede crear una nueva revisión. No lo ejecutes si `API_URL` ya está correctamente configurada.

### MODO DE REVISIONES

El workflow de esta clase trabaja con el modo `Single`. Si una aplicación usa `Multiple`, el pipeline se detiene para no crear una nueva revisión sin cambiar el tráfico.

No cambies el modo automáticamente. Si Azure muestra `Multiple`, revisa primero la estrategia de tráfico con el responsable de la aplicación.

---

# Parte 7. Comprender la autenticación OIDC

### LEE LITERALMENTE

«Llegamos a una parte fundamental de CI/CD: la seguridad.

GitHub necesita autenticarse en Azure para poder publicar imágenes y actualizar nuestras aplicaciones.

Una forma antigua de hacerlo era guardar un usuario, una contraseña o un secreto de aplicación en GitHub. Ese secreto podía vencer, filtrarse o quedar expuesto.

Hoy vamos a utilizar OIDC, que permite que GitHub solicite un token de identidad de corta duración y Azure valide que el token viene del repositorio y de la rama autorizada».

### EXPLICA CON ESTA ANALOGÍA

«Piensen en OIDC como una credencial temporal. GitHub se presenta ante Azure y dice: soy este repositorio, estoy ejecutando este workflow y vengo desde la rama `main`. Azure comprueba que esa identidad está autorizada y entrega un token para trabajar.

No estamos guardando una contraseña permanente».

### QUÉ VAMOS A CREAR

- Una identidad administrada asignada por el usuario para GitHub Actions.
- Una credencial federada que confía en el repositorio.
- Permisos para publicar imágenes en ACR.
- Permisos para actualizar las dos Container Apps.
- Secrets y Variables en GitHub.

### SUBJECT OIDC DE ESTE REPOSITORIO

El repositorio fue creado después del 15 de julio de 2026. Por eso utiliza el formato inmutable de GitHub, que incorpora los IDs del propietario y del repositorio.

El subject esperado para la rama `main` es:

```text
repo:jpcorona@30583333/agentic-ops-azure-cicd@1478702561:ref:refs/heads/main
```

El script obtiene esos identificadores desde GitHub API para evitar que tengamos que copiarlos manualmente.

### EXPLICA

«La parte importante es que Azure no confiará en cualquier repositorio llamado AgenticOps. Confiará en este repositorio concreto, con sus identificadores, y solamente en la rama `main`».

---

# Parte 8. Preparar las identidades y los permisos

**Esta sección modifica recursos de Azure.** Ejecuta el script únicamente después de verificar los nombres y contar con autorización.

### LEE LITERALMENTE

«Ya verificamos que los recursos existen. Ahora vamos a preparar los permisos para que GitHub pueda realizar el despliegue.

También necesitamos que las propias Container Apps puedan descargar imágenes privadas desde ACR. Para eso utilizaremos identidades administradas».

### EXPLICA LAS DOS IDENTIDADES

**Identidad de GitHub Actions**

Tiene permiso para:

- Leer los metadatos necesarios del ACR.
- Publicar imágenes en ACR.
- Actualizar FastAPI.
- Actualizar Streamlit.

**Identidades de las Container Apps**

Cada aplicación tendrá una identidad administrada de sistema que le permitirá extraer su imagen privada desde ACR.

### EJECUTA

```bash
./scripts/azure/prepare-cicd.sh
```

El script mostrará los recursos identificados y pedirá confirmación. Escribe `SI` solamente si los nombres son correctos.

### EXPLICA QUÉ HACE EL SCRIPT

1. Comprueba la sesión de Azure.
2. Verifica el Resource Group, ACR y las dos Container Apps.
3. Consulta el modo de permisos de ACR.
4. Habilita identidad administrada de sistema en FastAPI y Streamlit.
5. Asigna permisos de lectura de imágenes a las identidades de las aplicaciones.
6. Configura las dos aplicaciones para usar su identidad al descargar imágenes desde ACR.
7. Crea o reutiliza la identidad de GitHub Actions.
8. Asigna los permisos de publicación y actualización.
9. Crea la credencial federada OIDC para `main`.
10. Guarda los Secrets y Variables del repositorio con GitHub CLI.

### DIFERENCIA ENTRE RBAC Y ABAC EN ACR

El script consulta `roleAssignmentMode`.

Si ACR usa RBAC clásico, selecciona:

- `AcrPush` para GitHub Actions.
- `AcrPull` para las Container Apps.

Si ACR usa permisos de repositorio ABAC, selecciona:

- `Container Registry Repository Writer` para GitHub Actions.
- `Container Registry Repository Reader` para las Container Apps.

En el modo ABAC, el script asigna esos roles sin condición por repositorio. Eso otorga acceso a todos los repositorios del ACR. Para un entorno empresarial se recomienda restringir las asignaciones con condiciones por repositorio.

### QUÉ PERMISOS NECESITA TU CUENTA

La cuenta que ejecuta el script debe poder crear identidades administradas y asignar roles. Habitualmente se necesita `Managed Identity Contributor` y `User Access Administrator` o `Owner` en los ámbitos correspondientes. La identidad de GitHub recibe `Container Apps Contributor` solo sobre las dos apps; ese rol incluye permisos de administración y eliminación, por lo que su alcance se limita a esos dos recursos. En una implementación empresarial se puede reemplazar por un rol personalizado sin permiso de eliminación.

Si aparece `AuthorizationFailed`, no intentes elevar permisos por tu cuenta. Solicita la asignación al administrador de Azure.

### DESPUÉS DEL SCRIPT

Espera unos minutos para que se propaguen las asignaciones RBAC. Si el primer intento de push o pull devuelve 401/403, revisa el rol asignado y espera la propagación antes de repetir.

---

# Parte 9. Revisar Secrets y Variables de GitHub

### LEE LITERALMENTE

«Ahora vamos a GitHub. Una vez que la identidad está preparada en Azure, necesitamos que el workflow conozca los identificadores de autenticación y los nombres de los recursos.

Los identificadores de autenticación los guardamos como Secrets. Los nombres de infraestructura se guardan como Variables».

### EN VS CODE / TERMINAL

```bash
gh secret list --repo jpcorona/agentic-ops-azure-cicd
gh variable list --repo jpcorona/agentic-ops-azure-cicd
```

### DEBES ENCONTRAR ESTOS SECRETS

```text
AZURE_CLIENT_ID
AZURE_TENANT_ID
AZURE_SUBSCRIPTION_ID
```

### Y ESTAS VARIABLES

```text
AZURE_RESOURCE_GROUP
AZURE_ACR_NAME
AZURE_ACR_RESOURCE_GROUP
AZURE_API_CONTAINER_APP
AZURE_WEB_CONTAINER_APP
```

### EXPLICA

«Un Secret es un valor que no queremos que aparezca en el código ni en el repositorio. Una Variable es un parámetro de configuración, como el nombre del Resource Group o de una Container App.

Fíjense que no necesitamos `AZURE_CLIENT_SECRET`. La autenticación se realiza mediante OIDC».

---

# Parte 10. Entender el workflow existente

Abre en VS Code:

```text
.github/workflows/ci.yml
```

### LEE LITERALMENTE

«Este archivo es el corazón de nuestra automatización. Está escrito en YAML. YAML es un formato de texto utilizado para describir configuraciones y procesos.

No es un programa Python. Es una receta que GitHub Actions interpreta para ejecutar una serie de pasos».

### PRIMER BLOQUE: CUÁNDO SE EJECUTA

```yaml
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  workflow_dispatch:
```

**Explica:**

- `push`: se ejecuta cuando enviamos cambios a `main`.
- `pull_request`: se ejecuta cuando abrimos o actualizamos un Pull Request hacia `main`.
- `workflow_dispatch`: permite iniciar el workflow manualmente desde GitHub.

«Esto nos permite validar los cambios antes de integrarlos y desplegar automáticamente después de que llegan a la rama principal».

### SEGUNDO BLOQUE: PERMISOS

```yaml
permissions:
  contents: read
```

«El workflow necesita leer el contenido del repositorio. No le estamos entregando permisos de escritura sobre el código».

El permiso adicional `id-token: write` aparece solamente en el job de despliegue. Ese permiso permite solicitar el token OIDC para autenticarse en Azure.

### TERCER BLOQUE: JOB DE PRUEBAS

```yaml
jobs:
  test:
    name: 1. Pruebas y calidad
    runs-on: ubuntu-latest
```

«Un job es un conjunto de pasos que GitHub ejecuta en una máquina virtual. En este caso, la máquina es Linux Ubuntu, no nuestro Mac».

El job configura:

```yaml
env:
  LLM_PROVIDER: mock
  LOG_TO_STDOUT: "0"
  OPENAI_API_KEY: ""
```

«Esto es importante. Las pruebas no necesitan consumir OpenAI ni utilizar una clave real. Trabajamos en modo mock, de forma reproducible y sin generar cargos por llamadas al modelo».

Luego revisa los pasos:

```yaml
- uses: actions/checkout@v7
```

Descarga el repositorio.

```yaml
- uses: actions/setup-python@v7
  with:
    python-version: "3.12"
```

Prepara Python 3.12 en el runner.

```yaml
- run: python -m pip install -r requirements.txt
```

Instala las dependencias.

```yaml
- run: python -m pytest -q
```

Ejecuta las pruebas automatizadas.

```yaml
- run: python -m compileall -q app frontend evals
```

Comprueba la sintaxis de los módulos Python.

### CUARTO BLOQUE: JOB DE DESPLIEGUE

Busca:

```yaml
deploy:
  needs: test
```

«Esta línea es una de las más importantes. `needs: test` significa que el despliegue depende del job de pruebas.

Si las pruebas fallan, el despliegue no se ejecuta».

Luego:

```yaml
if: github.event_name != 'pull_request' && github.ref == 'refs/heads/main'
```

«Esta condición impide desplegar desde un Pull Request. Solo se despliega cuando el evento no es un Pull Request y la rama es `main`».

### QUINTO BLOQUE: OIDC

```yaml
permissions:
  contents: read
  id-token: write
```

«El permiso `id-token: write` permite a GitHub emitir el token OIDC. No significa que el workflow pueda modificar el repositorio. Es el permiso necesario para autenticarse ante Azure mediante identidad federada».

Después:

```yaml
- name: Autenticarse en Azure mediante OIDC
  uses: azure/login@v3
```

«Este paso establece la sesión de Azure dentro del runner de GitHub. No utiliza una contraseña fija».

### SEXTO BLOQUE: CONSTRUIR LAS IMÁGENES

Backend:

```bash
docker build --pull \
  --build-arg APP_VERSION="$IMAGE_TAG" \
  --file Dockerfile \
  --tag "$ACR_LOGIN_SERVER/agenticops-api:$IMAGE_TAG" \
  .
```

Frontend:

```bash
docker build --pull \
  --file frontend/Dockerfile \
  --tag "$ACR_LOGIN_SERVER/agenticops-web:$IMAGE_TAG" \
  frontend
```

**Explica línea por línea:**

- `docker build`: construye una imagen.
- `--pull`: comprueba la imagen base más reciente.
- `--file`: indica qué Dockerfile utilizar.
- `--tag`: asigna un nombre y una versión.
- `.`: indica el contexto de construcción de la aplicación.
- `frontend`: indica que el contexto del frontend está dentro de esa carpeta.

«No usamos la etiqueta `latest` como única referencia. Usamos el SHA del commit. Así podemos saber exactamente qué versión de código está desplegada».

### SÉPTIMO BLOQUE: PUBLICAR EN ACR

```bash
docker push "$ACR_LOGIN_SERVER/agenticops-api:$IMAGE_TAG"
docker push "$ACR_LOGIN_SERVER/agenticops-web:$IMAGE_TAG"
```

«Ahora las imágenes salen del runner de GitHub y se almacenan en Azure Container Registry. ACR no ejecuta la aplicación: solamente guarda las imágenes».

### OCTAVO BLOQUE: ACTUALIZAR CONTAINER APPS

```bash
az containerapp update \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --image "$ACR_LOGIN_SERVER/agenticops-api:$IMAGE_TAG"
```

«Este comando le indica a Azure que la aplicación FastAPI debe utilizar la nueva imagen».

El segundo comando hace lo mismo para Streamlit.

«Estamos actualizando las imágenes de las aplicaciones que ya existen. No estamos creando recursos nuevos ni reemplazando sus secretos».

### NOVENO BLOQUE: ESPERAR LA REVISIÓN

El workflow compara:

- `latestRevisionName`
- `latestReadyRevisionName`

«Una revisión es una versión desplegada de una Container App. No basta con enviar una orden de actualización. Debemos esperar a que Azure indique que la nueva revisión está lista».

Después, si Streamlit tiene ingress público, el pipeline consulta:

```text
/_stcore/health
```

«Esto nos permite comprobar que el frontend responde después del despliegue. El backend se mantiene interno y se valida por el estado de su revisión desde Azure».

---

# Parte 11. Ejecutar las pruebas localmente antes de publicar

### LEE LITERALMENTE

«Antes de enviar cualquier cambio a GitHub, vamos a hacer una última validación en nuestro propio computador. La automatización no elimina la responsabilidad del desarrollador de probar el código».

### EJECUTA

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
python -m compileall -q app frontend evals
```

### RESULTADO ESPERADO

La batería actual del proyecto debe mostrar:

```text
50 passed
```

Si el número es distinto, revisa el resultado. No continúes solo porque el comando terminó.

### EXPLICA

«Estas pruebas corren en el Mac. Después GitHub volverá a ejecutarlas en un runner Linux. Así comprobamos que no dependemos solamente de la configuración de nuestro computador».

---

# Parte 12. Publicar los cambios del proyecto

### LEE LITERALMENTE

«Ya tenemos el código y el workflow. Ahora vamos a guardar los cambios en Git y enviarlos al repositorio remoto».

### EJECUTA

```bash
git status
```

Revisa especialmente que NO aparezcan:

- `.env`
- `deploy/azure-cicd.env`
- `.venv/`
- claves o tokens
- archivos de resultados locales

Comprueba que la configuración local está ignorada:

```bash
git check-ignore .env
git check-ignore deploy/azure-cicd.env
git check-ignore .venv/
```

Ahora agrega los cambios:

```bash
git add .
git status
```

«Antes de crear el commit, volvemos a revisar qué estamos preparando. Git no debe publicar credenciales ni carpetas locales».

Crea el commit:

```bash
git commit -m "Implementa CI/CD de AgenticOps hacia Azure"
```

Publica:

```bash
git push origin main
```

### EXPLICA

«Con `git push` no estamos desplegando directamente en Azure. Estamos enviando el código a GitHub. Es GitHub Actions el que detecta el cambio y ejecuta el pipeline».

**Si la identidad y los permisos todavía no están preparados, no hagas push a `main` esperando que el despliegue funcione.** Primero completa el script de preparación y confirma los Secrets y Variables. Si quieres probar solo CI antes, publica una rama y abre un Pull Request.

---

# Parte 13. Observar GitHub Actions

### EN GITHUB

1. Abre el repositorio `jpcorona/agentic-ops-azure-cicd`.
2. Selecciona la pestaña **Actions**.
3. Abre el workflow **AgenticOps - CI/CD Azure Container Apps**.
4. Selecciona la ejecución más reciente.

### LEE LITERALMENTE

«Ahora estamos viendo el pipeline en ejecución. Fíjense que no estamos dentro de Azure todavía. Estamos en GitHub Actions, que es quien está coordinando los pasos».

Primero debería ejecutarse el job `test`.

Cuando termina correctamente, comienza `deploy`.

Dentro del job de despliegue identifica:

- Autenticación OIDC.
- Validación de recursos.
- Login en ACR.
- Build FastAPI.
- Build Streamlit.
- Push de imágenes.
- Actualización de FastAPI.
- Actualización de Streamlit.
- Verificación de revisiones.

### EXPLICA LOS COLORES

- Verde: el paso terminó correctamente.
- Rojo: el paso falló.
- Gris o saltado: el paso no se ejecutó, por ejemplo porque falló una dependencia anterior.

«La regla que nos interesa es que el job de despliegue depende del job de pruebas. Un error de calidad impide que una versión defectuosa avance a Azure».

---

# Parte 14. Comprobar el despliegue en Azure

### LEE LITERALMENTE

«Ahora vamos a comprobar el resultado en el destino. GitHub nos dice que el pipeline terminó, pero debemos verificar que Azure realmente tiene las nuevas revisiones».

### EJECUTA

```bash
./scripts/azure/verify-deployment.sh
```

Revisa:

- Estado de aprovisionamiento.
- Revisión más reciente.
- Revisión lista.
- FQDN del backend.
- FQDN del frontend.
- Revisiones anteriores.
- Logs de consola.

También puedes ejecutar:

```bash
set -a
source deploy/azure-cicd.env
set +a

az containerapp revision list \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --output table

az containerapp revision list \
  --name "$AZURE_WEB_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --output table
```

### EXPLICA

«Cada imagen nueva se identifica por el SHA del commit. Cuando una Container App recibe una nueva imagen, Azure crea una revisión. Esto nos permite rastrear qué versión del código está ejecutándose».

Si el frontend tiene ingress público, abre la URL que muestra el script y comprueba que la interfaz de Streamlit carga.

Para revisar logs:

```bash
az containerapp logs show \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --type console \
  --tail 100
```

Y para Streamlit:

```bash
az containerapp logs show \
  --name "$AZURE_WEB_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --type console \
  --tail 100
```

---

# Parte 15. Demostración didáctica: provocar un error de CI

Esta práctica es opcional y debe hacerse en una rama de demostración, no directamente en `main`.

### LEE LITERALMENTE

«Vamos a comprobar que nuestro pipeline no despliega cualquier cosa. Vamos a introducir una prueba que falle intencionalmente. Queremos observar qué ocurre cuando el control de calidad detecta un problema».

### CREA UNA RAMA

```bash
git switch -c demo/fallo-controlado
```

Crea el archivo:

```text
tests/test_fallo_demo.py
```

Escribe:

```python
def test_fallo_controlado():
    assert 1 == 2
```

Ejecuta:

```bash
python -m pytest -q
```

La prueba debe fallar.

### PUBLICA LA RAMA

```bash
git add tests/test_fallo_demo.py
git commit -m "Demuestra bloqueo de despliegue por prueba fallida"
git push -u origin demo/fallo-controlado
```

Abre un Pull Request hacia `main`.

### EN GITHUB

Entra a Actions y revisa el job de pruebas.

### EXPLICA

«El pipeline detectó el error. Como este evento es un Pull Request, no existe un despliegue. Y, además, el job de pruebas falla. Por eso el pipeline no podría habilitar el despliegue».

### CORRIGE EL ERROR

Elimina el archivo:

```bash
rm tests/test_fallo_demo.py
```

Publica la corrección:

```bash
git add -A
git commit -m "Elimina la prueba de fallo controlado"
git push
```

Comprueba que el Pull Request vuelva a ejecutar las pruebas y termine correctamente. Después puedes fusionarlo cuando corresponda.

---

# Parte 16. Rollback: volver a una revisión anterior

### LEE LITERALMENTE

«Un despliegue puede terminar correctamente desde el punto de vista técnico y aun así generar un problema funcional. Por eso no basta con desplegar: debemos saber cómo volver a una versión anterior».

### LISTAR REVISIONES

```bash
az containerapp revision list \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --output table
```

Identifica una revisión anterior que haya funcionado.

### ACTIVAR LA REVISIÓN ANTERIOR

```bash
az containerapp revision activate \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --revision "NOMBRE_REVISION_ANTERIOR"
```

Repite para el frontend si también necesitas revertirlo.

### EXPLICA

«El rollback consiste en volver a activar una versión anterior que ya conocemos. No borramos el código nuevo ni perdemos el historial. Recuperamos una versión previa de la aplicación».

No ejecutes este comando en producción sin confirmar la revisión, el modo de revisiones y la política de tráfico.

---

# Parte 17. Errores frecuentes y cómo explicarlos

## Error 1: AADSTS700213 o no coincide la credencial federada

**Qué significa:** Azure no encuentra una credencial federada cuyo subject coincida exactamente con el token de GitHub.

**Qué revisar:**

- Repositorio correcto.
- Rama `main`.
- Subject OIDC inmutable.
- Issuer `https://token.actions.githubusercontent.com`.
- Audience `api://AzureADTokenExchange`.

Comando:

```bash
az identity federated-credential list \
  --identity-name "$AZURE_GITHUB_IDENTITY_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --output table
```

## Error 2: ACR responde 401 o insufficient_scope

**Qué significa:** la identidad que publica la imagen no tiene el rol de escritura correcto o el modo de permisos del ACR no coincide con el rol asignado.

**Qué revisar:**

```bash
az acr show \
  --name "$AZURE_ACR_NAME" \
  --resource-group "$AZURE_ACR_RESOURCE_GROUP" \
  --query roleAssignmentMode \
  --output tsv
```

En RBAC clásico se usa `AcrPush`. En ABAC se utiliza `Container Registry Repository Writer`.

## Error 3: Container Apps no puede descargar la imagen

**Qué significa:** la aplicación no tiene permiso para hacer pull desde el ACR o la configuración de registry no utiliza su identidad.

**Qué revisar:**

```bash
az containerapp identity show \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP"

az containerapp registry list \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP"
```

Comprueba el rol `AcrPull` o `Container Registry Repository Reader`, según el modo de ACR.

## Error 4: Streamlit no puede llamar a FastAPI

**Qué significa:** `API_URL` está ausente, apunta a localhost o no corresponde al endpoint interno del backend.

**Qué revisar:**

```bash
az containerapp show \
  --name "$AZURE_WEB_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --query "properties.template.containers[0].env[?name=='API_URL']" \
  --output json
```

## Error 5: La revisión no queda lista

**Qué significa:** la aplicación no pudo iniciar o la nueva revisión no llegó al estado esperado.

**Qué revisar:**

```bash
az containerapp revision list \
  --name "$AZURE_API_CONTAINER_APP" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --output table
```

Después consulta los logs de consola de la aplicación.

## Error 6: El pipeline indica que la app usa Multiple

**Qué significa:** el workflow de aula está preparado para modo Single. En modo Multiple se debe administrar explícitamente el peso del tráfico entre revisiones.

No cambies el modo sin revisar primero el diseño de despliegue de la aplicación.

---

# Parte 18. Cierre de la clase

### LEE LITERALMENTE

«Hoy completamos el recorrido desde el desarrollo hasta la operación de una aplicación con inteligencia artificial.

Partimos desde el código en Visual Studio Code. Utilizamos Git para registrar los cambios. GitHub recibió el código y ejecutó las pruebas. GitHub Actions construyó las imágenes Docker y las publicó en Azure Container Registry. Finalmente, Azure Container Apps recibió las nuevas imágenes y creó nuevas revisiones.

Esto es lo que buscamos con DevOps y LLMOps: que el desarrollo, la evaluación, la publicación y la operación formen parte de un proceso repetible, controlado y trazable.

A partir de ahora, una modificación de código no debería depender de que una persona recuerde todos los comandos de despliegue. El pipeline se encarga de ejecutar el procedimiento y nos deja evidencia de cada paso».

### PREGUNTAS PARA LOS ALUMNOS

1. ¿Por qué ejecutamos las pruebas antes del despliegue?
2. ¿Qué diferencia existe entre GitHub Actions y Azure Container Apps?
3. ¿Para qué necesitamos Azure Container Registry?
4. ¿Por qué usamos OIDC en vez de guardar una contraseña?
5. ¿Qué ocurre si una prueba falla?
6. ¿Cómo sabemos qué versión de código está desplegada?
7. ¿Cómo podemos volver a una revisión anterior?

### CHECKLIST DE RESULTADO

- [ ] Proyecto original conservado.
- [ ] 50 pruebas aprobadas localmente.
- [ ] Recurso Group, ACR y Container Apps identificados.
- [ ] `API_URL` de Streamlit apunta al backend interno.
- [ ] Identidades administradas configuradas para pull de ACR.
- [ ] Identidad GitHub Actions creada.
- [ ] OIDC configurado para la rama `main`.
- [ ] GitHub Secrets y Variables configurados.
- [ ] Workflow CI/CD publicado.
- [ ] Dos imágenes publicadas en ACR.
- [ ] FastAPI actualizado.
- [ ] Streamlit actualizado.
- [ ] Nuevas revisiones listas.
- [ ] Frontend responde correctamente.

---

# Apéndice. Qué archivos fueron continuados

| Archivo | Cambio |
|---|---|
| `app/cloud.py` | Detecta Azure Container Apps y conserva compatibilidad con Cloud Run |
| `app/api.py` | Health informa plataforma y revisión |
| `Dockerfile` | Recibe `APP_VERSION` como argumento de build |
| `tests/test_azure_container_apps.py` | Nuevas pruebas de metadatos y pipeline |
| `.github/workflows/ci.yml` | CI existente ampliado a CI/CD |
| `deploy/azure-cicd.env.example` | Plantilla de configuración local |
| `scripts/azure/preflight.sh` | Inspección de solo lectura |
| `scripts/azure/prepare-cicd.sh` | Identidades, roles, OIDC, GitHub Secrets y Variables |
| `scripts/azure/verify-deployment.sh` | Revisión de estado, revisiones y logs |
| `.gitignore` | Excluye configuración local de Azure |
| `README.md` | Documentación actualizada para Azure |

## Referencias oficiales para el docente

- [Azure Login Action y OIDC](https://github.com/Azure/login)
- [GitHub: OIDC y subject claims inmutables](https://docs.github.com/en/actions/reference/security/oidc)
- [Azure Container Apps: extracción de imágenes privadas desde ACR](https://learn.microsoft.com/azure/container-apps/managed-identity-image-pull)
- [Azure Container Registry: roles RBAC y ABAC](https://learn.microsoft.com/azure/container-registry/container-registry-rbac-built-in-roles-overview)
- [Azure Container Apps: administración de revisiones](https://learn.microsoft.com/azure/container-apps/revisions-manage)

**Nota final:** el proyecto y los scripts se preparan localmente. El despliegue real depende de los nombres correctos de los recursos, permisos de tu suscripción, propagación de RBAC y configuración de ingress/API_URL. No se ha ejecutado ninguna modificación en tu suscripción Azure.
