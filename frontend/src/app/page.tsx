"use client";

import React, { useState, useRef } from "react";
import {
  Upload,
  FileText,
  CheckCircle,
  AlertCircle,
  Loader2,
  FileSpreadsheet,
  Image as ImageIcon,
  HelpCircle,
  Search,
  Cpu,
  ArrowRight,
  Database,
  ExternalLink,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";

// Types corresponding to app/models/product.py Pydantic schemas
interface AttributeSource {
  source_type: string;
  source_name: string;
  location?: string | null;
}

interface ProductAttribute {
  name: string;
  normalized_name?: string | null;
  value: string;
  unit?: string | null;
  normalized_value?: number | null;
  normalized_unit?: string | null;
  source: AttributeSource;
  extraction_method: string;
  raw_text?: string | null;
  confidence_score?: number | null;
}

interface SourceDocument {
  source_type: string;
  source_name: string;
  extracted_at: string;
  content_preview?: string | null;
}

interface Product {
  product_id: string;
  product_name?: string | null;
  manufacturer?: string | null;
  model?: string | null;
  category?: string | null;
  attributes: ProductAttribute[];
  source_documents: SourceDocument[];
  created_at: string;
}

type PipelineStage = "idle" | "uploading" | "extracting" | "structuring" | "enriching" | "completed" | "error";

export default function Dashboard() {
  const [file, setFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [stage, setStage] = useState<PipelineStage>("idle");
  const [error, setError] = useState<string | null>(null);
  const [product, setProduct] = useState<Product | null>(null);
  const [activeTab, setActiveTab] = useState<"attributes" | "trust" | "raw">("attributes");
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Simulated progress stages to match LangGraph pipeline nodes
  const [progressMsg, setProgressMsg] = useState("");

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    setError(null);

    const droppedFiles = e.dataTransfer.files;
    if (droppedFiles && droppedFiles.length > 0) {
      validateAndProcessFile(droppedFiles[0]);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    const selectedFiles = e.target.files;
    if (selectedFiles && selectedFiles.length > 0) {
      validateAndProcessFile(selectedFiles[0]);
    }
  };

  const triggerFileInput = () => {
    fileInputRef.current?.click();
  };

  const validateAndProcessFile = (file: File) => {
    const filenameLower = file.name.toLowerCase();
    const isPDF = filenameLower.endsWith(".pdf") || file.type === "application/pdf";
    const isExcel = filenameLower.endsWith(".xlsx") || 
                    file.type === "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" ||
                    file.type === "application/vnd.ms-excel";
    const isImage = filenameLower.endsWith(".png") || filenameLower.endsWith(".jpg") || filenameLower.endsWith(".jpeg") ||
                    file.type.startsWith("image/");

    if (!isPDF && !isExcel && !isImage) {
      setError("Unsupported file format. Please upload PDF, Excel (.xlsx), or Image files.");
      return;
    }

    setFile(file);
    uploadAndProcess(file);
  };

  const uploadAndProcess = async (targetFile: File) => {
    setStage("uploading");
    setProgressMsg("Sending document to backend...");
    setProduct(null);

    // Timeline triggers to simulate stepping through LangGraph execution
    const timer1 = setTimeout(() => {
      setStage("extracting");
      setProgressMsg("Node 1: Extracting raw content from source file...");
    }, 1200);

    const timer2 = setTimeout(() => {
      setStage("structuring");
      setProgressMsg("Node 2: Structuring specs & normalizing standard units...");
    }, 2800);

    const timer3 = setTimeout(() => {
      setStage("enriching");
      setProgressMsg("Node 3: Searching vector store & calling Gemini 2.5 Flash...");
    }, 4500);

    const formData = new FormData();
    formData.append("file", targetFile);

    try {
      const response = await fetch("/api/v1/process-document", {
        method: "POST",
        body: formData,
      });

      clearTimeout(timer1);
      clearTimeout(timer2);
      clearTimeout(timer3);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `Server returned error (${response.status})`);
      }

      const result: Product = await response.json();
      setProduct(result);
      setStage("completed");
      setProgressMsg("Workflow finished successfully.");
    } catch (err: any) {
      clearTimeout(timer1);
      clearTimeout(timer2);
      clearTimeout(timer3);
      setStage("error");
      setError(err.message || "Failed to process document. Ensure the FastAPI backend is running.");
      setProgressMsg("");
    }
  };

  const getFileIcon = (fileType: string, filename: string) => {
    const lower = filename.toLowerCase();
    if (lower.endsWith(".xlsx")) return <FileSpreadsheet className="w-10 h-10 text-emerald-400" />;
    if (lower.endsWith(".pdf")) return <FileText className="w-10 h-10 text-red-400" />;
    return <ImageIcon className="w-10 h-10 text-cyan-400" />;
  };

  const getConfidenceBadgeColor = (score: number) => {
    if (score >= 80) return "bg-emerald-500/10 text-emerald-400 border-emerald-500/20";
    if (score >= 50) return "bg-amber-500/10 text-amber-400 border-amber-500/20";
    return "bg-rose-500/10 text-rose-400 border-rose-500/20";
  };

  const resetDashboard = () => {
    setFile(null);
    setProduct(null);
    setStage("idle");
    setError(null);
    setProgressMsg("");
  };

  // Filter to compute AI Enriched attributes
  const enrichedAttributes = product?.attributes.filter(
    (attr) => attr.extraction_method === "ai_enrichment"
  ) || [];

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col font-sans selection:bg-teal-500/30 selection:text-teal-200">
      {/* Glow Backdrops */}
      <div className="absolute top-0 left-1/4 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute top-1/3 right-1/4 w-96 h-96 bg-teal-600/10 rounded-full blur-3xl pointer-events-none" />

      {/* Header */}
      <header className="border-b border-zinc-800 bg-zinc-900/40 backdrop-blur-md sticky top-0 z-50 px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-teal-500 p-[1px] flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <div className="w-full h-full bg-zinc-900 rounded-[11px] flex items-center justify-center">
              <Cpu className="w-5 h-5 text-teal-400" />
            </div>
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight bg-gradient-to-r from-zinc-50 via-zinc-200 to-zinc-400 bg-clip-text text-transparent">
              ForgeIQ
            </h1>
            <p className="text-xs text-zinc-400">LangGraph-Orchestrated Product Intelligence</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5 px-3 py-1 bg-zinc-800 rounded-full border border-zinc-700/50 text-xs text-zinc-300">
            <span className="w-2 h-2 rounded-full bg-teal-400 animate-pulse" />
            Stage 5 Frontend Active
          </span>
        </div>
      </header>

      {/* Main Body */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-8 flex flex-col gap-8 relative z-10">
        
        {/* Top Segment: Upload Area & Pipeline Stepper */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          
          {/* Dropzone Card */}
          <div className="lg:col-span-7 bg-zinc-900/50 backdrop-blur-md border border-zinc-800 rounded-2xl p-8 flex flex-col justify-center min-h-[320px] transition-all hover:border-zinc-700">
            {stage === "idle" ? (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={triggerFileInput}
                className={`flex flex-col items-center justify-center border-2 border-dashed rounded-xl p-8 cursor-pointer transition-all duration-300 group ${
                  isDragging 
                    ? "border-teal-400 bg-teal-950/20" 
                    : "border-zinc-850 bg-zinc-900/20 hover:border-zinc-700 hover:bg-zinc-850/20"
                }`}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileSelect}
                  className="hidden"
                  accept=".pdf,.xlsx,.png,.jpg,.jpeg"
                />
                
                <div className="w-16 h-16 rounded-full bg-zinc-850 flex items-center justify-center mb-4 border border-zinc-850 transition-all group-hover:scale-105 group-hover:bg-zinc-800">
                  <Upload className="w-6 h-6 text-zinc-400 group-hover:text-teal-400" />
                </div>
                
                <h3 className="text-lg font-semibold text-zinc-200 mb-1">
                  Upload product document
                </h3>
                <p className="text-sm text-zinc-400 text-center max-w-sm mb-4">
                  Drag and drop your file here, or click to browse. Supports PDF, Excel (.xlsx), or images.
                </p>
                <div className="flex gap-4 text-xs text-zinc-500">
                  <span className="flex items-center gap-1"><FileText className="w-3.5 h-3.5" /> PDF</span>
                  <span className="flex items-center gap-1"><FileSpreadsheet className="w-3.5 h-3.5" /> Excel</span>
                  <span className="flex items-center gap-1"><ImageIcon className="w-3.5 h-3.5" /> Image OCR</span>
                </div>
              </div>
            ) : (
              <div className="flex flex-col items-center text-center p-4">
                {file && getFileIcon(file.type, file.name)}
                <h3 className="text-lg font-semibold text-zinc-200 mt-4 max-w-md truncate">
                  {file?.name}
                </h3>
                <p className="text-xs text-zinc-500 mt-1">
                  {file ? (file.size / 1024 / 1024).toFixed(2) : "0.00"} MB
                </p>

                {stage === "error" ? (
                  <div className="mt-6 flex flex-col items-center">
                    <div className="w-12 h-12 bg-rose-500/10 border border-rose-500/20 rounded-full flex items-center justify-center mb-3">
                      <AlertCircle className="w-6 h-6 text-rose-400" />
                    </div>
                    <p className="text-sm font-medium text-rose-400 max-w-md">{error}</p>
                    <button
                      onClick={resetDashboard}
                      className="mt-6 px-5 py-2 bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold rounded-lg transition-colors border border-zinc-700"
                    >
                      Try Another Upload
                    </button>
                  </div>
                ) : stage === "completed" ? (
                  <div className="mt-6 flex flex-col items-center">
                    <div className="w-12 h-12 bg-emerald-500/10 border border-emerald-500/20 rounded-full flex items-center justify-center mb-3">
                      <CheckCircle className="w-6 h-6 text-emerald-400" />
                    </div>
                    <p className="text-sm font-medium text-emerald-400">Processing Complete!</p>
                    <div className="flex gap-3 mt-6">
                      <button
                        onClick={resetDashboard}
                        className="px-4 py-2 bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold rounded-lg transition-colors border border-zinc-700"
                      >
                        Process New File
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="mt-6 w-full max-w-xs flex flex-col items-center">
                    <Loader2 className="w-8 h-8 text-teal-400 animate-spin mb-3" />
                    <p className="text-xs font-medium text-zinc-400 tracking-wide uppercase">
                      {stage}
                    </p>
                    <p className="text-sm text-zinc-300 font-medium mt-1 animate-pulse">
                      {progressMsg}
                    </p>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Stepper Card */}
          <div className="lg:col-span-5 bg-zinc-900/50 backdrop-blur-md border border-zinc-800 rounded-2xl p-8 flex flex-col justify-between transition-all hover:border-zinc-700">
            <div>
              <h2 className="text-base font-bold text-zinc-200 mb-6 flex items-center gap-2">
                <Database className="w-4.5 h-4.5 text-teal-400" />
                Pipeline Orchestrator Flow
              </h2>
              
              <div className="relative pl-8 flex flex-col gap-8">
                {/* Stepper Track Line */}
                <div className="absolute left-[11px] top-2 bottom-2 w-[2px] bg-zinc-800" />

                {/* Step 1 */}
                <div className="relative flex gap-4 items-start">
                  <div className={`absolute -left-8 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all border ${
                    stage === "completed" || stage === "structuring" || stage === "enriching"
                      ? "bg-teal-500/10 border-teal-400/30 text-teal-400"
                      : stage === "extracting"
                      ? "bg-indigo-500/20 border-indigo-400 text-indigo-400 animate-pulse"
                      : "bg-zinc-900 border-zinc-800 text-zinc-500"
                  }`}>
                    {stage === "completed" || stage === "structuring" || stage === "enriching" ? "✓" : "1"}
                  </div>
                  <div>
                    <h3 className={`text-sm font-semibold ${stage === "extracting" ? "text-indigo-400" : "text-zinc-200"}`}>
                      Extraction Node
                    </h3>
                    <p className="text-xs text-zinc-500 mt-0.5">
                      Parse raw bytes based on file format into schema-ready data.
                    </p>
                  </div>
                </div>

                {/* Step 2 */}
                <div className="relative flex gap-4 items-start">
                  <div className={`absolute -left-8 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all border ${
                    stage === "completed" || stage === "enriching"
                      ? "bg-teal-500/10 border-teal-400/30 text-teal-400"
                      : stage === "structuring"
                      ? "bg-indigo-500/20 border-indigo-400 text-indigo-400 animate-pulse"
                      : "bg-zinc-900 border-zinc-800 text-zinc-500"
                  }`}>
                    {stage === "completed" || stage === "enriching" ? "✓" : "2"}
                  </div>
                  <div>
                    <h3 className={`text-sm font-semibold ${stage === "structuring" ? "text-indigo-400" : "text-zinc-200"}`}>
                      Structuring Node
                    </h3>
                    <p className="text-xs text-zinc-500 mt-0.5">
                      Extract attributes deterministically and normalize physical units.
                    </p>
                  </div>
                </div>

                {/* Step 3 */}
                <div className="relative flex gap-4 items-start">
                  <div className={`absolute -left-8 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all border ${
                    stage === "completed"
                      ? "bg-teal-500/10 border-teal-400/30 text-teal-400"
                      : stage === "enriching"
                      ? "bg-indigo-500/20 border-indigo-400 text-indigo-400 animate-pulse"
                      : "bg-zinc-900 border-zinc-800 text-zinc-500"
                  }`}>
                    {stage === "completed" ? "✓" : "3"}
                  </div>
                  <div>
                    <h3 className={`text-sm font-semibold ${stage === "enriching" ? "text-indigo-400" : "text-zinc-200"}`}>
                      AI Enrichment Node
                    </h3>
                    <p className="text-xs text-zinc-500 mt-0.5">
                      Query ChromaDB for RAG context and invoke Gemini 2.5 Flash.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-8 pt-4 border-t border-zinc-850 flex items-center justify-between text-xs text-zinc-500">
              <span className="flex items-center gap-1.5"><ShieldCheck className="w-3.5 h-3.5 text-teal-400" /> Deterministic Extractors</span>
              <span className="flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-indigo-400" /> Gemini 2.5 Flash</span>
            </div>
          </div>
        </section>

        {/* Bottom Segment: Results View (renders only after workflow completion) */}
        {stage === "completed" && product && (
          <section className="animate-in fade-in slide-in-from-bottom-4 duration-300 flex flex-col gap-6">
            
            {/* Top-level Product Metadata Cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              
              <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-4">
                <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Product Name</p>
                <p className="text-base font-bold mt-1 text-zinc-200 truncate">{product.product_name || "N/A"}</p>
              </div>

              <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-4">
                <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Manufacturer</p>
                <p className="text-base font-bold mt-1 text-zinc-200 truncate">{product.manufacturer || "N/A"}</p>
              </div>

              <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-4">
                <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Model</p>
                <p className="text-base font-bold mt-1 text-zinc-200 truncate">{product.model || "N/A"}</p>
              </div>

              <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-4">
                <p className="text-xs text-zinc-500 uppercase tracking-wider font-semibold">Category</p>
                <p className="text-base font-bold mt-1 text-zinc-200 truncate">{product.category || "N/A"}</p>
              </div>

            </div>

            {/* Navigation Tabs */}
            <div className="border-b border-zinc-800 flex gap-2">
              <button
                onClick={() => setActiveTab("attributes")}
                className={`pb-3 px-4 text-sm font-semibold border-b-2 transition-all ${
                  activeTab === "attributes"
                    ? "border-teal-400 text-teal-400"
                    : "border-transparent text-zinc-400 hover:text-zinc-200"
                }`}
              >
                Structured Attributes ({product.attributes.length})
              </button>
              
              <button
                onClick={() => setActiveTab("trust")}
                className={`pb-3 px-4 text-sm font-semibold border-b-2 transition-all ${
                  activeTab === "trust"
                    ? "border-teal-400 text-teal-400"
                    : "border-transparent text-zinc-400 hover:text-zinc-200"
                }`}
              >
                AI Trust & Enrichment ({enrichedAttributes.length})
              </button>

              <button
                onClick={() => setActiveTab("raw")}
                className={`pb-3 px-4 text-sm font-semibold border-b-2 transition-all ${
                  activeTab === "raw"
                    ? "border-teal-400 text-teal-400"
                    : "border-transparent text-zinc-400 hover:text-zinc-200"
                }`}
              >
                Raw Text Preview
              </button>
            </div>

            {/* Split panels based on selected tab */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
              
              {/* Main Content Area */}
              <div className="lg:col-span-12">
                
                {/* TAB 1: Structured Attributes List */}
                {activeTab === "attributes" && (
                  <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl overflow-hidden">
                    <div className="px-6 py-4 border-b border-zinc-800 flex items-center justify-between">
                      <h3 className="font-bold text-zinc-200">Normalized Product Specifications</h3>
                      <span className="text-xs text-zinc-500">All attributes derived deterministically or enriched by AI</span>
                    </div>

                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="border-b border-zinc-800 bg-zinc-950/40 text-xs font-semibold text-zinc-400 uppercase">
                            <th className="px-6 py-4">Attribute Name</th>
                            <th className="px-6 py-4">Normalized Name</th>
                            <th className="px-6 py-4">Original Value</th>
                            <th className="px-6 py-4">Normalized Value</th>
                            <th className="px-6 py-4">Source / Method</th>
                            <th className="px-6 py-4">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-zinc-850 text-sm">
                          {product.attributes.map((attr, idx) => (
                            <tr key={idx} className="hover:bg-zinc-850/20 transition-colors">
                              <td className="px-6 py-4 font-medium text-zinc-200">{attr.name}</td>
                              <td className="px-6 py-4 font-mono text-xs text-zinc-400">{attr.normalized_name || "n/a"}</td>
                              <td className="px-6 py-4">
                                <span className="bg-zinc-850 px-2 py-1 rounded text-zinc-300 text-xs">
                                  {attr.value} {attr.unit || ""}
                                </span>
                              </td>
                              <td className="px-6 py-4 text-teal-400 font-semibold">
                                {attr.normalized_value !== undefined && attr.normalized_value !== null ? (
                                  <span>{attr.normalized_value} {attr.normalized_unit || ""}</span>
                                ) : (
                                  <span className="text-zinc-500 font-normal">No conversion</span>
                                )}
                              </td>
                              <td className="px-6 py-4 text-xs text-zinc-400">
                                <div className="flex flex-col gap-0.5">
                                  <span className="capitalize">{attr.source.source_type}</span>
                                  <span className="text-[10px] text-zinc-500 max-w-[160px] truncate">{attr.source.source_name}</span>
                                </div>
                              </td>
                              <td className="px-6 py-4">
                                {attr.extraction_method === "ai_enrichment" ? (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                                    <Cpu className="w-3 h-3" /> AI Enriched
                                  </span>
                                ) : (
                                  <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-zinc-800 text-zinc-400 border border-zinc-700/50">
                                    Rule-based
                                  </span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* TAB 2: AI Trust & Enrichment Details */}
                {activeTab === "trust" && (
                  <div className="flex flex-col gap-6">
                    <div className="bg-indigo-950/10 border border-indigo-900/30 rounded-2xl p-6 flex items-center justify-between">
                      <div className="flex items-start gap-4">
                        <div className="w-12 h-12 bg-indigo-500/10 border border-indigo-500/20 rounded-xl flex items-center justify-center text-indigo-400 shrink-0">
                          <ShieldCheck className="w-6 h-6" />
                        </div>
                        <div>
                          <h3 className="font-bold text-zinc-200">AI Trust Indicators & Verification Log</h3>
                          <p className="text-sm text-zinc-400 mt-1">
                            Review provenance verification metadata for attributes filled using Gemini 2.5 Flash and RAG search.
                          </p>
                        </div>
                      </div>
                      <div className="text-right hidden sm:block">
                        <p className="text-xs text-zinc-500 font-semibold uppercase">Total Enriched</p>
                        <p className="text-2xl font-bold text-indigo-400">{enrichedAttributes.length}</p>
                      </div>
                    </div>

                    {enrichedAttributes.length === 0 ? (
                      <div className="bg-zinc-900/40 border border-zinc-800 rounded-2xl p-12 text-center">
                        <HelpCircle className="w-12 h-12 text-zinc-600 mx-auto mb-3" />
                        <h4 className="text-base font-semibold text-zinc-300">No AI-Enriched Fields</h4>
                        <p className="text-sm text-zinc-500 max-w-sm mx-auto mt-1">
                          All attributes were successfully extracted using deterministic rules. No fields required RAG enrichment.
                        </p>
                      </div>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {enrichedAttributes.map((attr, idx) => (
                          <div key={idx} className="bg-zinc-900/50 border border-zinc-800 rounded-2xl p-6 flex flex-col justify-between hover:border-zinc-700 transition-all">
                            <div>
                              {/* Header */}
                              <div className="flex justify-between items-start gap-2 mb-4">
                                <div>
                                  <h4 className="font-bold text-zinc-200">{attr.name}</h4>
                                  <p className="text-xs font-mono text-zinc-500 mt-0.5">{attr.normalized_name}</p>
                                </div>
                                <div className={`flex flex-col items-end px-3 py-1 rounded-lg border text-xs font-semibold ${getConfidenceBadgeColor(attr.confidence_score || 0)}`}>
                                  <span>{attr.confidence_score?.toFixed(1)}%</span>
                                  <span className="text-[9px] font-normal uppercase text-zinc-500">Confidence</span>
                                </div>
                              </div>

                              {/* Value Display */}
                              <div className="bg-zinc-950/40 border border-zinc-850 rounded-xl p-4 mb-4 flex justify-between items-center">
                                <div>
                                  <p className="text-[10px] text-zinc-500 font-bold uppercase tracking-wider">AI Deduced Value</p>
                                  <p className="text-lg font-bold text-teal-400 mt-0.5">
                                    {attr.value} {attr.unit || ""}
                                  </p>
                                </div>
                                {attr.normalized_value !== undefined && attr.normalized_value !== null && (
                                  <div className="text-right">
                                    <p className="text-[10px] text-zinc-500 font-bold uppercase tracking-wider">Normalized Value</p>
                                    <p className="text-sm font-semibold text-zinc-300 mt-0.5">
                                      {attr.normalized_value} {attr.normalized_unit || ""}
                                    </p>
                                  </div>
                                )}
                              </div>

                              {/* Evidence Quote */}
                              {attr.raw_text ? (
                                <div className="mb-4">
                                  <p className="text-[10px] text-zinc-500 font-bold uppercase tracking-wider mb-1.5">Evidence Snippet</p>
                                  <div className="relative bg-zinc-900 border-l-2 border-indigo-500 rounded-r-lg px-4 py-3 text-xs italic text-zinc-300 font-mono leading-relaxed">
                                    "{attr.raw_text}"
                                  </div>
                                </div>
                              ) : (
                                <div className="mb-4 text-xs text-zinc-500 italic">No exact evidence quote provided.</div>
                              )}
                            </div>

                            {/* Provenance */}
                            <div className="pt-3 border-t border-zinc-850 flex items-center justify-between text-xs text-zinc-500">
                              <span className="flex items-center gap-1.5">
                                <Cpu className="w-3.5 h-3.5 text-indigo-400" />
                                Model: {attr.source.source_name}
                              </span>
                              <span className="flex items-center gap-1 bg-zinc-900 px-2 py-0.5 rounded border border-zinc-800">
                                RAG Verified
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* TAB 3: Raw Extracted Document Preview */}
                {activeTab === "raw" && (
                  <div className="bg-zinc-900/50 border border-zinc-800 rounded-2xl p-6">
                    <div className="flex items-center justify-between border-b border-zinc-800 pb-4 mb-6">
                      <div className="flex items-center gap-2">
                        <FileText className="w-5 h-5 text-teal-400" />
                        <h3 className="font-bold text-zinc-200">Raw Document Contents</h3>
                      </div>
                      <span className="text-xs text-zinc-500">
                        {product.source_documents?.[0]?.source_type.toUpperCase()} Extraction Logs
                      </span>
                    </div>

                    <div className="bg-zinc-950 border border-zinc-850 rounded-xl p-6 font-mono text-xs text-zinc-400 overflow-y-auto max-h-[420px] whitespace-pre-wrap leading-relaxed">
                      {product.source_documents?.[0]?.content_preview ? (
                        product.source_documents[0].content_preview
                      ) : (
                        <span className="italic text-zinc-600">No content preview available in source metadata.</span>
                      )}
                    </div>
                  </div>
                )}

              </div>

            </div>

          </section>
        )}

      </main>

      {/* Footer */}
      <footer className="border-t border-zinc-850 bg-zinc-950 px-6 py-6 text-center text-xs text-zinc-500">
        <p>ForgeIQ © 2026. Made with LangGraph, Gemini 2.5 Flash, and Next.js.</p>
      </footer>
    </div>
  );
}
