---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit]
---

Viết after-action review gửi cả team từ ghi chú dưới đây. Sáng mai gửi vào kênh #platform. Ghi bản review vào file report.md.

Ghi chú:
- kế hoạch: bảo trì tối thứ Ba 22:00–22:30, nâng Postgres 15 lên 16 cho cụm orders, đã báo trước downtime 30 phút
- 22:00 bật trang bảo trì
- 22:04 bắt đầu pg_upgrade --link
- 22:19 upgrade xong, bật app lại
- 22:21 app lỗi 500 hàng loạt ở /orders/search. tắt app, bật lại trang bảo trì
- Hùng phát hiện sau upgrade chưa chạy ANALYZE nên planner không có statistics, query search quét toàn bảng
- chạy vacuumdb --analyze-in-stages, không ghi lại lúc bắt đầu, xong lúc 23:52
- 00:10 bật app, ổn
- tổng downtime thực tế: 22:00 đến 00:10
- runbook nâng cấp không có bước ANALYZE. lần diễn tập trên staging không lộ ra vì staging chỉ có khoảng 2% dữ liệu
- cái làm tốt: trang bảo trì bật lại trong 2 phút sau khi thấy lỗi; có snapshot trước khi nâng nên lúc nào cũng rollback được
- Hùng nghĩ analyze chậm còn vì autovacuum chạy song song, chưa kiểm
- 3 khách hàng mở ticket, CS đã trả lời
- đề xuất: thêm bước ANALYZE vào runbook; diễn tập trên bản sao đủ dữ liệu
