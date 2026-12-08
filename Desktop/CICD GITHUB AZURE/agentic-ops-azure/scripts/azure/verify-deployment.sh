#!/usr/bin/env bash
# Inspecciona revisiones, FQDN y logs después de un despliegue.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ENV_FILE="$ROOT_DIR/deploy/azure-cicd.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "No existe $ENV_FILE. Copia el ejemplo y completa los valores."
  exit 1
fi

# shellcheck disable=SC1090
set -a
source "$ENV_FILE"
set +a
: "${AZURE_SUBSCRIPTION_ID:?Completa AZURE_SUBSCRIPTION_ID}"
: "${AZURE_RESOURCE_GROUP:?Completa AZURE_RESOURCE_GROUP}"
: "${AZURE_API_CONTAINER_APP:?Completa AZURE_API_CONTAINER_APP}"
: "${AZURE_WEB_CONTAINER_APP:?Completa AZURE_WEB_CONTAINER_APP}"

az account set --subscription "$AZURE_SUBSCRIPTION_ID"

for APP_NAME in "$AZURE_API_CONTAINER_APP" "$AZURE_WEB_CONTAINER_APP"; do
  echo "\n================ $APP_NAME ================"
  az containerapp show \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --query '{name:name,state:properties.provisioningState,revisionMode:properties.configuration.activeRevisionsMode,latest:properties.latestRevisionName,ready:properties.latestReadyRevisionName,fqdn:properties.configuration.ingress.fqdn}' \
    --output table
  echo "\nRevisiones recientes:"
  az containerapp revision list \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --query '[].{name:name,active:properties.active,created:properties.createdTime,health:properties.healthState}' \
    --output table
  echo "\nÚltimos logs:"
  az containerapp logs show \
    --name "$APP_NAME" \
    --resource-group "$AZURE_RESOURCE_GROUP" \
    --type console \
    --tail 30 || true
done

API_FQDN="$(az containerapp show --name "$AZURE_API_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query properties.configuration.ingress.fqdn --output tsv)"
WEB_API_URL="$(az containerapp show --name "$AZURE_WEB_CONTAINER_APP" --resource-group "$AZURE_RESOURCE_GROUP" --query "properties.template.containers[0].env[?name=='API_URL'].value | [0]" --output tsv 2>/dev/null || true)"
echo "\nAPI_URL configurada en frontend: ${WEB_API_URL:-NO CONFIGURADA}"
echo "FQDN del backend: ${API_FQDN:-NO DISPONIBLE}"
