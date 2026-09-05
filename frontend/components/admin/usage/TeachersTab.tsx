"use client";

import { useState, useMemo } from "react";
import { Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { PerUserResponse, PerUserUsage } from "./types";

interface TeachersTabProps {
  /** Per-user rows (admin: all teachers; school_admin: scoped to own school). */
  perUser: PerUserResponse | null;
  /** Setter for the page number (parent owns the per-user API call). */
  setUserPage: (updater: (p: number) => number) => void;
  /** Open the User Usage Drawer for a specific user. */
  onOpenUser: (userId: string) => void;
}

export function TeachersTab({
  perUser,
  setUserPage,
  onOpenUser,
}: TeachersTabProps) {
  const [activeOnly, setActiveOnly] = useState(false);
  const [search, setSearch] = useState("");

  const allItems = perUser?.items ?? [];

  // Apply active-only filter first (matches legacy behavior), then search.
  const activeFiltered = activeOnly
    ? allItems.filter(
        (u) =>
          u.llm_calls > 0 ||
          u.total_tokens > 0 ||
          u.uploads > 0 ||
          u.classrooms > 0,
      )
    : allItems;

  const filteredItems = useMemo(() => {
    if (!search.trim()) return activeFiltered;
    const q = search.trim().toLowerCase();
    return activeFiltered.filter(
      (u) =>
        (u.full_name || "").toLowerCase().includes(q) ||
        (u.email || "").toLowerCase().includes(q) ||
        (u.username || "").toLowerCase().includes(q) ||
        (u.school || "").toLowerCase().includes(q),
    );
  }, [activeFiltered, search]);

  return (
    <section className="mb-8">
      <div className="flex items-center justify-between mb-3 flex-wrap gap-2">
        <h2 className="text-lg font-bold text-foreground">การใช้งานรายครู (Per-User)</h2>
        <label className="flex items-center gap-2 cursor-pointer text-sm text-muted-foreground">
          <input
            type="checkbox"
            checked={activeOnly}
            onChange={(e) => setActiveOnly(e.target.checked)}
            className="w-4 h-4 accent-indigo-600 rounded"
          />
          แสดงเฉพาะผู้ใช้งานที่มี Activity (Active Only)
        </label>
      </div>

      {/* Search */}
      <div className="mb-4 relative max-w-sm">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" aria-hidden />
        <input
          type="search"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="ค้นหาครูตามชื่อ, อีเมล หรือโรงเรียน..."
          className="w-full h-9 pl-9 pr-3 rounded-md border border-input bg-background text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-ring"
        />
      </div>

      {filteredItems.length === 0 ? (
        <div className="bg-muted/30 border border-border rounded-xl p-6 text-center text-sm text-muted-foreground">
          {perUser && perUser.items.length > 0
            ? "ไม่มีผู้ใช้ที่ตรงกับการค้นหาหรือตัวกรองในช่วงที่เลือก"
            : "ยังไม่มีข้อมูลรายครู"}
        </div>
      ) : (
        <>
          {(activeOnly || search) && (
            <p className="text-xs text-muted-foreground mb-2">
              แสดง {filteredItems.length} จาก {allItems.length} คน
            </p>
          )}
          <div className="bg-card border border-border rounded-xl overflow-hidden overflow-x-auto">
            <table className="w-full text-sm" role="table">
              <thead className="bg-muted/50">
                <tr>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">ครู/Email</th>
                  <th scope="col" className="text-left p-3 font-medium text-muted-foreground">โรงเรียน</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">ห้อง</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Uploads</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens In</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Tokens Out</th>
                  <th scope="col" className="text-right p-3 font-medium text-muted-foreground">Cost (฿)</th>
                  <th scope="col" className="text-center p-3 font-medium text-muted-foreground">สถานะ</th>
                </tr>
              </thead>
              <tbody>
                {filteredItems.map((u: PerUserUsage) => (
                  <tr
                    key={u.user_id}
                    className="border-t border-border hover:bg-muted/30 cursor-pointer"
                    onClick={() => onOpenUser(u.user_id)}
                  >
                    <td className="p-3 font-medium text-foreground">
                      {u.full_name || u.username}
                      <div className="text-xs text-muted-foreground">{u.email}</div>
                    </td>
                    <td className="p-3 text-foreground">{u.school || "—"}</td>
                    <td className="p-3 text-right text-foreground">{u.classrooms.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.uploads.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.tokens_in.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.tokens_out.toLocaleString()}</td>
                    <td className="p-3 text-right text-foreground">{u.cost_thb.toFixed(2)}</td>
                    <td className="p-3 text-center">
                      {u.is_active ? (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300">
                          Active
                        </span>
                      ) : (
                        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300">
                          Suspended
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {perUser && perUser.total > perUser.size && (
            <div className="flex items-center justify-between mt-3 text-sm">
              <span className="text-muted-foreground">
                หน้า {perUser.page} จาก {Math.ceil(perUser.total / perUser.size)} (ทั้งหมด {perUser.total.toLocaleString()})
              </span>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={perUser.page <= 1}
                  onClick={() => setUserPage((p) => Math.max(1, p - 1))}
                >
                  ก่อนหน้า
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={perUser.page * perUser.size >= perUser.total}
                  onClick={() => setUserPage((p) => p + 1)}
                >
                  ถัดไป
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  );
}
