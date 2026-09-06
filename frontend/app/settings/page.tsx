"use client";

import { useState, useEffect } from "react";
import { Loader2, Save, Key, Server, Zap, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";

type PluginType = "kru" | "paper";
type ProviderType = "gemini" | "openai" | "ollama" | "custom";

const DEFAULT_MODEL_BY_PROVIDER: Record<ProviderType, string> = {
  gemini: "gemini-2.5-flash-lite",
  ollama: "llama3.2:3b",
  openai: "gpt-4o-mini",
  custom: "",
};

interface PluginSetting {
  user_id: string;
  plugin_type: PluginType;
  is_enabled: boolean;
  is_default: boolean;
  provider: ProviderType;
  model: string;
  base_url: string | null;
  extra_config: Record<string, unknown> | null;
  created_at: string;
  updated_at: string | null;
}

export default function SettingsPage() {
  const [pluginSettings, setPluginSettings] = useState<PluginSetting[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [apiKeys, setApiKeys] = useState<Record<PluginType, string>>({
    kru: "",
    paper: "",
  });

  useEffect(() => {
    loadPluginSettings();
  }, []);

  const loadPluginSettings = async () => {
    try {
      const response = await fetch("/api/v1/users/me/plugins", {
        credentials: "include",
      });
      if (response.ok) {
        const data = await response.json();
        setPluginSettings(data.items);
      }
    } catch (error) {
      console.error("Failed to load plugin settings:", error);
    } finally {
      setLoading(false);
    }
  };

  const updatePluginSetting = async (pluginType: PluginType, updates: Partial<PluginSetting>, apiKey?: string) => {
    setSaving(true);
    try {
      const response = await fetch(`/api/v1/users/me/plugins/${pluginType}`, {
        method: "PUT",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ...updates,
          api_key: apiKey,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setPluginSettings((prev) =>
          prev.map((s) => (s.plugin_type === pluginType ? data : s))
        );
      }
    } catch (error) {
      console.error("Failed to update plugin setting:", error);
    } finally {
      setSaving(false);
    }
  };

  const handleToggleEnabled = (pluginType: PluginType, enabled: boolean) => {
    updatePluginSetting(pluginType, { is_enabled: enabled });
  };

  const handleProviderChange = (pluginType: PluginType, provider: ProviderType) => {
    const defaultModel = DEFAULT_MODEL_BY_PROVIDER[provider];
    updatePluginSetting(pluginType, { provider, ...(defaultModel ? { model: defaultModel } : {}) });
  };

  const handleAddKruConfig = async () => {
    setSaving(true);
    try {
      const response = await fetch("/api/v1/users/me/plugins/kru", {
        method: "PUT",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          is_enabled: true,
          provider: "gemini",
          model: "gemini-2.5-flash-lite",
        }),
      });
      if (response.ok) {
        await loadPluginSettings();
      }
    } catch (error) {
      console.error("Failed to add KRU config:", error);
    } finally {
      setSaving(false);
    }
  };

  const handleModelChange = (pluginType: PluginType, model: string) => {
    updatePluginSetting(pluginType, { model });
  };

  const handleApiKeyChange = (pluginType: PluginType, apiKey: string) => {
    setApiKeys((prev) => ({ ...prev, [pluginType]: apiKey }));
  };

  const handleSaveApiKey = (pluginType: PluginType) => {
    updatePluginSetting(pluginType, {}, apiKeys[pluginType]);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Settings</h2>
        <p className="text-muted-foreground">Manage your plugin configurations and preferences.</p>
      </div>

      <div className="space-y-4">
        {pluginSettings.map((setting) => (
          <Card key={setting.plugin_type}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="capitalize">{setting.plugin_type} Plugin</CardTitle>
                  <CardDescription>
                    Configure {setting.plugin_type === "kru" ? "KRU" : "Paper"} extraction settings
                  </CardDescription>
                </div>
                <Switch
                  checked={setting.is_enabled}
                  onCheckedChange={(checked) => handleToggleEnabled(setting.plugin_type, checked)}
                />
              </div>
            </CardHeader>
            {setting.is_enabled && (
              <CardContent className="space-y-4">
                {/* Provider Selection */}
                <div className="space-y-2">
                  <label className="text-sm font-medium flex items-center gap-2">
                    <Server className="h-4 w-4" />
                    Provider
                  </label>
                  <div className="flex gap-2 flex-wrap">
                    {(["gemini", "ollama", "openai", "custom"] as ProviderType[]).map((provider) => (
                      <Button
                        key={provider}
                        variant={setting.provider === provider ? "default" : "outline"}
                        size="sm"
                        onClick={() => handleProviderChange(setting.plugin_type, provider)}
                        disabled={saving}
                      >
                        {provider}
                      </Button>
                    ))}
                  </div>
                </div>

                {/* Model Name */}
                <div className="space-y-2">
                  <label className="text-sm font-medium flex items-center gap-2">
                    <Zap className="h-4 w-4" />
                    Model
                  </label>
                  <Input
                    value={setting.model}
                    onChange={(e) => handleModelChange(setting.plugin_type, e.target.value)}
                    placeholder="llama3.2:3b"
                    disabled={saving}
                  />
                </div>

                {/* API Key (only for OpenAI/Custom) */}
                {setting.provider !== "ollama" && (
                  <div className="space-y-2">
                    <label className="text-sm font-medium flex items-center gap-2">
                      <Key className="h-4 w-4" />
                      API Key
                    </label>
                    <div className="flex gap-2">
                      <Input
                        type="password"
                        value={apiKeys[setting.plugin_type]}
                        onChange={(e) => handleApiKeyChange(setting.plugin_type, e.target.value)}
                        placeholder="Enter API key"
                        disabled={saving}
                        className="flex-1"
                      />
                      <Button
                        onClick={() => handleSaveApiKey(setting.plugin_type)}
                        disabled={saving || !apiKeys[setting.plugin_type]}
                        size="sm"
                      >
                        {saving ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Save className="h-4 w-4" />
                        )}
                      </Button>
                    </div>
                  </div>
                )}

                {/* Base URL (for custom provider) */}
                {setting.provider === "custom" && (
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Base URL</label>
                    <Input
                      value={setting.base_url || ""}
                      onChange={(e) => updatePluginSetting(setting.plugin_type, { base_url: e.target.value })}
                      placeholder="https://api.example.com"
                      disabled={saving}
                    />
                  </div>
                )}
              </CardContent>
            )}
          </Card>
        ))}
      </div>

      {pluginSettings.length === 0 && (
        <Card>
          <CardHeader>
            <CardTitle>No AI configuration</CardTitle>
            <CardDescription>
              You have not configured any AI plugin yet. Add a KRU AI configuration to start using lesson plan extraction and exam analysis.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={handleAddKruConfig} disabled={saving}>
              {saving ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Plus className="h-4 w-4 mr-2" />
              )}
              Add KRU AI configuration
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

