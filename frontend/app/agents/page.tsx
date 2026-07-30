"use client";

import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { MessageSquare, BarChart3, Settings, ArrowRight } from "lucide-react";

export default function AgentsPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Agent Management</h2>
        <p className="text-muted-foreground">Manage and monitor multi-agent system.</p>
      </div>

      {/* Quick Navigation */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link href="/agents/debate">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-purple-50 dark:bg-purple-950/60">
                <MessageSquare className="h-5 w-5 text-purple-600 dark:text-purple-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Debate Viewer</p>
                <p className="text-xs text-muted-foreground">Real-time multi-agent debate</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
        <Link href="/agents/analytics">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-blue-50 dark:bg-blue-950/60">
                <BarChart3 className="h-5 w-5 text-blue-600 dark:text-blue-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Agent Analytics</p>
                <p className="text-xs text-muted-foreground">Performance metrics and insights</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
        <Link href="/agents/management">
          <Card className="hover:shadow-md transition-shadow cursor-pointer group">
            <CardContent className="flex items-center gap-4 p-4">
              <div className="rounded-lg p-2.5 bg-green-50 dark:bg-green-950/60">
                <Settings className="h-5 w-5 text-green-600 dark:text-green-400" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-sm">Agent Management</p>
                <p className="text-xs text-muted-foreground">Configure and manage agents</p>
              </div>
              <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
            </CardContent>
          </Card>
        </Link>
      </div>
    </div>
  );
}
