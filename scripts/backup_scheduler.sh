#!/bin/bash
# Backup scheduler script for TIF-4

BACKUP_DIR="/backups"
DB_HOST="${DB_HOST:-db}"
DB_USER="${MYSQL_USER:-infranexia_user}"
# Password diteruskan lewat env MYSQL_PWD dari docker-compose
DB_NAME="${MYSQL_DATABASE:-infranexia}"
RETENTION_DAYS=30

echo "Starting TIF-4 Auto-Backup Service..."

# Ensure backup directory exists
mkdir -p "$BACKUP_DIR"

while true; do
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="$BACKUP_DIR/backup_tif4_${TIMESTAMP}.sql"
    
    echo "[$TIMESTAMP] Initiating backup of database '$DB_NAME'..."
    
    # Run mysqldump
    if mysqldump --single-transaction --no-tablespaces -h "$DB_HOST" -u "$DB_USER" "$DB_NAME" > "$BACKUP_FILE"; then
        echo "[$TIMESTAMP] Backup successfully saved to $BACKUP_FILE"
    else
        echo "[$TIMESTAMP] ERROR: Backup failed!"
        rm -f "$BACKUP_FILE" # Remove failed dump file
    fi
    
    # Delete older backups
    echo "[$TIMESTAMP] Cleaning up backups older than $RETENTION_DAYS days..."
    find "$BACKUP_DIR" -type f -name "backup_tif4_*.sql" -mtime +$RETENTION_DAYS -exec rm -f {} \;
    
    echo "[$TIMESTAMP] Sleeping for 24 hours until next backup..."
    sleep 86400
done
