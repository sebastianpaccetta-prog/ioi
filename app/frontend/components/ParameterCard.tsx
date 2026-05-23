"use client";

import { useEffect, useState } from "react";
import type { Parameter } from "@/lib/api";

type Props = {
  parameter: Parameter;
  onOverride: (key: string, value: number) => void;
  isPending: boolean;
};

export function ParameterCard({ parameter, onOverride, isPending }: Props) {
  const [draft, setDraft] = useState<string>(parameter.value.toString());
  const [showWhy, setShowWhy] = useState(false);

  useEffect(() => {
    setDraft(parameter.value.toString());
  }, [parameter.value]);

  const draftNum = Number(draft);
  const dirty =
    !Number.isNaN(draftNum) && Math.abs(draftNum - parameter.value) > 1e-9;

  const submit = () => {
    if (!dirty || Number.isNaN(draftNum)) return;
    const clamped = Math.max(parameter.min, Math.min(parameter.max, draftNum));
    onOverride(parameter.key, clamped);
  };

  const fillPct =
    ((parameter.value - parameter.min) /
      Math.max(0.0001, parameter.max - parameter.min)) *
    100;

  return (
    <article
      className={`group/param relative flex flex-col gap-3 overflow-hidden rounded-2xl border border-veil/70 bg-ink/50 p-4 transition-all hover:border-amber/40 ${
        dirty ? "ring-1 ring-amber/40" : ""
      }`}
    >
      {/* monogram letter watermark */}
      <span
        aria-hidden
        className="pointer-events-none absolute -right-2 -top-3 font-display text-7xl font-light leading-none text-bone/[0.04]"
      >
        {parameter.key}
      </span>

      <header className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-amber/15 font-mono text-[10px] font-medium text-amber">
              {parameter.key}
            </span>
            <h4 className="truncate font-display text-[15px] font-normal tracking-tightish text-bone">
              {parameter.name}
            </h4>
          </div>
          <p className="mt-0.5 font-mono text-[9px] uppercase tracking-widest2 text-mist">
            range · {parameter.min} → {parameter.max}
          </p>
        </div>
      </header>

      <div className="flex items-center gap-3">
        <input
          type="number"
          step={0.05}
          min={parameter.min}
          max={parameter.max}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={submit}
          onKeyDown={(e) => {
            if (e.key === "Enter") (e.target as HTMLInputElement).blur();
          }}
          disabled={isPending}
          className="w-20 rounded-lg border border-veil bg-canvas/80 px-2.5 py-1.5 font-mono text-sm tabular-nums text-bone transition-colors focus:border-amber disabled:opacity-50"
        />
        <div className="bar-track flex-1">
          <div className="bar-fill" style={{ width: `${fillPct}%` }} />
        </div>
      </div>

      {parameter.raw && (
        <p className="rounded-md border border-veil/50 bg-canvas/60 px-2.5 py-1.5 font-mono text-[10px] leading-relaxed text-bonedim">
          <span className="text-amber">raw · </span>
          {parameter.raw}
        </p>
      )}

      {(() => {
        const hasAi = parameter.ai_reasoning.trim().length > 0;
        const hasRubric =
          parameter.rubric_applied && parameter.reasoning.trim().length > 0;
        const hasGenericReasoning =
          !parameter.rubric_applied && parameter.reasoning.trim().length > 0;
        const hasEvidence =
          parameter.evidence.trim().length > 0 &&
          parameter.evidence !== parameter.raw;
        const anyContent =
          hasAi || hasRubric || hasGenericReasoning || hasEvidence;
        if (!anyContent) return null;
        return (
          <button
            type="button"
            onClick={() => setShowWhy((v) => !v)}
            className="self-start font-mono text-[10px] uppercase tracking-widest2 text-mist transition-colors hover:text-amber"
          >
            {showWhy ? "▾ hide reasoning" : "▸ why?"}
          </button>
        );
      })()}

      {showWhy && (
        <div className="space-y-3 rounded-xl border border-veil/60 bg-canvas/70 p-3 text-[11px] leading-relaxed">
          {parameter.ai_reasoning && (
            <div>
              <p className="font-mono text-[9px] uppercase tracking-widest2 text-amber">
                AI · raw → value
              </p>
              <p className="mt-1 text-bonedim">{parameter.ai_reasoning}</p>
            </div>
          )}
          {parameter.rubric_applied && parameter.reasoning && (
            <div>
              <p className="font-mono text-[9px] uppercase tracking-widest2 text-jade">
                Rubric · deterministic
              </p>
              <p className="mt-1 text-bonedim">{parameter.reasoning}</p>
            </div>
          )}
          {!parameter.rubric_applied &&
            !parameter.ai_reasoning &&
            parameter.reasoning && (
              <p className="text-bonedim">{parameter.reasoning}</p>
            )}
          {parameter.evidence && parameter.evidence !== parameter.raw && (
            <div>
              <p className="font-mono text-[9px] uppercase tracking-widest2 text-mist">
                Transcript evidence
              </p>
              <p className="mt-1 italic text-bonedim/90">
                “{parameter.evidence}”
              </p>
            </div>
          )}
          {!parameter.ai_reasoning &&
            !parameter.reasoning &&
            !parameter.evidence && (
              <p className="text-mist">No reasoning recorded.</p>
            )}
        </div>
      )}

      {dirty && (
        <button
          type="button"
          onClick={submit}
          disabled={isPending}
          className="self-start rounded-full border border-amber/60 bg-amber/10 px-3 py-1 font-mono text-[10px] uppercase tracking-widest2 text-amber transition-colors hover:bg-amber hover:text-ink disabled:opacity-50"
        >
          override → recompute
        </button>
      )}
    </article>
  );
}
