"use client";

import { useState } from "react";
import type { Claim } from "@/lib/api";
import { ParameterCard } from "./ParameterCard";

type Props = {
  claim: Claim;
  onOverride: (claimId: string, key: string, value: number) => void;
  isPending: boolean;
};

export function ClaimCard({ claim, onOverride, isPending }: Props) {
  const [open, setOpen] = useState(true);
  const conf = Math.round(claim.confidence * 100);
  const confTone =
    conf >= 75 ? "text-jade" : conf >= 50 ? "text-amber" : "text-crimson";

  return (
    <article className="surface group relative overflow-hidden rounded-[24px] shadow-carve transition-all hover:border-amber/30">
      {/* side rail */}
      <div className="absolute left-0 top-0 h-full w-1 bg-gradient-to-b from-amber/60 via-amber/10 to-transparent opacity-60 transition-opacity group-hover:opacity-100" />

      <header className="flex flex-wrap items-start justify-between gap-5 border-b border-veil/50 px-6 py-5 sm:px-8">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="pill pill-amber">{claim.claim_id}</span>
            {claim.needs_manual_review && (
              <span className="pill" style={{ color: "#E8B14C", borderColor: "rgba(233,177,75,0.4)", background: "rgba(233,177,75,0.08)" }}>
                ⚑ needs review
              </span>
            )}
            <span className={`pill ${confTone}`}>
              <span className="h-1 w-1 rounded-full bg-current" />
              confidence {conf}%
            </span>
          </div>
          <p className="mt-3 font-display text-xl font-light leading-snug tracking-tightish text-bone">
            {claim.summary}
          </p>
          {claim.ai_extraction_notes && (
            <p className="mt-2 max-w-3xl text-[12px] italic leading-relaxed text-mist">
              {claim.ai_extraction_notes}
            </p>
          )}
        </div>

        <div className="text-right">
          <p className="font-mono text-[10px] uppercase tracking-widest2 text-mist">
            IOI score
          </p>
          <p className="display-num text-4xl font-light leading-none text-amber">
            {claim.ioi_score.toFixed(4)}
          </p>
        </div>
      </header>

      <div className="grid grid-cols-2 gap-px bg-veil/40 sm:grid-cols-4">
        <Stat label="Mass" value={claim.mass} />
        <Stat label="Velocity" value={claim.velocity} />
        <Stat label="Credibility" value={claim.causal_credibility} />
        <Stat label="Probability" value={claim.probability} />
      </div>

      {/* Toggle */}
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-3 border-t border-veil/50 px-6 py-3 text-left transition-colors hover:bg-amber/[0.03] sm:px-8"
      >
        <span className="flex items-center gap-3">
          <span className="font-mono text-[10px] uppercase tracking-widest2 text-amber">
            ▣ Parameters
          </span>
          <span className="font-mono text-[10px] text-mist">
            [{claim.parameters.length}]
          </span>
        </span>
        <span
          className={`font-mono text-[10px] uppercase tracking-widest2 text-mist transition-transform ${
            open ? "rotate-0" : "rotate-180"
          }`}
        >
          ▾
        </span>
      </button>

      {open && (
        <div className="px-6 pb-6 pt-1 sm:px-8 sm:pb-8">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
            {claim.parameters.map((p) => (
              <ParameterCard
                key={p.key}
                parameter={p}
                onOverride={(key, value) =>
                  onOverride(claim.claim_id, key, value)
                }
                isPending={isPending}
              />
            ))}
          </div>
        </div>
      )}

      {(claim.supporting_quotes.length > 0 ||
        claim.missing_information.length > 0) && (
        <details className="group/details border-t border-veil/50 px-6 py-4 text-sm text-mist sm:px-8">
          <summary className="flex cursor-pointer list-none items-center gap-3 font-mono text-[10px] uppercase tracking-widest2 hover:text-amber">
            <span className="transition-transform group-open/details:rotate-90">
              ▸
            </span>
            Quotes &amp; gaps
          </summary>
          <div className="mt-4 grid grid-cols-1 gap-5 md:grid-cols-2">
            {claim.supporting_quotes.length > 0 && (
              <div>
                <p className="font-mono text-[10px] uppercase tracking-widest2 text-amber">
                  Supporting quotes
                </p>
                <ul className="mt-3 space-y-3 border-l border-amber/30 pl-4">
                  {claim.supporting_quotes.map((q, i) => (
                    <li
                      key={i}
                      className="font-display text-[15px] italic leading-relaxed text-bonedim"
                    >
                      “{q}”
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {claim.missing_information.length > 0 && (
              <div>
                <p className="font-mono text-[10px] uppercase tracking-widest2 text-crimson">
                  Missing information
                </p>
                <ul className="mt-3 space-y-2 text-[13px] text-bonedim">
                  {claim.missing_information.map((m, i) => (
                    <li key={i} className="flex gap-2">
                      <span className="mt-1 h-1 w-1 shrink-0 rounded-full bg-crimson/70" />
                      {m}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </details>
      )}
    </article>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  const pct = Math.max(0, Math.min(1, value));
  return (
    <div className="relative bg-canvas/60 px-5 py-4">
      <p className="font-mono text-[10px] uppercase tracking-widest2 text-mist">
        {label}
      </p>
      <p className="mt-1 font-display text-xl font-light tracking-tightish text-bone tabular-nums">
        {value.toFixed(4)}
      </p>
      <div className="bar-track mt-2.5">
        <div className="bar-fill" style={{ width: `${pct * 100}%` }} />
      </div>
    </div>
  );
}
