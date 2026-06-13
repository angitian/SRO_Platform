"use client";

import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export interface ComparisonData {
  document1: string;
  document2: string;
  commonSROs: number;
  uniqueSROs1: number;
  uniqueSROs2: number;
  similarity: number;
  differences: {
    type: string;
    subject: string;
    relation: string;
    object1: string;
    object2: string;
  }[];
}

export function ComparisonTool() {
  const [doc1, setDoc1] = useState("");
  const [doc2, setDoc2] = useState("");
  const [comparison, setComparison] = useState<ComparisonData | null>(null);

  const handleCompare = () => {
    setComparison({
      document1: doc1 || "lesson_1.pdf",
      document2: doc2 || "lesson_2.pdf",
      commonSROs: 8,
      uniqueSROs1: 4,
      uniqueSROs2: 6,
      similarity: 68.5,
      differences: [
        {
          type: "Object Mismatch",
          subject: "Linear Equation",
          relation: "has",
          object1: "Slope",
          object2: "Gradient",
        },
        {
          type: "Relation Difference",
          subject: "Function",
          relation: "requires",
          object1: "Input",
          object2: "Domain",
        },
      ],
    });
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>SRO Comparison Tool</CardTitle>
        <CardDescription>Compare SRO extractions between documents</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Document Selection */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Document 1</label>
            <Input
              placeholder="Select first document"
              value={doc1}
              onChange={(e) => setDoc1(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Document 2</label>
            <Input
              placeholder="Select second document"
              value={doc2}
              onChange={(e) => setDoc2(e.target.value)}
            />
          </div>
        </div>
        <Button onClick={handleCompare} className="w-full">
          Compare Documents
        </Button>

        {/* Comparison Results */}
        {comparison && (
          <div className="space-y-4 pt-4 border-t">
            {/* Overview */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Common SROs</p>
                <p className="text-2xl font-bold text-green-600">
                  {comparison.commonSROs}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Unique Doc 1</p>
                <p className="text-2xl font-bold text-blue-600">
                  {comparison.uniqueSROs1}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Unique Doc 2</p>
                <p className="text-2xl font-bold text-purple-600">
                  {comparison.uniqueSROs2}
                </p>
              </div>
              <div className="space-y-1">
                <p className="text-sm text-muted-foreground">Similarity</p>
                <p className="text-2xl font-bold">{comparison.similarity}%</p>
              </div>
            </div>

            {/* Differences Table */}
            <div>
              <p className="text-sm font-medium mb-2">Key Differences</p>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Type</TableHead>
                    <TableHead>Subject</TableHead>
                    <TableHead>Relation</TableHead>
                    <TableHead>Doc 1 Object</TableHead>
                    <TableHead>Doc 2 Object</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {comparison.differences.map((diff, index) => (
                    <TableRow key={index}>
                      <TableCell>
                        <Badge variant="outline">{diff.type}</Badge>
                      </TableCell>
                      <TableCell>{diff.subject}</TableCell>
                      <TableCell>{diff.relation}</TableCell>
                      <TableCell>{diff.object1}</TableCell>
                      <TableCell>{diff.object2}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
