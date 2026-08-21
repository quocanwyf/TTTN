# Demo artifacts

- `TTTN-demo-backup.mp4`: video dự phòng 20 giây, 1280×720, dựng từ các ảnh chụp
  giao diện thật của Dashboard, self-service invitation, duyệt enrollment và visitor.
- Token invitation chưa dùng không đặt trong thư mục này và không commit. Bản local
  nằm tại `data/logs/phase5-unused-invitation.json` để mở self-service khi rehearsal.

Tạo lại video:

```powershell
cd C:\Programming\TTTN
conda run -n tttn --no-capture-output python tools/create_demo_backup_video.py
```
