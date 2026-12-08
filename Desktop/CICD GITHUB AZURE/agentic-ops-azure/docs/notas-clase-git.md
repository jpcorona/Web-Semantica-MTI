mkdir -p docs
cat > docs/notas-clase-git.md <<'EOF'
#Agentics ops: notas de arquitectura

-streamlit ofrece la interfaz
-Fastapi procesa solicitudes y coordina el agente
-Github almacena versiones y ejecuta pruebas ci
-azure container apps ejecuta servicios desplegados
#ok cidcd

##criterios de entrega
El repositorio debe mantener secretos fuera del historial y pruebas ci habilitadas.
ok
EOF
