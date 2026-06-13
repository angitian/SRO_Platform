"use client";

import { useState } from "react";
import { Modal, ModalContent, ModalHeader, ModalFooter, ModalTitle, ModalDescription } from "@/components/ui/modal";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Shield, AlertTriangle, Cloud } from "lucide-react";

interface ZeroKnowledgeModalProps {
  open: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ZeroKnowledgeModal({ open, onConfirm, onCancel }: ZeroKnowledgeModalProps) {
  const [accepted, setAccepted] = useState(false);

  return (
    <Modal open={open} onOpenChange={() => {}}>
      <ModalContent data-testid="zero-knowledge-modal" className="max-w-lg">
        <ModalHeader>
          <ModalTitle className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-primary" />
            ระบบรักษาความปลอดภัยข้อมูลระบุตัวตนขั้นสูงสุด
          </ModalTitle>
          <ModalDescription>
            Zero-Knowledge Identity System
          </ModalDescription>
        </ModalHeader>

        <div className="space-y-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center gap-2">
                <Cloud className="h-4 w-4 text-blue-500" />
                ประเด็น PDPA &amp; Cloud
              </CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-muted-foreground">
              แพลตฟอร์มส่วนกลางจะไม่เก็บชื่อ-นามสกุล และเลขบัตร 13 หลักของนักเรียนลงคลาวด์
              ข้อมูลจะถูกทำลายและแปลงสภาพเป็นรหัสอนิรนามทันที
            </CardContent>
          </Card>

          <Card className="border-orange-200 bg-orange-50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center gap-2 text-orange-700">
                <AlertTriangle className="h-4 w-4" />
                ประเด็น Cache เครื่อง
              </CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-orange-700">
              ชื่อนักเรียนจริงทั้งหมดจะถูกเข้ารหัสล็อกไว้ในเบราว์เซอร์ของเครื่องนี้เท่านั้น
              หากสลับเครื่องใช้งานหรือล้าง Cache ครูต้องอัปโหลดไฟล์รายชื่อนี้เพื่อ Verify ใหม่อีกครั้ง
              โดยคะแนนสอบบนคลาวด์จะไม่สูญหาย
            </CardContent>
          </Card>

          <label className="flex items-start space-x-2 pt-2 cursor-pointer">
            <Checkbox
              id="consent"
              checked={accepted}
              onCheckedChange={(checked) => setAccepted(checked as boolean)}
            />
            <span className="text-sm leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70">
              ข้าพเจ้ายืนยันว่าเป็นผู้ควบคุมข้อมูลที่มีสิทธิ์โดยชอบธรรมในการประมวลผลข้อมูลนักเรียนห้องนี้
              และยอมรับข้อกำหนดระบบ
            </span>
          </label>
        </div>

        <ModalFooter className="gap-2">
          <Button variant="outline" onClick={onCancel}>
            ยกเลิก
          </Button>
          <Button onClick={onConfirm} disabled={!accepted}>
            ยอมรับและดำเนินการต่อ
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}
