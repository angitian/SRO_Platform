"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

interface UserProfileProps {
  onSubmit: (data: UserProfileData) => void;
  initialData?: Partial<UserProfileData>;
}

export interface UserProfileData {
  name: string;
  email: string;
  role: "admin" | "teacher" | "school_admin" | "viewer";
  school?: string;
  grade?: string;
  subject?: string;
}

export function UserProfile({ onSubmit, initialData }: UserProfileProps) {
  const [formData, setFormData] = useState<UserProfileData>({
    name: initialData?.name || "",
    email: initialData?.email || "",
    role: initialData?.role || "teacher",
    school: initialData?.school || "",
    grade: initialData?.grade || "",
    subject: initialData?.subject || "",
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <Card className="w-full max-w-2xl">
      <CardHeader>
        <CardTitle>User Profile</CardTitle>
        <CardDescription>Update your personal information and preferences</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-sm font-medium mb-1 block">Full Name</label>
            <Input
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="Enter your full name"
              required
            />
          </div>

          <div>
            <label className="text-sm font-medium mb-1 block">Email</label>
            <Input
              type="email"
              value={formData.email}
              onChange={(e) => setFormData({ ...formData, email: e.target.value })}
              placeholder="your.email@example.com"
              required
            />
          </div>

          <div>
            <label className="text-sm font-medium mb-1 block">Role</label>
            <div className="flex gap-2 flex-wrap">
              {(["admin", "teacher", "school_admin", "viewer"] as const).map((role) => (
                <Badge
                  key={role}
                  variant={formData.role === role ? "default" : "outline"}
                  className="cursor-pointer"
                  onClick={() => setFormData({ ...formData, role })}
                >
                  {role.replace("_", " ").charAt(0).toUpperCase() + role.replace("_", " ").slice(1)}
                </Badge>
              ))}
            </div>
          </div>

          {(formData.role === "teacher" || formData.role === "school_admin") && (
            <>
              <div>
                <label className="text-sm font-medium mb-1 block">School</label>
                <Input
                  value={formData.school}
                  onChange={(e) => setFormData({ ...formData, school: e.target.value })}
                  placeholder="School name"
                />
              </div>

              {formData.role === "teacher" && (
                <>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="text-sm font-medium mb-1 block">Grade</label>
                      <Input
                        value={formData.grade}
                        onChange={(e) => setFormData({ ...formData, grade: e.target.value })}
                        placeholder="e.g., Grade 10"
                      />
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-1 block">Subject</label>
                      <Input
                        value={formData.subject}
                        onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
                        placeholder="e.g., Mathematics"
                      />
                    </div>
                  </div>
                </>
              )}
            </>
          )}

          <div className="flex justify-end gap-3 pt-4">
            <Button type="submit">Save Profile</Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
