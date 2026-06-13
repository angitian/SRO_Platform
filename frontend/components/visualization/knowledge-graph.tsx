"use client";

import { useEffect, useRef } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export interface SROTriple {
  id: string;
  subject: string;
  relation: string;
  object: string;
  confidence: number;
}

export interface KnowledgeGraphProps {
  triples: SROTriple[];
}

export function KnowledgeGraph({ triples }: KnowledgeGraphProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Set canvas size
    canvas.width = canvas.offsetWidth;
    canvas.height = canvas.offsetHeight;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw nodes and edges
    const nodes = new Map<string, { x: number; y: number; color: string }>();
    const nodeRadius = 20;
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;

    // Extract unique entities
    const entities = new Set<string>();
    triples.forEach((triple) => {
      entities.add(triple.subject);
      entities.add(triple.object);
    });

    // Position nodes in a circle
    const entityArray = Array.from(entities);
    entityArray.forEach((entity, index) => {
      const angle = (index / entityArray.length) * 2 * Math.PI;
      const radius = Math.min(canvas.width, canvas.height) / 3;
      nodes.set(entity, {
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
        color: index % 2 === 0 ? "#3b82f6" : "#10b981",
      });
    });

    // Draw edges
    ctx.strokeStyle = "#94a3b8";
    ctx.lineWidth = 1;
    triples.forEach((triple) => {
      const subject = nodes.get(triple.subject);
      const object = nodes.get(triple.object);
      if (subject && object) {
        ctx.beginPath();
        ctx.moveTo(subject.x, subject.y);
        ctx.lineTo(object.x, object.y);
        ctx.stroke();
      }
    });

    // Draw nodes
    nodes.forEach((node, entity) => {
      ctx.beginPath();
      ctx.arc(node.x, node.y, nodeRadius, 0, 2 * Math.PI);
      ctx.fillStyle = node.color;
      ctx.fill();
      ctx.strokeStyle = "#1e293b";
      ctx.lineWidth = 2;
      ctx.stroke();

      // Draw label
      ctx.fillStyle = "#1e293b";
      ctx.font = "12px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(entity.substring(0, 10), node.x, node.y - nodeRadius - 5);
    });
  }, [triples]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Knowledge Graph</CardTitle>
        <CardDescription>Interactive SRO relationship visualization</CardDescription>
      </CardHeader>
      <CardContent>
        <canvas
          ref={canvasRef}
          className="w-full h-96 border rounded-lg bg-background"
        />
      </CardContent>
    </Card>
  );
}
