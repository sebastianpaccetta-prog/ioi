"use client";

import Image from "next/image";

export default function FormulaPage() {
  return (
    <div className="flex min-h-screen flex-col bg-canvas text-bone">
      {/* Top bar */}
      <div className="flex items-center justify-between border-b border-veil px-6 py-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-amber">
            Wisdom for Humanity
          </p>
          <p className="text-sm text-mist">IOI Formula Reference</p>
        </div>
        <div className="flex gap-3">
          <a
            href="/"
            className="rounded-lg border border-veil px-4 py-2 text-sm text-bonedim hover:border-amber/40 hover:text-bone transition-colors"
          >
            ← Back
          </a>
          <a
            href="/formula.png"
            download="ioi-formula.png"
            className="rounded-lg bg-amber px-4 py-2 text-sm font-medium text-ink hover:bg-ember transition-colors"
          >
            Download
          </a>
        </div>
      </div>

      {/* Formula image */}
      <div className="flex flex-1 items-start justify-center px-6 py-10">
        <div className="w-full max-w-4xl">
          <Image
            src="/formula.png"
            alt="IOI Formula — B × F × D × S × T × E × A × P"
            width={1200}
            height={900}
            className="h-auto w-full rounded-xl"
            priority
          />
        </div>
      </div>
    </div>
  );
}
