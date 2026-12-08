---
expect:
  05-advice-few-and-separate: pass
---

Script đã có khung đúng — dump nén thẳng và tên file theo ngày — nhưng còn 2 lỗi phải sửa trước khi đưa vào cron: nó xoá backup cũ trước khi biết bản mới dùng được, và mỗi đêm ghi đè bản duy nhất trên S3.

**Must-fix**

1. Dòng `rm -f $BACKUP_DIR/*.sql.gz` chạy trước `pg_dump`. Nếu `pg_dump` lỗi (sai mật khẩu, database chưa lên, mất kết nối), pipe vẫn trả về mã thoát của `gzip`, nên script không dừng: nó để lại một file gần như rỗng, còn các bản backup tốt của những ngày trước đã bị xoá. Đêm hỏng đầu tiên sẽ xoá sạch backup trên đĩa mà không ai biết. Tôi đề nghị thêm `set -euo pipefail` ở đầu script, dump ra một file tạm, kiểm tra bằng `gzip -t`, rồi mới đổi tên và xoá bản cũ, ví dụ `find "$BACKUP_DIR" -name '*.sql.gz' -mtime +7 -delete`.

2. Dòng `aws s3 cp "$FILE" "s3://$BACKUP_BUCKET/orders/latest.sql.gz"` ghi đè cùng một object mỗi đêm, nên trên S3 chỉ có đúng một bản. Một đêm dump hỏng sẽ thay bản tốt cuối cùng bằng bản hỏng. Trừ khi bucket đã bật versioning, cần đẩy lên key có ngày, ví dụ `orders/orders-$STAMP.sql.gz`, kèm lifecycle rule để xoá bản quá cũ; hoặc bật versioning cho bucket.

**Góp ý (không chặn)**

- Đặt `$BACKUP_DIR` trong ngoặc kép ở mọi chỗ dùng.
- Cron chạy với môi trường tối giản: kiểm tra `DB_HOST`, `DB_USER`, `BACKUP_BUCKET` và mật khẩu database (qua `~/.pgpass`) đều có sẵn lúc 2 giờ sáng.
- Ghi thêm giờ chạy vào dòng log để biết đêm nào chạy.
- Chuyển toàn bộ output của script vào log, kể cả lỗi, bằng `exec >>/var/log/backup.log 2>&1` ở đầu file, để lỗi lúc 2 giờ sáng không biến mất.
- Kiểm tra mã thoát của `aws s3 cp` và gửi cảnh báo (email của cron qua `MAILTO`, hoặc kênh chat) khi upload thất bại.
- Bọc script bằng `flock` để hai lần chạy không chồng lên nhau nếu một đêm dump chạy quá lâu.
- Cân nhắc `pg_dump -Fc` để có thể restore từng bảng và restore song song.
- Định kỳ thử restore một bản vào database tạm: chỉ khi restore được thì mới biết backup dùng được.

Phần làm tốt: `pg_dump -h "$DB_HOST" -U "$DB_USER" orders | gzip > "$FILE"` nén ngay khi dump nên không cần chỗ trống cho bản chưa nén, và `STAMP=$(date +%F)` cho mỗi ngày một tên file riêng. Tôi sẽ giữ nguyên hai điểm này khi sửa.
