"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";

export default function PrivacyNoticePage() {
  return (
    <div className="min-h-screen bg-muted/30 py-8 px-4">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <Link
            href="/register"
            className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="h-4 w-4" />
            กลับ
          </Link>
        </div>

        <div className="bg-background rounded-lg border border-border p-8 space-y-6">
          <h1 className="text-3xl font-bold tracking-tight">
            นโยบายความเป็นส่วนตัว (Privacy Notice)
          </h1>
          <p className="text-sm text-muted-foreground">
            อัปเดตล่าสุด: {new Date().toLocaleDateString("th-TH", { year: "numeric", month: "long", day: "numeric" })}
          </p>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">1. ภาพรวม</h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              แพลตฟอร์ม SRO Platform V2 (&quot;แพลตฟอร์ม&quot;) ดำเนินการภายใต้หลักการ
              Zero-Knowledge เพื่อปกป้องข้อมูลส่วนบุคคลของนักเรียน ชื่อและรหัสนักเรียน
              จะถูกเข้ารหัสก่อนส่งไปยังเซิร์ฟเวอร์ และเซิร์ฟเวอร์ไม่สามารถถอดรหัสได้โดยไม่มี
              Master Key ของครูผู้สอน
            </p>
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">2. ข้อมูลที่เก็บรวบรวม</h2>
            <ul className="text-sm text-muted-foreground leading-relaxed list-disc pl-6 space-y-1">
              <li>
                <strong>ข้อมูลบัญชี:</strong> ชื่อ-นามสกุล, อีเมล, ชื่อผู้ใช้
              </li>
              <li>
                <strong>ข้อมูลการสอน:</strong> แผนการสอน, ข้อสอบ, ผลการเรียน
              </li>
              <li>
                <strong>ข้อมูลนักเรียน (เข้ารหัส):</strong> ชื่อและรหัสนักเรียน
                ถูกเข้ารหัสด้วย AES-256-GCM ก่อนจัดเก็ง ใช้ anonymized_id เป็นตัวระบุ
              </li>
              <li>
                <strong>ข้อมูลการใช้งาน:</strong> Audit logs เพื่อความปลอดภัยและการวิเคราะห์
              </li>
            </ul>
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">3. วิธีการเข้ารหัส</h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              ข้อมูลนักเรียนถูกเข้ารหัสด้วย AES-256-GCM โดยใช้คีย์ที่ได้จาก
              HKDF key derivation คีย์การเข้ารหัสเก็บอยู่ในเบราว์เซอร์ของครูผู้สอน
              (localStorage ในเฟสปัจจุบัน, จะย้ายไป IndexedDB ในอนาคต)
              เซิร์ฟเวอร์ไม่มีคีย์สำหรับถอดรหัส
            </p>
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">4. สิทธิของผู้ใช้ (PDPA)</h2>
            <ul className="text-sm text-muted-foreground leading-relaxed list-disc pl-6 space-y-1">
              <li>
                <strong>สิทธิ์เข้าถึงข้อมูล:</strong> คุณสามารถขอสำเนาข้อมูลของคุณได้
              </li>
              <li>
                <strong>สิทธิ์แก้ไข:</strong> คุณสามารถขอแก้ไขข้อมูลที่ไม่ถูกต้องได้
              </li>
              <li>
                <strong>สิทธิ์ลบ:</strong> คุณสามารถขอลบบัญชีและข้อมูลของคุณได้
                (ข้อมูลนักเรียนที่เข้ารหัสแล้วจะถูกลบโดยอัตโนมัติ)
              </li>
              <li>
                <strong>สิทธิ์ยกเลิกความยินยอม:</strong> คุณสามารถเพิกถอนความยินยอม
                ได้ตลอดเวลา โดยติดต่อทีมงาน
              </li>
            </ul>
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">5. การเก็บรักษาข้อมูล</h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              ข้อมูลจะถูกเก็บรักษาตลอดที่บัญชีของคุณยังใช้งานอยู่ เมื่อคุณลบบัญชี
              ข้อมูลส่วนบุคคลจะถูกลบภายใน 30 วัน ยกเว้นข้อมูลที่กฎหมายกำหนดให้เก็บไว้
              สำหรับการตรวจสอบ
            </p>
          </section>

          <section className="space-y-3">
            <h2 className="text-xl font-semibold">6. การติดต่อ</h2>
            <p className="text-sm text-muted-foreground leading-relaxed">
              หากมีคำถามเกี่ยวกับนโยบายความเป็นส่วนตัว สามารถติดต่อทีมงานได้ที่
              privacy@kru-platform.com
            </p>
          </section>

          <div className="pt-4 border-t border-border">
            <p className="text-xs text-muted-foreground">
              นโยบายนี้จัดทำขึ้นตามพระราชบัญญัติคุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA)
              ของประเทศไทย
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
