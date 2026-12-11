#!/bin/bash
BACKUP_DIR="$HOME/iot-lab/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
mkdir -p "$BACKUP_DIR"

tar -czf "$BACKUP_DIR/iot_lab_backup_$TIMESTAMP.tar.gz" \
    -C "$HOME" \
    iot-lab/data \
    iot-lab/week6 \
    .node-red/flows.json 2>/dev/null

echo "[Backup] Created archive: $BACKUP_DIR/iot_lab_backup_$TIMESTAMP.tar.gz"
ls -lh "$BACKUP_DIR"
