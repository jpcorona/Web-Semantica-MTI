#!/usr/bin/env bash
# Prepara OIDC, permisos mínimos y autenticación de pull de ACR.
# Modifica identidades y asignaciones RBAC en los recursos existentes.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="$ROOT_DIR/deploy/azure-cicd.env"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "No existe $ENV_FILE"
  echo "Copia deploy/azure-cicd.env.example a deploy/azure-cicd.env y completa los valores."
  exit 1
fi

# shellcheck disable=SC1090
set -a
source "$ENV_FILE"
set +a

: "${AZURE_SUBSCRIPTION_ID:?Completa AZURE_SUBSCRIPTION_ID}"
: "${AZURE_RESOURCE_GROUP:?Completa AZURE_RESOURCE_GROUP}"
: "${AZURE_ACR_NAME:?Completa AZURE_ACR_NAME}"
: "${AZURE_API_CONTAINER_APP:?Completa AZURE_API_CONTAINER_APP}"
: "${AZURE_WEB_CONTAINER_APP:?Completa AZURE_WEB_CONTAINER_APP}"
: "${GITHUB_REPOSITORY:?Completa GITHUB_REPOSITORY}"
AZURE_ACR_RESOURCE_GROUP="${AZURE_ACR_RESOURCE_GROUP:-$AZURE_RESOURCE_GROUP}"
AZURE_GITHUB_IDENTITY_NAME="${AZURE_GITHUB_IDENTITY_NAME:-agenticops-github-deploy}"

for command in az gh; do
  command -v "$command" >/dev/null 2>&1 || { echo "Falta $command. Instálalo antes de continuar."; exit 1; }
done

echo "Este script modificará identidades y permisos de Azure, y guardará variables/secrets en GitHub."
echo "Repositorio: $GITHUB_REPOSITORY"
echo "Resource Group: $AZURE_RESOURCE_GROUP"
echo "ACR: $AZURE_ACR_NAME ($AZURE_ACR_RESOURCE_GROUP)"
echo "Container Apps: $AZURE_API_CONTAINER_APP y $AZURE_WEB_CONTAINER_APP"
read -r -p "¿Confirmas que estos recursos son los correctos? Escribe SI para continuar: " CONFIRM
if [[ "$CONFIRM" != "SI" ]]; then
  echo "Cancelado. No se hicieron cambios."
  exit 0
fi

az account set --subscription "$AZURE_SUBSCRIPTION_ID"
az account show >/dev/null
gh auth status >/dev/null

# Validar recursos existentes. Este laboratorio no crea ni borra ACR o Container Apps.
az group show --name "$AZURE_RESOURCE_GROUP" >/dev/null
ACR_JSON="$(az acr show --name "$AZURE_ACR_NAME" --resource-group "$AZURE_ACR_RESOURCE_GROUP" --output json)"
ACR_ID="$(printf '%s' "$ACR_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
ACR_LOGIN_SERVER="$(printf '%s' "$ACR_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["loginServer"])')"
ACR_MODE="$(printf '%s' "$ACR_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("roleAssignmentMode") or "rbac")')"

API_JSON="$(az containerapp show --name "$AZURE_API_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --output json)"
WEB_JSON="$(az containerapp show --name "$AZURE_WEB_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --output json)"
API_ID="$(printf '%s' "$API_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
WEB_ID="$(printf '%s' "$WEB_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"
ENV_ID="$(printf '%s' "$API_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["properties"]["managedEnvironmentId"])')"
RG_ID="$(az group show --name "$AZURE_RESOURCE_GROUP" --query id --output tsv)"

if [[ "$ACR_MODE" == *abac* || "$ACR_MODE" == *Abac* ]]; then
  PUSH_ROLE="Container Registry Repository Writer"
  PULL_ROLE="Container Registry Repository Reader"
  echo "ACR usa ABAC: se usarán los roles Repository Writer/Reader."
else
  PUSH_ROLE="AcrPush"
  PULL_ROLE="AcrPull"
  echo "ACR usa RBAC clásico: se usarán AcrPush/AcrPull."
fi

ensure_role() {
  local principal_id="$1"
  local principal_type="$2"
  local role_name="$3"
  local scope_id="$4"
  local count
  count="$(az role assignment list \
    --assignee-object-id "$principal_id" \
    --scope "$scope_id" \
    --include-inherited \
    --query "[?roleDefinitionName=='$role_name' && (condition == null || condition == '')] | length(@)" \
    --output tsv 2>/dev/null || echo 0)"
  if [[ "${count:-0}" == "0" ]]; then
    echo "Asignando $role_name en $scope_id"
    az role assignment create \
      --assignee-object-id "$principal_id" \
      --assignee-principal-type "$principal_type" \
      --role "$role_name" \
      --scope "$scope_id" \
      --output none
  else
    echo "Permiso existente: $role_name"
  fi
}

# 1. Habilitar identidad administrada en cada Container App para descargar imágenes privadas.
for APP_NAME in "$AZURE_API_CONTAINER_APP" "$AZURE_WEB_CONTAINER_APP"; do
  echo "\nConfigurando identidad de pull para $APP_NAME"
  az containerapp identity assign \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --system-assigned \
    --output none

  APP_PRINCIPAL="$(az containerapp identity show \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --query principalId --output tsv)"
  if [[ -z "$APP_PRINCIPAL" || "$APP_PRINCIPAL" == "None" ]]; then
    echo "No fue posible obtener la identidad de $APP_NAME."
    exit 1
  fi

  ensure_role "$APP_PRINCIPAL" "ServicePrincipal" "$PULL_ROLE" "$ACR_ID"
  az containerapp registry set \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --server "$ACR_LOGIN_SERVER" \
    --identity system \
    --output none
done

# 2. Crear o reutilizar la identidad que GitHub Actions usará mediante OIDC.
if ! az identity show --name "$AZURE_GITHUB_IDENTITY_NAME" --resource-group "$AZURE_RESOURCE_GROUP" >/dev/null 2>&1; then
  RG_LOCATION="$(az group show --name "$AZURE_RESOURCE_GROUP" --query location --output tsv)"
  az identity create \
    --name "$AZURE_GITHUB_IDENTITY_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --location "$RG_LOCATION" \
    --output none
fi

IDENTITY_JSON="$(az identity show --name "$AZURE_GITHUB_IDENTITY_NAME" --resource-group "$AZURE_RESOURCE_GROUP" --output json)"
CLIENT_ID="$(printf '%s' "$IDENTITY_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["clientId"])')"
PRINCIPAL_ID="$(printf '%s' "$IDENTITY_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["principalId"])')"
TENANT_ID="$(az account show --query tenantId --output tsv)"
SUBSCRIPTION_ID="$(az account show --query id --output tsv)"

# 3. Permisos acotados a los recursos: lectura del RG/Environment/ACR, push a ACR y administración de las dos apps.
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "Reader" "$RG_ID"
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "Reader" "$ENV_ID"
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "Reader" "$ACR_ID"
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "$PUSH_ROLE" "$ACR_ID"
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "Container Apps Contributor" "$API_ID"
ensure_role "$PRINCIPAL_ID" "ServicePrincipal" "Container Apps Contributor" "$WEB_ID"

# 4. Construir el subject OIDC exacto según fecha de creación del repositorio.
OIDC_USE_DEFAULT="$(gh api "repos/$GITHUB_REPOSITORY/actions/oidc/customization/sub" --jq .use_default)"
if [[ "$OIDC_USE_DEFAULT" != "true" ]]; then
  echo "El repositorio usa una plantilla OIDC personalizada. Revisa el subject en GitHub antes de continuar."
  exit 1
fi
REPO_JSON="$(gh api "repos/$GITHUB_REPOSITORY")"
REPO_CREATED_AT="$(printf '%s' "$REPO_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["created_at"])')"
REPO_OWNER="$(printf '%s' "$REPO_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["owner"]["login"])')"
REPO_OWNER_ID="$(printf '%s' "$REPO_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["owner"]["id"])')"
REPO_NAME="$(printf '%s' "$REPO_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["name"])')"
REPO_ID="$(printf '%s' "$REPO_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')"

if [[ "$REPO_CREATED_AT" > "2026-07-15T00:00:00Z" ]]; then
  OIDC_SUBJECT="repo:${REPO_OWNER}@${REPO_OWNER_ID}/${REPO_NAME}@${REPO_ID}:ref:refs/heads/main"
else
  OIDC_SUBJECT="repo:${REPO_OWNER}/${REPO_NAME}:ref:refs/heads/main"
fi

echo "\nSubject OIDC que se configurará: $OIDC_SUBJECT"
FIC_NAME="github-main"
if az identity federated-credential show \
  --name "$FIC_NAME" \
  --identity-name "$AZURE_GITHUB_IDENTITY_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" >/dev/null 2>&1; then
  EXISTING_SUBJECT="$(az identity federated-credential show \
    --name "$FIC_NAME" \
    --identity-name "$AZURE_GITHUB_IDENTITY_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --query subject --output tsv)"
  if [[ "$EXISTING_SUBJECT" != "$OIDC_SUBJECT" ]]; then
    az identity federated-credential update \
      --name "$FIC_NAME" \
      --identity-name "$AZURE_GITHUB_IDENTITY_NAME" \
      --resource-group "$AZURE_RESOURCE_GROUP" \
      --issuer "https://token.actions.githubusercontent.com" \
      --subject "$OIDC_SUBJECT" \
      --audiences "api://AzureADTokenExchange" \
      --output none
  fi
else
  az identity federated-credential create \
    --name "$FIC_NAME" \
    --identity-name "$AZURE_GITHUB_IDENTITY_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --issuer "https://token.actions.githubusercontent.com" \
    --subject "$OIDC_SUBJECT" \
    --audiences "api://AzureADTokenExchange" \
    --output none
fi

echo "Esperando propagación inicial de la credencial federada..."
sleep 10

# 5. Guardar valores en GitHub: IDs como secrets; nombres de recursos como variables.
gh secret set AZURE_CLIENT_ID --repo "$GITHUB_REPOSITORY" --body "$CLIENT_ID"
gh secret set AZURE_TENANT_ID --repo "$GITHUB_REPOSITORY" --body "$TENANT_ID"
gh secret set AZURE_SUBSCRIPTION_ID --repo "$GITHUB_REPOSITORY" --body "$SUBSCRIPTION_ID"

gh variable set AZURE_RESOURCE_GROUP --repo "$GITHUB_REPOSITORY" --body "$AZURE_RESOURCE_GROUP"
gh variable set AZURE_ACR_NAME --repo "$GITHUB_REPOSITORY" --body "$AZURE_ACR_NAME"
gh variable set AZURE_ACR_RESOURCE_GROUP --repo "$GITHUB_REPOSITORY" --body "$AZURE_ACR_RESOURCE_GROUP"
gh variable set AZURE_API_CONTAINER_APP --repo "$GITHUB_REPOSITORY" --body "$AZURE_API_CONTAINER_APP"
gh variable set AZURE_WEB_CONTAINER_APP --repo "$GITHUB_REPOSITORY" --body "$AZURE_WEB_CONTAINER_APP"

echo "\nPreparación terminada."
echo "Identidad GitHub Actions: $AZURE_GITHUB_IDENTITY_NAME"
echo "Client ID guardado en GitHub Secrets (no se muestra)."
echo "OIDC configurado para: $OIDC_SUBJECT"
echo "Ahora revisa deploy/README-AZURE-CICD.md y publica el workflow en main."
