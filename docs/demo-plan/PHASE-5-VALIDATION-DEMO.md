# PHASE 5 — VALIDATION VÀ DEMO

## Mục tiêu phase

Pipeline chịu được vận hành thật, có rehearsal và video dự phòng.

## Session 5.1 — Test lỗi và độ bền

- [ ] Start/stop monitoring nhiều lần.
- [ ] Mất webcam và reconnect.
- [ ] WebSocket mất rồi kết nối lại.
- [ ] DB tắt/bật lại.
- [ ] JWT hết hạn và refresh.
- [ ] Restart backend.
- [ ] User bị deactivate khi đang monitor.
- [ ] Visitor hết hạn khi backend đang chạy.
- [ ] Hai khuôn mặt trong cùng frame.
- [ ] Unknown đứng lâu và hai unknown liên tiếp.
- [ ] Ảnh tối, xa, nghiêng.
- [ ] Chạy liên tục ít nhất 30 phút.

## Session 5.2 — Chuẩn bị dữ liệu demo

- [ ] Enroll người trình diễn.
- [ ] Enroll thêm 1-2 người đối chứng.
- [ ] Tạo visitor còn hạn và visitor hết hạn.
- [ ] Tạo invitation chưa dùng.
- [ ] Chuẩn bị một người Unknown.
- [ ] Dọn dữ liệu/log để màn hình dễ theo dõi.

## Session 5.3 — Rehearsal và phản biện

- [ ] Chạy health -> login -> enrollment -> invitation -> visitor.
- [ ] Demo user IN/OUT và không spam khi đứng yên.
- [ ] Demo visitor hợp lệ/hết hạn.
- [ ] Demo Unknown.
- [ ] Demo manual correction, stats và Excel.
- [ ] Quay video dự phòng.
- [ ] Ghi lệnh khởi động theo từng terminal.
- [ ] Chuẩn bị trả lời spoofing, FAR=0, direction desync, privacy, pretrained và ESP32.
- [ ] Chỉ sau rehearsal mới cập nhật trạng thái trong báo cáo.

### Gate Phase 5 — `DEMO_READY`

- Toàn bộ tiêu chí trong `README.md` đạt.
- Không crash trong soak test.
- Có video và dữ liệu dự phòng.

