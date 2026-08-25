'use client';

import { ChangeEvent, useId } from 'react';

interface DatasetConsentToggleProps {
  /** Current consent state (from documents.consent_for_training). */
  checked: boolean;
  /** Fired when the user toggles consent. Caller persists via setDocumentConsent. */
  onChange: (next: boolean) => void;
  /** Disable interaction (e.g. while saving, or when no document_id exists). */
  disabled?: boolean;
  /** Compact mode renders inline without the description paragraph. */
  compact?: boolean;
  /** Optional label override (default Thai). */
  label?: string;
}

/**
 * PDPA opt-in toggle for using a document in AI model fine-tuning.
 *
 * The teacher explicitly consents (or revokes consent) to their uploaded
 * document being included in future training-dataset exports. The backend
 * logs every change to `teacher_consents` for audit (PDPA requirement).
 *
 * Default state is OFF — no document enters the training dataset without
 * explicit opt-in. Consent can be revoked at any time.
 */
export default function DatasetConsentToggle({
  checked,
  onChange,
  disabled = false,
  compact = false,
  label = 'อนุญาตใช้เอกสารนี้พัฒนา AI',
}: DatasetConsentToggleProps) {
  const id = useId();

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (disabled) return;
    onChange(e.target.checked);
  };

  return (
    <label
      htmlFor={id}
      className={`kru-consent-toggle ${disabled ? 'kru-consent-toggle--disabled' : ''}`}
      title="การอนุญาตนี้เป็นการให้ใช้เอกสารเพื่อพัฒนาโมเดล AI (fine-tuning) สามารถเพิกถอนได้ตลอดเวลา ระบบจะบันทึกประวัติการเปลี่ยนแปลงเพื่อการตรวจสอบตาม PDPA"
      style={{
        display: 'inline-flex',
        alignItems: compact ? 'center' : 'flex-start',
        gap: 8,
        cursor: disabled ? 'not-allowed' : 'pointer',
        opacity: disabled ? 0.55 : 1,
        userSelect: 'none',
        fontSize: compact ? 12 : 13,
      }}
    >
      <input
        id={id}
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={handleChange}
        role="switch"
        aria-checked={checked}
        aria-label={label}
        data-testid="dataset-consent-checkbox"
        style={{ marginTop: compact ? 0 : 2 }}
      />
      <span>
        <span style={{ fontWeight: 500 }}>{label}</span>
        {!compact && (
          <span
            style={{
              display: 'block',
              fontSize: 11,
              color: '#6b7280',
              marginTop: 2,
            }}
          >
            เพื่อ fine-tuning โมเดลสกัด/สร้างแผน — เพิกถอนได้ตลอดเวลา · บันทึกเพื่อตรวจสอบ PDPA
          </span>
        )}
      </span>
    </label>
  );
}
