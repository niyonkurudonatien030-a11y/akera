#!/bin/bash
# Put a backup zip back:   sudo bash deploy/oracle/restore.sh /var/backups/akera/akera-....zip
# The current data folder is renamed, not deleted. Settings (server.env) are not replaced automatically.
set -euo pipefail
ZIP=${1:-}
DATA=/var/lib/akera
[[ $EUID -eq 0 && -f $ZIP ]] || { echo "Usage: sudo bash deploy/oracle/restore.sh BACKUP.zip"; exit 1; }
unzip -tq "$ZIP"
unzip -Z1 "$ZIP" | grep -qx akera.db || { echo "No database in this zip."; exit 1; }
NEW=$(mktemp -d "$DATA.restoring-XXXXXX")
unzip -q "$ZIP" -x server.env -d "$NEW"
[[ $(sqlite3 "$NEW/akera.db" "PRAGMA integrity_check;") == ok ]] || { echo "Database check failed; nothing changed."; exit 1; }
systemctl stop akera
OLD="$DATA.before-restore-$(date +%F_%H%M%S)"
mv "$DATA" "$OLD"
mv "$NEW" "$DATA"
chown -R amata:amata "$DATA"
chmod -R u=rwX,g=rX,o= "$DATA"
systemctl start akera
sleep 3
curl -s http://127.0.0.1:8000/api/health; echo
echo "Restored. The previous data is in $OLD"
