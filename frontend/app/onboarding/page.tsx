"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ChevronRight, Loader2, Check, GraduationCap, Microscope, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";

type Persona = "teacher" | "researcher" | "both";
type Plugin = "kru" | "paper";

interface PersonaOption {
  id: Persona;
  title: string;
  description: string;
  icon: React.ReactNode;
}

interface PluginOption {
  id: Plugin;
  title: string;
  description: string;
}

const PERSONAS: PersonaOption[] = [
  {
    id: "teacher",
    title: "Teacher",
    description: "KRU plugin for lesson planning, exam analysis, and student performance tracking",
    icon: <GraduationCap className="h-6 w-6" />,
  },
  {
    id: "researcher",
    title: "Researcher",
    description: "Paper plugin for research paper analysis, knowledge extraction, and literature review",
    icon: <Microscope className="h-6 w-6" />,
  },
  {
    id: "both",
    title: "Both",
    description: "Use both KRU and Paper plugins for comprehensive analysis",
    icon: <Users className="h-6 w-6" />,
  },
];

const PLUGINS: PluginOption[] = [
  {
    id: "kru",
    title: "KRU (Knowledge Representation for Education)",
    description: "Extract SROs from lesson plans, analyze exam results, and track student performance",
  },
  {
    id: "paper",
    title: "Paper (Research Paper Analysis)",
    description: "Extract SROs from research papers, build knowledge graphs, and support literature review",
  },
];

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [selectedPersona, setSelectedPersona] = useState<Persona | null>(null);
  const [enabledPlugins, setEnabledPlugins] = useState<Plugin[]>([]);
  const [loading, setLoading] = useState(false);

  const togglePlugin = (plugin: Plugin) => {
    setEnabledPlugins((prev) =>
      prev.includes(plugin) ? prev.filter((p) => p !== plugin) : [...prev, plugin]
    );
  };

  const handleNext = () => {
    if (step === 1) {
      if (selectedPersona) {
        // Auto-select plugins based on persona
        if (selectedPersona === "teacher") {
          setEnabledPlugins(["kru"]);
        } else if (selectedPersona === "researcher") {
          setEnabledPlugins(["paper"]);
        } else if (selectedPersona === "both") {
          setEnabledPlugins(["kru", "paper"]);
        }
        setStep(2);
      }
    } else if (step === 2) {
      handleSubmit();
    }
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const response = await fetch("/api/v1/users/me/plugins/onboarding", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("sro_access_token")}`,
        },
        body: JSON.stringify({
          persona: selectedPersona,
          enabled_plugins: enabledPlugins,
          default_provider: "ollama",
        }),
      });

      if (response.ok) {
        router.push("/dashboard");
      } else {
        console.error("Failed to submit onboarding");
      }
    } catch (error) {
      console.error("Error submitting onboarding:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-muted/30 px-4 py-8">
      <div className="w-full max-w-3xl space-y-8">
        {/* Header with Skip Option */}
        <div className="flex items-center justify-between">
          <div className="text-center flex-1">
            <h1 className="text-3xl font-bold tracking-tight">Welcome to SRO Platform V2</h1>
            <p className="text-muted-foreground mt-2">
              Let's set up your workspace to match your needs
            </p>
          </div>
          <Button
            variant="ghost"
            onClick={() => router.push("/dashboard")}
            className="text-muted-foreground hover:text-foreground"
          >
            Skip
          </Button>
        </div>

        {/* Progress indicator */}
        <div className="flex items-center justify-center gap-2">
          <div
            className={`h-2 w-8 rounded-full transition-colors ${
              step >= 1 ? "bg-primary" : "bg-muted"
            }`}
          />
          <div
            className={`h-2 w-8 rounded-full transition-colors ${
              step >= 2 ? "bg-primary" : "bg-muted"
            }`}
          />
        </div>

        {/* Step 1: Persona Selection */}
        {step === 1 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-semibold">Who are you?</h2>
              <p className="text-muted-foreground">Select your role to personalize your experience</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {PERSONAS.map((persona) => (
                <Card
                  key={persona.id}
                  className={`cursor-pointer transition-all hover:border-primary ${
                    selectedPersona === persona.id
                      ? "border-primary bg-primary/5"
                      : "border-border"
                  }`}
                  onClick={() => setSelectedPersona(persona.id)}
                >
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-primary/10 text-primary">
                          {persona.icon}
                        </div>
                        <CardTitle className="text-lg">{persona.title}</CardTitle>
                      </div>
                      {selectedPersona === persona.id && (
                        <Check className="h-5 w-5 text-primary" />
                      )}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <CardDescription>{persona.description}</CardDescription>
                  </CardContent>
                </Card>
              ))}
            </div>

            <div className="flex justify-end">
              <Button
                onClick={handleNext}
                disabled={!selectedPersona}
                size="lg"
                className="gap-2"
              >
                Continue
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}

        {/* Step 2: Plugin Selection */}
        {step === 2 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-semibold">Choose your plugins</h2>
              <p className="text-muted-foreground">
                Select the analysis tools you want to use (auto-selected based on your persona)
              </p>
            </div>

            <div className="space-y-4">
              {PLUGINS.map((plugin) => (
                <Card key={plugin.id} className="border">
                  <CardContent className="p-6">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <h3 className="font-semibold">{plugin.title}</h3>
                        <p className="text-sm text-muted-foreground mt-1">
                          {plugin.description}
                        </p>
                      </div>
                      <Switch
                        checked={enabledPlugins.includes(plugin.id)}
                        onCheckedChange={() => togglePlugin(plugin.id)}
                      />
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            <div className="flex justify-between">
              <Button
                variant="outline"
                onClick={() => setStep(1)}
                disabled={loading}
              >
                Back
              </Button>
              <Button
                onClick={handleNext}
                disabled={loading || enabledPlugins.length === 0}
                size="lg"
                className="gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Setting up...
                  </>
                ) : (
                  <>
                    Complete Setup
                    <ChevronRight className="h-4 w-4" />
                  </>
                )}
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
