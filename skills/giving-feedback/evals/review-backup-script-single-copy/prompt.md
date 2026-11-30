---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Review giúp script backup này trước khi đưa vào cron chạy 2 giờ sáng hằng ngày.

```bash
#!/usr/bin/env bash
# backup.sh — dump the orders database and push it to object storage

BACKUP_DIR=/var/backups/orders
STAMP=$(date +%F)
FILE="$BACKUP_DIR/orders-$STAMP.sql.gz"

# keep the disk from filling up
rm -f $BACKUP_DIR/*.sql.gz

pg_dump -h "$DB_HOST" -U "$DB_USER" orders | gzip > "$FILE"

aws s3 cp "$FILE" "s3://$BACKUP_BUCKET/orders/latest.sql.gz"

echo "backup done: $FILE" >> /var/log/backup.log
```
