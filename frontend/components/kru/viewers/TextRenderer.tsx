"use client";

import React from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Loader2, FileText } from "lucide-react";

interface TextRendererProps {
  text: string | null;
  loading?: boolean;
  filename?: string | null;
  tokenIn?: number | null;
  tokenOut?: number | null;
  costThb?: number | null;
}

export const TextRenderer: React.FC<TextRendererProps> = ({ text, loading, filename, tokenIn, tokenOut, costThb }) => {
  if (loading) {
    return (
      <div className="bg-muted/30 border border-border rounded-xl p-5 shadow-inner flex items-center justify-center min-h-[200px]">
        <Loader2 className="w-5 h-5 text-muted-foreground animate-spin" />
        <span className="ml-2 text-sm text-muted-foreground">กำลังโหลดข้อความต้นฉบับ...</span>
      </div>
    );
  }

  if (!text || !text.trim()) {
    return (
      <div className="bg-muted/30 border border-border rounded-xl p-5 shadow-inner">
        <div className="flex flex-col items-center justify-center py-12 text-center">
          <FileText className="w-8 h-8 text-muted-foreground/50 mb-2" />
          <p className="text-sm text-muted-foreground">
            ยังไม่มีข้อความต้นฉบับที่สกัดไว้
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            ลองกด &quot;สกัดข้อมูลใหม่&quot; เพื่อสกัดข้อมูลชุดใหม่
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-muted/30 border border-border rounded-xl p-5 shadow-inner">
      {filename && (
        <div className="mb-3 pb-3 border-b border-border">
          <span className="text-xs font-medium text-muted-foreground flex items-center gap-1">
            <FileText className="w-3.5 h-3.5" />
            {filename}
          </span>
        </div>
      )}
      {(tokenIn != null || tokenOut != null || costThb != null) && (
        <div className="mb-3 pb-3 border-b border-border flex flex-wrap items-center gap-2">
          <span className="text-xxs font-semibold text-muted-foreground uppercase tracking-wide mr-1">AI Analytics</span>
          {tokenIn != null && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 text-xs-minus font-medium">
              📥 Token In: {tokenIn.toLocaleString()}
            </span>
          )}
          {tokenOut != null && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border border-purple-200 dark:border-purple-800 text-xs-minus font-medium">
              📤 Token Out: {tokenOut.toLocaleString()}
            </span>
          )}
          {costThb != null && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-green-50 dark:bg-green-950/40 text-green-700 dark:text-green-300 border border-green-200 dark:border-green-800 text-xs-minus font-medium">
              💰 ต้นทุน AI: ฿{costThb.toFixed(4)}
            </span>
          )}
        </div>
      )}
      <div className="max-h-[500px] overflow-y-auto kru-markdown-container">
        <div className="prose prose-slate dark:prose-invert max-w-none text-xs leading-relaxed">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            table: ({ children }) => (
              <div className="overflow-x-auto my-3">
                <table className="min-w-full border-collapse border border-border text-xs-minus">
                  {children}
                </table>
              </div>
            ),
            th: ({ children }) => (
              <th className="border border-border bg-muted px-2 py-1 text-left font-semibold text-foreground">
                {children}
              </th>
            ),
            td: ({ children }) => (
              <td className="border border-border px-2 py-1 text-foreground">
                {children}
              </td>
            ),
            h2: ({ children }) => (
              <h2 className="text-sm font-bold text-foreground mt-4 mb-2 pb-1 border-b border-border">
                {children}
              </h2>
            ),
            h3: ({ children }) => (
              <h3 className="text-sm font-semibold text-foreground mt-3 mb-1">
                {children}
              </h3>
            ),
            p: ({ children }) => (
              <p className="text-foreground leading-relaxed my-1">{children}</p>
            ),
            ul: ({ children }) => (
              <ul className="list-disc list-inside text-foreground my-1 space-y-0.5">{children}</ul>
            ),
            ol: ({ children }) => (
              <ol className="list-decimal list-inside text-foreground my-1 space-y-0.5">{children}</ol>
            ),
            li: ({ children }) => (
              <li className="text-foreground">{children}</li>
            ),
          }}
        >
          {text}
        </ReactMarkdown>
        </div>
      </div>
    </div>
  );
};
