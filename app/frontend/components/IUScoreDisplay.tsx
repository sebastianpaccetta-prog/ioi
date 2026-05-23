"use client";

import { useEffect, useRef, useState } from "react";

type Props = {
  total: number;
  average: number;
  claims: number;
  formula: string;
  provider: string;
};

export function IUScoreDisplay({
  total,
  average,
  claims,
  formula,
  provider,
}: Props) {
  const [display, setDisplay] = useState<number>(total);
  const prev = useRef<number>(total);

  useEffect(() => {
    const start = prev.current;
    const end = total;
    if (start === end) {
      setDisplay(end);
      return;
    }
    const duration = 900;
    const startTime = performance.now();
    let raf = 0;
    const tick = (now: number) => {
      const t = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(start + (end - start) * eased);
      if (t < 1) raf = requestAnimationFrame(tick);
      else prev.current = end;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [total]);

  const formatted = display.toFixed(4);

  return (
    <section className="surface relative overflow-hidden rounded-[28px] px-6 py-10 shadow-carve sm:px-12 sm:py-14">
      {/* decorative diagonal stripes */}
      <div
        aria-hidden
        className="stripe-accent pointer-events-none absolute -right-20 -top-20 h-64 w-64 rotate-12 opacity-40"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -left-32 bottom-[-8rem] h-80 w-80 rounded-full bg-amber/10 blur-3xl"
      />

      <div className="relative grid grid-cols-1 items-center gap-10 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <div className="flex items-center gap-3">
            <span className="h-px w-10 bg-amber" />
            <span className="eyebrow text-amber">Section 01 · Headline</span>
          </div>
          <h2 className="mt-5 font-display text-[clamp(2rem,4vw,3rem)] font-light leading-[1] tracking-ultratight text-bone">
            Total Impact-of-Investment
          </h2>
          <p className="mt-4 max-w-md text-[14px] leading-relaxed text-bonedim">
            Aggregate of every claim extracted from the council session. Weighted
            by mass, velocity, causal credibility, and probability — recomputed
            live whenever you override a parameter.
          </p>

          <dl className="mt-7 grid grid-cols-3 gap-4 border-t border-veil/60 pt-5">
            <Field label="Claims" value={claims.toString()} />
            <Field
              label="Avg / claim"
              value={average.toFixed(4)}
              mono
            />
            <Field label="Engine" value={provider} mono />
          </dl>
        </div>

        <div className="relative flex justify-center lg:col-span-7 lg:justify-end">
          <div className="score-halo relative">
            <div className="relative isolate flex flex-col items-end">
              <span className="font-mono text-[10px] uppercase tracking-widest2 text-amber">
                IOI · score
              </span>
              <div
                className="display-num mt-1 text-[clamp(5rem,14vw,11rem)] font-light leading-[0.85] text-bone"
                aria-live="polite"
                key={total}
              >
                {Array.from(formatted).map((ch, i) => (
                  <span
                    key={`${i}-${ch}`}
                    className="ticker-digit inline-block"
                    style={{ animationDelay: `${i * 0.04}s` }}
                  >
                    {ch === "." ? (
                      <span className="text-amber">.</span>
                    ) : (
                      ch
                    )}
                  </span>
                ))}
              </div>
              <div className="mt-3 flex items-center gap-2 self-end font-mono text-[10px] uppercase tracking-widest text-mist">
                <span className="h-1 w-1 rounded-full bg-jade" />
                Live · recomputed deterministically
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Formula footer */}
      <div className="relative mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-veil/60 pt-5">
        <span className="font-mono text-[10px] uppercase tracking-widest2 text-mist">
          Formula
        </span>
        <code className="rounded-md border border-veil bg-ink/60 px-3 py-1.5 font-mono text-[11px] text-amber">
          {formula}
        </code>
      </div>
    </section>
  );
}

function Field({
  label,
  value,
  mono,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div>
      <dt className="font-mono text-[10px] uppercase tracking-widest text-mist">
        {label}
      </dt>
      <dd
        className={
          mono
            ? "mt-1 font-mono text-base text-bone tabular-nums"
            : "mt-1 font-display text-2xl font-light tracking-ultratight text-bone"
        }
      >
        {value}
      </dd>
    </div>
  );
}
