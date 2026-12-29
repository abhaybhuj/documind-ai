import React, { useRef, useState } from "react";
import { FileUp, Loader2, Sparkles, AlertCircle } from "lucide-react";

interface UploadDropzoneProps {
  onUpload: (files: File[]) => Promise<void>;
  onLoadSamples: () => Promise<void>;
  isUploading: boolean;
}

export const UploadDropzone: React.FC<UploadDropzoneProps> = ({
  onUpload,
  onLoadSamples,
  isUploading,
}) => {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setError(null);
    const pdfs = Array.from(fileList).filter((f) =>
      f.name.toLowerCase().endsWith(".pdf")
    );
    if (pdfs.length === 0) {
      setError("Please select one or more valid .pdf files.");
      return;
    }
    try {
      await onUpload(pdfs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    }
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          void handleFiles(e.dataTransfer.files);
        }}
        className={`flex flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-8 text-center transition-colors ${
          isDragging
            ? "border-accent-500 bg-accent-50/60"
            : "border-slate-300 bg-slate-50/50 hover:border-slate-400"
        }`}
      >
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-navy-900 text-white">
          {isUploading ? (
            <Loader2 className="h-5 w-5 animate-spin" />
          ) : (
            <FileUp className="h-5 w-5" />
          )}
        </div>
        <h3 className="text-sm font-semibold text-slate-900">
          {isUploading ? "Extracting & indexing PDFs..." : "Upload PDF Documents"}
        </h3>
        <p className="mt-1 max-w-md text-xs text-slate-500">
          Drag and drop one or multiple PDF files here, or browse from your computer.
          Text is extracted page-by-page and indexed for hybrid retrieval.
        </p>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            disabled={isUploading}
            onClick={() => inputRef.current?.click()}
            className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-medium text-white shadow-sm transition hover:bg-navy-800 disabled:opacity-50"
          >
            Select PDF Files
          </button>
          <button
            type="button"
            disabled={isUploading}
            onClick={() => {
              setError(null);
              void onLoadSamples().catch((err) =>
                setError(err instanceof Error ? err.message : "Failed to load samples")
              );
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5 text-accent-600" />
            Load Sample PDFs
          </button>
        </div>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          multiple
          className="hidden"
          onChange={(e) => {
            void handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
      </div>

      {error && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
};
