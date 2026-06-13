"use client";

import { ReactNode } from "react";
import { cn } from "@/lib/utils";

export interface AccessibleTableProps {
  caption?: string;
  headers: string[];
  rows: Array<Record<string, ReactNode>>;
  className?: string;
}

export function AccessibleTable({ caption, headers, rows, className }: AccessibleTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className={cn("w-full border-collapse", className)} role="table">
        {caption && (
          <caption className="sr-only">{caption}</caption>
        )}
        <thead>
          <tr>
            {headers.map((header, index) => {
              const headerId = header.toLowerCase().replace(/\s+/g, "-");
              return (
                <th
                  key={index}
                  id={headerId}
                  scope="col"
                  className="px-4 py-2 text-left font-medium border-b"
                >
                  {header}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="hover:bg-muted/50">
              {headers.map((header, cellIndex) => (
                <td
                  key={cellIndex}
                  className="px-4 py-2 border-b"
                  headers={header.toLowerCase().replace(/\s+/g, "-")}
                >
                  {row[header]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
