import React, { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfWorker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut, FileText } from "lucide-react";
import { fetchAuthorizedBlob } from "../api/client";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfWorker;

interface PdfPreviewerProps {
  docId: string;
  targetPage?: number;
}

export const PdfPreviewer: React.FC<PdfPreviewerProps> = ({ docId, targetPage }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [pdfDoc, setPdfDoc] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [pageNum, setPageNum] = useState(1);
  const [numPages, setNumPages] = useState(0);
  const [scale, setScale] = useState(1.1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    let loadedDoc: pdfjsLib.PDFDocumentProxy | null = null;

    async function loadPdf() {
      setLoading(true);
      setError(null);
      try {
        const blob = await fetchAuthorizedBlob(`/api/documents/${docId}/file`);
        const buffer = await blob.arrayBuffer();
        const loadingTask = pdfjsLib.getDocument({ data: buffer });
        loadedDoc = await loadingTask.promise;
        if (!cancelled) {
          setPdfDoc(loadedDoc);
          setNumPages(loadedDoc.numPages);
          setPageNum(1);
        }
      } catch (err: any) {
        if (!cancelled) {
          setError(err?.message || "Failed to load PDF preview.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadPdf();
    return () => {
      cancelled = true;
      if (loadedDoc) {
        loadedDoc.destroy();
      }
    };
  }, [docId]);

  useEffect(() => {
    if (targetPage && numPages > 0 && targetPage >= 1 && targetPage <= numPages) {
      setPageNum(targetPage);
    }
  }, [targetPage, numPages]);

  useEffect(() => {
    let renderTask: pdfjsLib.RenderTask | null = null;
    async function renderPage() {
      if (!pdfDoc || !canvasRef.current) return;
      try {
        const page = await pdfDoc.getPage(pageNum);
        const viewport = page.getViewport({ scale });
        const canvas = canvasRef.current;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;

        canvas.height = viewport.height;
        canvas.width = viewport.width;

        renderTask = page.render({ canvasContext: ctx, viewport });
        await renderTask.promise;
      } catch {
        // ignore cancelled render
      }
    }
    renderPage();
    return () => {
      if (renderTask) {
        renderTask.cancel();
      }
    };
  }, [pdfDoc, pageNum, scale]);

  return (
    <div className="surface-card rounded-xl overflow-hidden flex flex-col h-full">
      <div className="px-4 py-2.5 border-b border-[var(--border-subtle)] flex items-center justify-between gap-2 bg-[var(--bg-elevated)]">
        <div className="flex items-center gap-2 text-xs font-medium text-[var(--text-secondary)]">
          <FileText className="w-4 h-4 text-[#C8A45D]" />
          <span>
            Page {pageNum} / {numPages || "—"}
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setPageNum((p) => Math.max(1, p - 1))}
            disabled={pageNum <= 1}
            className="p-1.5 rounded-md hover:bg-[#C8A45D]/15 disabled:opacity-40 transition"
            title="Previous page"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setPageNum((p) => Math.min(numPages, p + 1))}
            disabled={pageNum >= numPages}
            className="p-1.5 rounded-md hover:bg-[#C8A45D]/15 disabled:opacity-40 transition"
            title="Next page"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <div className="w-px h-4 bg-[var(--border-subtle)] mx-1" />
          <button
            type="button"
            onClick={() => setScale((s) => Math.max(0.6, +(s - 0.15).toFixed(2)))}
            className="p-1.5 rounded-md hover:bg-[#C8A45D]/15 transition"
            title="Zoom out"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <span className="text-xs font-mono w-11 text-center">{Math.round(scale * 100)}%</span>
          <button
            type="button"
            onClick={() => setScale((s) => Math.min(2.0, +(s + 0.15).toFixed(2)))}
            className="p-1.5 rounded-md hover:bg-[#C8A45D]/15 transition"
            title="Zoom in"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-auto p-4 flex justify-center items-start bg-[#100F0E]/40 min-h-[420px] max-h-[680px]">
        {loading && (
          <div className="py-16 text-sm text-[var(--text-secondary)]">Rendering PDF preview...</div>
        )}
        {error && (
          <div className="py-16 text-sm text-[#D96B59]">{error}</div>
        )}
        {!loading && !error && (
          <canvas ref={canvasRef} className="shadow-xl rounded border border-[var(--border-subtle)] max-w-full h-auto" />
        )}
      </div>
    </div>
  );
};
