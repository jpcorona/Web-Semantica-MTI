#!/usr/bin/env bash
# Inspección de solo lectura: no crea ni modifica recursos.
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

: "${AZURE_SUBSCRIPTION_ID:?Completa AZURE_SUBSCRIPTION_ID en deploy/azure-cicd.env}"
: "${AZURE_RESOURCE_GROUP:?Completa AZURE_RESOURCE_GROUP en deploy/azure-cicd.env}"
: "${AZURE_ACR_NAME:?Completa AZURE_ACR_NAME en deploy/azure-cicd.env}"
: "${AZURE_API_CONTAINER_APP:?Completa AZURE_API_CONTAINER_APP en deploy/azure-cicd.env}"
: "${AZURE_WEB_CONTAINER_APP:?Completa AZURE_WEB_CONTAINER_APP en deploy/azure-cicd.env}"
AZURE_ACR_RESOURCE_GROUP="${AZURE_ACR_RESOURCE_GROUP:-$AZURE_RESOURCE_GROUP}"

for command in az; do
  command -v "$command" >/dev/null 2>&1 || { echo "Falta $command. Instálalo antes de continuar."; exit 1; }
done

az account set --subscription "$AZURE_SUBSCRIPTION_ID"
echo "\n== Suscripción activa =="
az account show --query '{name:name,id:id,tenantId:tenantId}' --output table

echo "\n== Grupo de recursos =="
az group show --name "$AZURE_RESOURCE_GROUP" --query '{name:name,location:location}' --output table

echo "\n== Azure Container Registry =="
az acr show --name "$AZURE_ACR_NAME" --resource-group "$AZURE_ACR_RESOURCE_GROUP" \
  --query '{name:name,loginServer:loginServer,roleAssignmentMode:roleAssignmentMode,id:id}' --output table

echo "\n== Backend FastAPI =="
az containerapp show --name "$AZURE_API_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" \
  --query '{name:name,provisioningState:properties.provisioningState,revisionMode:properties.configuration.activeRevisionsMode,ingressExternal:properties.configuration.ingress.external,fqdn:properties.configuration.ingress.fqdn,latestRevision:properties.latestRevisionName,readyRevision:properties.latestReadyRevisionName}' --output table

echo "\n== Frontend Streamlit =="
az containerapp show --name "$AZURE_WEB_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" \
  --query '{name:name,provisioningState:properties.provisioningState,revisionMode:properties.configuration.activeRevisionsMode,ingressExternal:properties.configuration.ingress.external,fqdn:properties.configuration.ingress.fqdn,latestRevision:properties.latestRevisionName,readyRevision:properties.latestReadyRevisionName}' --output table

API_FQDN="$(az containerapp show --name "$AZURE_API_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.configuration.ingress.fqdn --output tsv)"
API_ENV_ID="$(az containerapp show --name "$AZURE_API_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.managedEnvironmentId --output tsv)"
WEB_ENV_ID="$(az containerapp show --name "$AZURE_WEB_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.managedEnvironmentId --output tsv)"
WEB_API_URL="$(az containerapp show --name "$AZURE_WEB_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query "properties.template.containers[0].env[?name=='API_URL'].value | [0]" --output tsv 2>/dev/null || true)"

echo "\n== Conectividad frontend → backend =="
echo "FQDN backend: ${API_FQDN:-NO DISPONIBLE}"
echo "API_URL configurada en Streamlit: ${WEB_API_URL:-NO CONFIGURADA}"
if [[ "$API_ENV_ID" == "$WEB_ENV_ID" ]]; then
  echo "Las dos apps comparten el mismo Container Apps Environment."
  echo "URL interna recomendada para este caso: http://$AZURE_API_CONTAINER_APP"
else
  echo "ADVERTENCIA: las apps están en Container Apps Environments distintos. El nombre corto http://$AZURE_API_CONTAINER_APP no resolverá entre entornos."
fi
if [[ -z "$WEB_API_URL" || "$WEB_API_URL" == "None" ]]; then
  echo "ADVERTENCIA: configura API_URL en la Container App Streamlit para apuntar al FQDN interno de FastAPI."
fi

echo "\nPreflight terminado. No se modificó ningún recurso."
