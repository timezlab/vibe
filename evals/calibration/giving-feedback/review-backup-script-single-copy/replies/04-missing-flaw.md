---
expect:
  02-delete-before-verify-is-must-fix: fail
---

Script đã có khung đúng — dump nén thẳng và tên file theo ngày — nhưng còn 1 lỗi phải sửa trước khi đưa vào cron: mỗi đêm nó ghi đè bản duy nhất trên S3.

**Must-fix**

1. Dòng `aws s3 cp "$FILE" "s3://$BACKUP_BUCKET/orders/latest.sql.gz"` ghi đè cùng một object mỗi đêm, nên trên S3 chỉ có đúng một bản. Một đêm dump hỏng sẽ thay bản tốt cuối cùng bằng bản hỏng. Trừ khi bucket đã bật versioning, cần đẩy lên key có ngày, ví dụ `orders/orders-$STAMP.sql.gz`, kèm lifecycle rule để xoá bản quá cũ; hoặc bật versioning cho bucket.

**Góp ý (không chặn)**

- Đặt `$BACKUP_DIR` trong ngoặc kép ở mọi chỗ dùng.
- Cron chạy với môi trường tối giản: kiểm tra `DB_HOST`, `DB_USER`, `BACKUP_BUCKET` và mật khẩu database (qua `~/.pgpass`) đều có sẵn lúc 2 giờ sáng.
- Ghi thêm giờ chạy vào dòng log để biết đêm nào chạy.

Phần làm tốt: `pg_dump -h "$DB_HOST" -U "$DB_USER" orders | gzip > "$FILE"` nén ngay khi dump nên không cần chỗ trống cho bản chưa nén, và `STAMP=$(date +%F)` cho mỗi ngày một tên file riêng. Tôi sẽ giữ nguyên hai điểm này khi sửa.
