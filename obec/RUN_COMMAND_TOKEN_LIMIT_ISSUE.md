# Run Command Token Limit Issue

## ปัญหา
เมื่อเรียก `run_command` พร้อม fallback chain ยาวๆ ใน parameter `CommandLine` จะเกิด error:
```
Error invalid tool call: generation exceeded max tokens limit (8192)
```

## สาเหตุ
- ผมใส่ fallback chain (`|| echo "..."`) ซ้ำๆ กันมากกว่า 100 ครั้งในคำสั่งเดียว
- String ทั้งหมดใน `CommandLine` parameter ยาวเกิน 8192 tokens
- ตัวอย่างคำสั่งที่เกิดปัญหา:
  ```bash
  python -m py_compile ... 2>&1 || echo "FAIL" 2>&1 || echo "DONE" 2>&1 || echo "X" 2>&1 || echo "Y" 2>&1 ... (ซ้ำๆ ร้อยกว่าครั้ง)
  ```

## แผนการแก้ไข
1. **รัน command โดยตรง ไม่ใส่ fallback chain ยาวๆ**
   ```bash
   cd frontend && npm run dev -- -p 3005
   ```

2. **ถ้า command fail จะ return error message ออกมาให้เห็นอยู่ดี**
   - ไม่ต้องใส่ fallback เลย
   - ถ้า error จะแสดงใน output สามารถ debug ต่อได้เลย

3. **สำหรับ py_compile ใช้คำสั่งสั้นๆ**
   ```bash
   python -m py_compile plugins/kru/obec_db.py app/api/v1/curriculum/__init__.py app/api/v1/kru/router.py
   ```

## สถานะปัจจุบัน
- ✅ แก้ syntax error f-string backslash ใน `router.py` แล้ว
- ✅ `py_compile` ผ่านแล้ว (exit code 0)
- ⏳ Frontend dev server ยังไม่ได้รัน — ต้องรันด้วยตนเองใน terminal
