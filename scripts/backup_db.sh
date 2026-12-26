#!/usr/bin/env bash
set -euo pipefail

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="./backups/airfryer_viet_${TIMESTAMP}.sql.gz"
mkdir -p ./backups

docker exec airfryer_postgres pg_dump -U "${POSTGRES_USER:-airfryer}" "${POSTGRES_DB:-airfryer_viet}" | gzip > "${BACKUP_FILE}"
echo "Backup saved to ${BACKUP_FILE}"
