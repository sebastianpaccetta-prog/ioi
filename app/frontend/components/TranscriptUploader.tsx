"use client";

import { useCallback, useRef, useState } from "react";

const ACCEPTED = [".pdf", ".docx", ".txt"];
const MAX_BYTES = 20 * 1024 * 1024;

type Props = {
  files: File[];
  onChange: (files: File[]) => void;
  onAnalyze: () => void;
  isAnalyzing: boolean;
};

export function TranscriptUploader({
  files,
  onChange,
  onAnalyze,
  isAnalyzing,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const addFiles = useCallback(
    (incoming: FileList | File[]) => {
      const arr = Array.from(incoming);
      const accepted: File[] = [];
      for (const f of arr) {
        const ext = "." + f.name.split(".").pop()!.toLowerCase();
        if (!ACCEPTED.includes(ext)) {
          setError(`Unsupported file: ${f.name}`);
          continue;
        }
        if (f.size > MAX_BYTES) {
          setError(`${f.name} exceeds 20 MB`);
          continue;
        }
        accepted.push(f);
      }
      if (accepted.length) setError(null);
      onChange([...files, ...accepted]);
    },
    [files, onChange]
  );

  const remove = (idx: number) => {
    const next = files.slice();
    next.splice(idx, 1);
    onChange(next);
  };

  const totalKB = files.reduce((s, f) => s + f.size, 0) / 1024;

  return (
    <section className="surface relative overflow-hidden rounded-[28px] p-6 shadow-carve sm:p-8">
      {/* corner ornaments */}
      <Corner pos="tl" />
      <Corner pos="tr" />
      <Corner pos="bl" />
      <Corner pos="br" />

      {/* eyebrow */}
      <div className="mb-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="font-mono text-[10px] tracking-widest2 text-amber">
            01 ·
          </span>
          <span className="eyebrow">Ingest transcripts</span>
        </div>
        <span className="font-mono text-[10px] uppercase tracking-widest text-mist">
          {files.length} loaded
        </span>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (e.dataTransfer.files) addFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        className={`group relative cursor-pointer overflow-hidden rounded-2xl border border-dashed border-veil bg-ink/40 px-6 py-12 text-center transition-all hover:border-amber/60 hover:bg-amber/[0.03] ${
          drag ? "drop-active" : ""
        }`}
      >
        {/* radial accent */}
        <div className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-500 group-hover:opacity-100">
          <div className="absolute left-1/2 top-1/2 h-72 w-72 -translate-x-1/2 -translate-y-1/2 rounded-full bg-amber/10 blur-3xl" />
        </div>

        <div className="relative flex flex-col items-center gap-3">
          <div className="relative flex h-14 w-14 items-center justify-center rounded-full border border-veil bg-canvas/80">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              className="h-6 w-6 text-amber transition-transform duration-500 group-hover:-translate-y-0.5"
              stroke="currentColor"
              strokeWidth="1.4"
            >
              <path d="M12 16V4M12 4l-5 5M12 4l5 5" strokeLinecap="round" />
              <path d="M4 16v3a1 1 0 001 1h14a1 1 0 001-1v-3" strokeLinecap="round" />
            </svg>
            <span className="absolute -inset-2 rounded-full border border-amber/20 [animation:breathe_4s_ease-in-out_infinite]" />
          </div>

          <p className="font-display text-2xl font-light tracking-ultratight text-bone">
            Drop council transcripts
          </p>
          <p className="font-mono text-[10px] uppercase tracking-widest text-mist">
            or <span className="text-amber underline decoration-dotted underline-offset-4">click to browse</span> · pdf · docx · txt · ≤ 20 MB
          </p>
        </div>

        <input
          ref={inputRef}
          type="file"
          multiple
          accept={ACCEPTED.join(",")}
          className="hidden"
          onChange={(e) => e.target.files && addFiles(e.target.files)}
        />
      </div>

      {error && (
        <p
          role="alert"
          className="mt-3 flex items-center gap-2 font-mono text-[11px] text-crimson"
        >
          <span className="h-1 w-1 rounded-full bg-crimson" />
          {error}
        </p>
      )}

      {files.length > 0 && (
        <ul className="mt-5 space-y-2">
          {files.map((f, i) => (
            <li
              key={`${f.name}-${i}`}
              className="group flex items-center justify-between gap-3 rounded-xl border border-veil/60 bg-ink/40 px-4 py-2.5 text-sm transition-colors hover:border-amber/40"
            >
              <div className="flex min-w-0 items-center gap-3">
                <FileIcon name={f.name} />
                <div className="min-w-0">
                  <p className="truncate text-bone">{f.name}</p>
                  <p className="font-mono text-[10px] uppercase tracking-widest text-mist">
                    {(f.size / 1024).toFixed(0)} KB ·{" "}
                    {f.name.split(".").pop()?.toUpperCase()}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  remove(i);
                }}
                aria-label={`Remove ${f.name}`}
                className="opacity-50 transition-opacity hover:text-crimson hover:opacity-100"
              >
                <svg viewBox="0 0 16 16" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path d="M3 3l10 10M13 3L3 13" strokeLinecap="round" />
                </svg>
              </button>
            </li>
          ))}
        </ul>
      )}

      {/* Resources row */}
      <div className="mt-5 flex flex-wrap items-center gap-3">
        <span className="font-mono text-[10px] uppercase tracking-widest text-mist">
          Resources ·
        </span>
        <a
          href="/sample-transcript.pdf"
          download="sample-transcript.pdf"
          className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-widest text-amber/80 transition-colors hover:text-amber"
        >
          <svg viewBox="0 0 16 16" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M8 2v8M5 7l3 3 3-3" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M2 12h12" strokeLinecap="round" />
          </svg>
          Sample transcript
        </a>
        <span className="text-mist/40">·</span>
        <a
          href="/interview-guide"
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-widest text-amber/80 transition-colors hover:text-amber"
        >
          <svg viewBox="0 0 16 16" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="3" y="1" width="10" height="14" rx="1.5" />
            <path d="M5 5h6M5 8h6M5 11h4" strokeLinecap="round" />
          </svg>
          Interview guide
        </a>
        <span className="text-mist/40">·</span>
        <a
          href="/formula"
          className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-widest text-amber/80 transition-colors hover:text-amber"
        >
          <svg viewBox="0 0 16 16" className="h-3 w-3" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M2 8h3l2-5 2 10 2-5h3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          IOI formula
        </a>
      </div>

      {/* CTA row */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-veil/40 pt-5">
        <div className="font-mono text-[10px] uppercase tracking-widest text-mist">
          {files.length === 0 ? (
            <span>Awaiting input —</span>
          ) : (
            <>
              <span className="text-bone">{files.length}</span>
              {" · "}
              <span>{totalKB.toFixed(0)} KB total</span>
            </>
          )}
        </div>
        <button
          type="button"
          onClick={onAnalyze}
          disabled={files.length === 0 || isAnalyzing}
          className="btn-primary"
        >
          {isAnalyzing ? (
            <>
              <span className="relative flex h-2 w-2">
                <span className="absolute inset-0 animate-ping rounded-full bg-ink/60" />
                <span className="relative h-2 w-2 rounded-full bg-ink" />
              </span>
              <span>Analyzing transcripts…</span>
            </>
          ) : (
            <>
              <span>Run analysis</span>
              <span aria-hidden>→</span>
            </>
          )}
        </button>
      </div>
    </section>
  );
}

function FileIcon({ name }: { name: string }) {
  const ext = name.split(".").pop()?.toLowerCase();
  const tag =
    ext === "pdf" ? "PDF" : ext === "docx" ? "DOC" : ext === "txt" ? "TXT" : "·";
  return (
    <div className="flex h-10 w-8 shrink-0 items-end justify-center rounded-sm border border-veil bg-canvas/80 pb-1 font-mono text-[8px] tracking-widest2 text-amber">
      {tag}
    </div>
  );
}

function Corner({ pos }: { pos: "tl" | "tr" | "bl" | "br" }) {
  const cls: Record<typeof pos, string> = {
    tl: "top-3 left-3 border-t border-l",
    tr: "top-3 right-3 border-t border-r",
    bl: "bottom-3 left-3 border-b border-l",
    br: "bottom-3 right-3 border-b border-r",
  };
  return (
    <span
      aria-hidden
      className={`pointer-events-none absolute h-3 w-3 border-bone/20 ${cls[pos]}`}
    />
  );
}
