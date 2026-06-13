"use client";

import { useEffect, useRef } from "react";
import { AlertCircle, CheckCircle, Info, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface AccessibleNotificationProps {
  id: string;
  type: "info" | "success" | "warning" | "error";
  title: string;
  message: string;
  onClose: () => void;
  duration?: number;
}

export function AccessibleNotification({
  id,
  type,
  title,
  message,
  onClose,
  duration = 5000,
}: AccessibleNotificationProps) {
  const notificationRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (notificationRef.current) {
      notificationRef.current.focus();
    }

    if (duration > 0) {
      const timer = setTimeout(onClose, duration);
      return () => clearTimeout(timer);
    }
  }, [duration, onClose]);

  const icons = {
    info: Info,
    success: CheckCircle,
    warning: AlertCircle,
    error: AlertCircle,
  };

  const Icon = icons[type];

  const ariaLive = type === "error" || type === "warning" ? "assertive" : "polite";

  return (
    <div
      ref={notificationRef}
      id={id}
      role="alert"
      aria-live={ariaLive}
      aria-atomic="true"
      tabIndex={-1}
      className={cn(
        "flex items-start gap-3 p-4 rounded-lg border shadow-lg",
        type === "error" && "bg-destructive/10 border-destructive",
        type === "warning" && "bg-yellow-500/10 border-yellow-500",
        type === "success" && "bg-green-500/10 border-green-500",
        type === "info" && "bg-blue-500/10 border-blue-500"
      )}
    >
      <Icon
        className={cn(
          "h-5 w-5 mt-0.5",
          type === "error" && "text-destructive",
          type === "warning" && "text-yellow-600",
          type === "success" && "text-green-600",
          type === "info" && "text-blue-600"
        )}
        aria-hidden="true"
      />
      <div className="flex-1">
        <h4 className="font-semibold">{title}</h4>
        <p className="text-sm mt-1">{message}</p>
      </div>
      <Button
        variant="ghost"
        size="icon"
        onClick={onClose}
        aria-label="Close notification"
        className="shrink-0"
      >
        <X className="h-4 w-4" />
      </Button>
    </div>
  );
}
