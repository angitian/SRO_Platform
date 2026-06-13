"use client";

import { useState, useEffect, useCallback, Suspense } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Button } from "@/components/ui/button";
import { FileUploader } from "@/components/upload/file-uploader";
import { FileText, CheckCircle, AlertCircle, FolderOpen, Loader2, Info, Zap, ArrowLeft, GraduationCap, FileSearch } from "lucide-react";
import { apiFetch, apiUpload } from "@/lib/api/client";

interface Project {
  id: string;
  name: string;
  status: string;
}

interface PluginSetting {
  plugin_type: "kru" | "paper";
  is_enabled: boolean;
  is_default: boolean;
}

interface UploadedEntry {
  name: string;
  ok: boolean;
  error?: string;
}

function UploadPageContent({ sourcePlugin }: { sourcePlugin: "kru" | "paper" | null }) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [projectLoading, setProjectLoading] = useState(true);
  const [projectError, setProjectError] = useState("");
  const [uploadedFiles, setUploadedFiles] = useState<UploadedEntry[]>([]);
  const [pluginSettings, setPluginSettings] = useState<PluginSetting[]>([]);
  const [selectedPlugins, setSelectedPlugins] = useState<string[]>([]);
  const [pluginsLoading, setPluginsLoading] = useState(true);

  // Load or auto-create default project
  useEffect(() => {
    const init = async () => {
      setProjectLoading(true);
      try {
        const res = await apiFetch<{ projects: Project[] }>("/projects/?size=50");
        if (res.projects && res.projects.length > 0) {
          setProjects(res.projects);
          setSelectedProjectId(res.projects[0]?.id ?? "");
        } else {
          // Auto-create "Default" project
          const newProject = await apiFetch<Project>("/projects/", {
            method: "POST",
            body: JSON.stringify({ name: "Default", description: "Auto-created default project", plugin_type: "kru" }),
          });
          setProjects([newProject]);
          setSelectedProjectId(newProject.id);
        }
      } catch (e: unknown) {
        setProjectError(e instanceof Error ? e.message : "Failed to load projects");
      } finally {
        setProjectLoading(false);
      }
    };
    init();
  }, []);

  // Load user's plugin settings
  useEffect(() => {
    const loadPlugins = async () => {
      setPluginsLoading(true);
      try {
        const res = await apiFetch<{ items: PluginSetting[] }>("/users/me/plugins");
        if (res.items) {
          setPluginSettings(res.items.filter((p) => p.is_enabled));
          // Auto-select based on source plugin or default
          if (sourcePlugin) {
            setSelectedPlugins([sourcePlugin]);
          } else {
            const defaults = res.items.filter((p) => p.is_default).map((p) => p.plugin_type);
            setSelectedPlugins(defaults.length > 0 ? defaults : res.items.filter((p) => p.is_enabled).map((p) => p.plugin_type));
          }
        }
      } catch (e: unknown) {
        console.error("Failed to load plugin settings:", e);
      } finally {
        setPluginsLoading(false);
      }
    };
    loadPlugins();
  }, [sourcePlugin]);

  const uploadFn = useCallback(
    async (file: File, onProgress: (pct: number) => void) => {
      if (!selectedProjectId) throw new Error("No project selected");
      onProgress(10);
      const form = new FormData();
      form.append("file", file);
      form.append("project_id", selectedProjectId);
      if (selectedPlugins.length > 0) {
        selectedPlugins.forEach((plugin) => form.append("plugin_types", plugin));
      }
      onProgress(40);
      await apiUpload("/documents/upload", form);
      onProgress(100);
      setUploadedFiles((prev) => [...prev, { name: file.name, ok: true }]);
    },
    [selectedProjectId, selectedPlugins]
  );

  const handleUploadError = useCallback((file: File, error: string) => {
    setUploadedFiles((prev) => [...prev, { name: file.name, ok: false, error }]);
  }, []);

  const togglePlugin = (pluginType: string) => {
    setSelectedPlugins((prev) =>
      prev.includes(pluginType) ? prev.filter((p) => p !== pluginType) : [...prev, pluginType]
    );
  };

  return (
    <div className="space-y-6">
      {/* Header with Back Button and Plugin Context */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            {sourcePlugin === "kru" && (
              <div className="flex items-center gap-1.5 px-2 py-1 bg-blue-50 text-blue-700 rounded-md text-xs font-medium">
                <GraduationCap className="h-3 w-3" />
                KRU Plugin
              </div>
            )}
            {sourcePlugin === "paper" && (
              <div className="flex items-center gap-1.5 px-2 py-1 bg-purple-50 text-purple-700 rounded-md text-xs font-medium">
                <FileSearch className="h-3 w-3" />
                PAPER Plugin
              </div>
            )}
            {!sourcePlugin && (
              <div className="flex items-center gap-1.5 px-2 py-1 bg-slate-50 text-slate-700 rounded-md text-xs font-medium">
                <Zap className="h-3 w-3" />
                General Upload
              </div>
            )}
          </div>
          <h2 className="text-2xl font-bold">Upload Documents</h2>
          <p className="text-muted-foreground">
            {sourcePlugin === "kru" && "Upload lesson plans for KRU analysis"}
            {sourcePlugin === "paper" && "Upload research papers for PAPER analysis"}
            {!sourcePlugin && "Upload documents for SRO extraction"}
          </p>
        </div>
        <Link href={sourcePlugin ? `/plugins/${sourcePlugin}` : "/"}>
          <Button variant="ghost" size="sm" className="gap-2 text-muted-foreground hover:text-foreground">
            <ArrowLeft className="h-4 w-4" />
            {sourcePlugin ? `Back to ${sourcePlugin.toUpperCase()}` : "Back"}
          </Button>
        </Link>
      </div>

      {/* Project selector */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base flex items-center gap-2">
            <FolderOpen className="h-4 w-4" />
            Target Project
          </CardTitle>
          <CardDescription>Documents will be uploaded to this project</CardDescription>
        </CardHeader>
        <CardContent>
          {projectLoading ? (
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" /> Loading projects…
            </div>
          ) : projectError ? (
            <p className="text-sm text-destructive">{projectError}</p>
          ) : (
            <div className="flex items-center gap-3">
              <select
                value={selectedProjectId}
                onChange={(e) => setSelectedProjectId(e.target.value)}
                className="flex-1 px-3 py-2 border rounded-md bg-background text-sm"
              >
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Plugin selection */}
      {pluginSettings.length > 0 && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Zap className="h-4 w-4" />
              Extraction Plugins
            </CardTitle>
            <CardDescription>Select plugins to run on uploaded documents</CardDescription>
          </CardHeader>
          <CardContent>
            {pluginsLoading ? (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" /> Loading plugins…
              </div>
            ) : (
              <div className="space-y-2">
                {pluginSettings.map((plugin) => (
                  <div key={plugin.plugin_type} className="flex items-center gap-3 p-3 border rounded-lg">
                    <Checkbox
                      id={`plugin-${plugin.plugin_type}`}
                      checked={selectedPlugins.includes(plugin.plugin_type)}
                      onCheckedChange={() => togglePlugin(plugin.plugin_type)}
                    />
                    <label
                      htmlFor={`plugin-${plugin.plugin_type}`}
                      className="flex-1 text-sm cursor-pointer"
                    >
                      <span className="font-medium capitalize">{plugin.plugin_type}</span>
                      {plugin.is_default && (
                        <span className="ml-2 text-xs bg-primary/10 text-primary px-2 py-0.5 rounded-full">Default</span>
                      )}
                    </label>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Upload Interface */}
      {!projectLoading && selectedProjectId && (
        <FileUploader
          uploadFn={uploadFn}
          acceptedTypes={[".pdf", ".doc", ".docx", ".txt"]}
          maxSize={10}
          maxFiles={20}
        />
      )}

      {/* Session results */}
      {uploadedFiles.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upload Results</CardTitle>
            <CardDescription>Files uploaded in this session</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {uploadedFiles.map((entry, i) => (
                <div key={i} className="flex items-center gap-3 p-3 bg-muted/40 rounded-lg">
                  <FileText className="h-4 w-4 text-muted-foreground flex-shrink-0" />
                  <span className="flex-1 text-sm truncate">{entry.name}</span>
                  {entry.ok ? (
                    <CheckCircle className="h-4 w-4 text-green-600 flex-shrink-0" />
                  ) : (
                    <span className="text-xs text-destructive flex items-center gap-1">
                      <AlertCircle className="h-3 w-3" />
                      {entry.error || "Failed"}
                    </span>
                  )}
                </div>
              ))}
            </div>
            {uploadedFiles.some((f) => f.ok) && (
              <div className="mt-3 pt-3 border-t">
                <Link href="/documents" className="text-sm text-primary hover:underline flex items-center gap-1">
                  <Info className="h-3 w-3" />
                  View uploaded documents →
                </Link>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Upload Guidelines */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Upload Guidelines</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          {[
            { label: "Max file size", value: "10 MB per file" },
            { label: "Supported formats", value: "PDF, DOC, DOCX, TXT" },
            { label: "Batch upload", value: "Up to 20 files at once" },
            { label: "Processing", value: "Automatic after upload" },
          ].map((item) => (
            <div key={item.label} className="flex flex-col gap-0.5">
              <span className="font-medium text-foreground">{item.label}</span>
              <span className="text-muted-foreground">{item.value}</span>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function UploadPage() {
  const searchParams = useSearchParams();
  const sourcePlugin = searchParams.get("plugin") as "kru" | "paper" | null;
  return <UploadPageContent sourcePlugin={sourcePlugin} />;
}

export default function Page() {
  return (
    <Suspense fallback={<div className="p-6 text-center">Loading upload...</div>}>
      <UploadPage />
    </Suspense>
  );
}
