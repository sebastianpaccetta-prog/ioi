"use client";

import { useEffect, useState } from "react";
import {
  fetchRubric,
  resetRubric,
  saveRubric,
  type KeywordRule,
  type NumericBin,
  type RubricState,
} from "@/lib/api";

const NUMERIC_VARS: {
  key: "B" | "F" | "T" | "A" | "P";
  label: string;
  unit: string;
}[] = [
  { key: "B", label: "Beneficiaries", unit: "people" },
  { key: "F", label: "Frequency", unit: "engagements" },
  { key: "T", label: "Time to launch", unit: "months" },
  { key: "A", label: "Attribution", unit: "%" },
  { key: "P", label: "Probability", unit: "/10" },
];

const KEYWORD_VARS: { key: "S" | "E"; label: string }[] = [
  { key: "S", label: "Stage" },
  { key: "E", label: "Evidence" },
];

function emptyNumericBin(): NumericBin {
  return {
    label: "new band",
    min: 0,
    max: 0,
    min_inclusive: true,
    max_inclusive: true,
    score: 0.5,
  };
}

function emptyKeywordRule(): KeywordRule {
  return { label: "new rule", score: 0.5, keywords: [] };
}

export function RubricBandsPanel() {
  const [state, setState] = useState<RubricState | null>(null);
  const [openVar, setOpenVar] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedAt, setSavedAt] = useState<number | null>(null);

  useEffect(() => {
    fetchRubric()
      .then(setState)
      .catch((e) =>
        setError(e instanceof Error ? e.message : "Failed to load rubric")
      );
  }, []);

  const updateNumeric = (
    key: "B" | "F" | "T" | "A" | "P",
    bins: NumericBin[]
  ) => {
    if (!state) return;
    setState({ ...state, numeric: { ...state.numeric, [key]: bins } });
    setDirty(true);
  };

  const updateKeyword = (key: "S" | "E", rules: KeywordRule[]) => {
    if (!state) return;
    setState({ ...state, keyword: { ...state.keyword, [key]: rules } });
    setDirty(true);
  };

  const save = async () => {
    if (!state) return;
    setBusy(true);
    setError(null);
    try {
      const r = await saveRubric(state);
      setState(r);
      setDirty(false);
      setSavedAt(Date.now());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await resetRubric();
      setState(r);
      setDirty(false);
      setSavedAt(Date.now());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reset failed");
    } finally {
      setBusy(false);
    }
  };

  if (!state) {
    return (
      <section className="surface relative overflow-hidden rounded-[24px] px-6 py-10 text-sm text-mist">
        {error ? (
          <span className="text-crimson">{error}</span>
        ) : (
          <div className="flex items-center gap-3">
            <div className="h-2 w-2 animate-pulse rounded-full bg-amber" />
            <span className="font-mono text-[11px] uppercase tracking-widest2">
              Loading rubric bands…
            </span>
          </div>
        )}
      </section>
    );
  }

  return (
    <section className="surface relative overflow-hidden rounded-[24px] shadow-carve">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-veil/40 px-6 py-5 sm:px-8">
        <div>
          <div className="flex items-center gap-3">
            <span className="h-px w-8 bg-jade" />
            <span className="eyebrow text-jade">Rubric · calibration</span>
          </div>
          <h2 className="mt-3 font-display text-2xl font-light tracking-tightish text-bone">
            Bands &amp; rules
          </h2>
          <p className="mt-1.5 max-w-2xl text-[12.5px] leading-relaxed text-bonedim">
            Map raw transcript values to scores. Saves persist on the backend
            and apply to every future analysis.
          </p>
        </div>
        <div className="flex items-center gap-3">
          {savedAt && !dirty && (
            <span className="pill pill-jade">
              <span className="h-1 w-1 rounded-full bg-jade" />
              saved
            </span>
          )}
          {dirty && (
            <span className="pill pill-amber">
              <span className="h-1 w-1 rounded-full bg-amber" />
              unsaved
            </span>
          )}
          <button
            type="button"
            onClick={reset}
            disabled={busy}
            className="btn-ghost disabled:opacity-40"
          >
            <span className="font-mono text-[10px] tracking-widest2">
              ↺ DEFAULTS
            </span>
          </button>
          <button
            type="button"
            onClick={save}
            disabled={busy || !dirty}
            className="btn-ghost disabled:opacity-40"
          >
            <span className="font-mono text-[10px] tracking-widest2">
              {busy ? "SAVING…" : "✓ SAVE BANDS"}
            </span>
          </button>
        </div>
      </header>

      {error && (
        <p
          role="alert"
          className="mx-6 mt-4 rounded-md border border-crimson/30 bg-crimson/5 px-3 py-2 font-mono text-[11px] text-crimson sm:mx-8"
        >
          {error}
        </p>
      )}

      <div className="space-y-2 px-3 py-4 sm:px-5">
        {NUMERIC_VARS.map((v) => (
          <NumericBandsBlock
            key={v.key}
            varKey={v.key}
            label={v.label}
            unit={v.unit}
            bins={state.numeric[v.key]}
            isOpen={openVar === v.key}
            onToggle={() => setOpenVar(openVar === v.key ? null : v.key)}
            onChange={(bins) => updateNumeric(v.key, bins)}
            disabled={busy}
          />
        ))}
        {KEYWORD_VARS.map((v) => (
          <KeywordRulesBlock
            key={v.key}
            varKey={v.key}
            label={v.label}
            rules={state.keyword[v.key]}
            isOpen={openVar === v.key}
            onToggle={() => setOpenVar(openVar === v.key ? null : v.key)}
            onChange={(rules) => updateKeyword(v.key, rules)}
            disabled={busy}
          />
        ))}
      </div>
    </section>
  );
}

function VarHeader({
  varKey,
  label,
  meta,
  isOpen,
  onToggle,
}: {
  varKey: string;
  label: string;
  meta: string;
  isOpen: boolean;
  onToggle: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className="flex w-full items-center justify-between gap-3 px-5 py-4 text-left transition-colors hover:bg-amber/[0.03]"
    >
      <div className="flex items-center gap-4">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-amber/40 bg-amber/10 font-display text-base font-light text-amber">
          {varKey}
        </span>
        <div>
          <div className="font-display text-[17px] font-normal tracking-tightish text-bone">
            {label}
          </div>
          <div className="font-mono text-[10px] uppercase tracking-widest2 text-mist">
            {meta}
          </div>
        </div>
      </div>
      <span
        className={`font-mono text-[10px] tracking-widest2 text-mist transition-transform ${
          isOpen ? "rotate-180" : ""
        }`}
      >
        ▾
      </span>
    </button>
  );
}

function NumericBandsBlock({
  varKey,
  label,
  unit,
  bins,
  isOpen,
  onToggle,
  onChange,
  disabled,
}: {
  varKey: string;
  label: string;
  unit: string;
  bins: NumericBin[];
  isOpen: boolean;
  onToggle: () => void;
  onChange: (bins: NumericBin[]) => void;
  disabled: boolean;
}) {
  const updateBin = (idx: number, patch: Partial<NumericBin>) => {
    const next = bins.slice();
    next[idx] = { ...next[idx], ...patch };
    onChange(next);
  };

  const splitBin = (idx: number) => {
    const b = bins[idx];
    if (b.min == null || b.max == null) return;
    const mid = (b.min + b.max) / 2;
    const left: NumericBin = {
      ...b,
      label: `${b.label} (lo)`,
      max: mid,
      max_inclusive: false,
    };
    const right: NumericBin = {
      ...b,
      label: `${b.label} (hi)`,
      min: mid,
      min_inclusive: true,
    };
    const next = bins.slice();
    next.splice(idx, 1, left, right);
    onChange(next);
  };

  const removeBin = (idx: number) => {
    if (bins.length <= 1) return;
    const next = bins.slice();
    next.splice(idx, 1);
    onChange(next);
  };

  const addBin = () => onChange([...bins, emptyNumericBin()]);

  return (
    <div className="overflow-hidden rounded-2xl border border-veil/60 bg-ink/40">
      <VarHeader
        varKey={varKey}
        label={label}
        meta={`${bins.length} band${bins.length === 1 ? "" : "s"} · units · ${unit}`}
        isOpen={isOpen}
        onToggle={onToggle}
      />

      {isOpen && (
        <div className="border-t border-veil/50 px-4 py-4">
          <div className="hidden grid-cols-[1.6fr_repeat(5,minmax(0,1fr))_auto] gap-2 px-2 pb-2 font-mono text-[9px] uppercase tracking-widest2 text-mist sm:grid">
            <span>label</span>
            <span>min</span>
            <span>incl</span>
            <span>max</span>
            <span>incl</span>
            <span>score</span>
            <span></span>
          </div>
          <div className="space-y-1.5">
            {bins.map((bin, i) => (
              <div
                key={i}
                className="grid grid-cols-2 items-center gap-2 rounded-lg border border-veil/50 bg-canvas/60 p-2 transition-colors hover:border-amber/30 sm:grid-cols-[1.6fr_repeat(5,minmax(0,1fr))_auto]"
              >
                <input
                  type="text"
                  value={bin.label}
                  disabled={disabled}
                  onChange={(e) => updateBin(i, { label: e.target.value })}
                  className="col-span-2 rounded border border-veil bg-ink/60 px-2 py-1 text-[12px] text-bone sm:col-span-1"
                />
                <input
                  type="number"
                  step="any"
                  value={bin.min ?? ""}
                  placeholder="−∞"
                  disabled={disabled}
                  onChange={(e) =>
                    updateBin(i, {
                      min: e.target.value === "" ? null : Number(e.target.value),
                    })
                  }
                  className="rounded border border-veil bg-ink/60 px-2 py-1 font-mono text-[11px] tabular-nums text-bone"
                />
                <select
                  value={bin.min_inclusive ? "in" : "ex"}
                  disabled={disabled}
                  onChange={(e) =>
                    updateBin(i, { min_inclusive: e.target.value === "in" })
                  }
                  className="rounded border border-veil bg-ink/60 px-1 py-1 font-mono text-[11px] text-bone"
                >
                  <option value="in">[</option>
                  <option value="ex">(</option>
                </select>
                <input
                  type="number"
                  step="any"
                  value={bin.max ?? ""}
                  placeholder="+∞"
                  disabled={disabled}
                  onChange={(e) =>
                    updateBin(i, {
                      max: e.target.value === "" ? null : Number(e.target.value),
                    })
                  }
                  className="rounded border border-veil bg-ink/60 px-2 py-1 font-mono text-[11px] tabular-nums text-bone"
                />
                <select
                  value={bin.max_inclusive ? "in" : "ex"}
                  disabled={disabled}
                  onChange={(e) =>
                    updateBin(i, { max_inclusive: e.target.value === "in" })
                  }
                  className="rounded border border-veil bg-ink/60 px-1 py-1 font-mono text-[11px] text-bone"
                >
                  <option value="in">]</option>
                  <option value="ex">)</option>
                </select>
                <input
                  type="number"
                  step="0.01"
                  value={bin.score}
                  disabled={disabled}
                  onChange={(e) =>
                    updateBin(i, { score: Number(e.target.value) })
                  }
                  className="rounded border border-amber/30 bg-amber/5 px-2 py-1 font-mono text-[11px] tabular-nums text-amber"
                />
                <div className="flex items-center justify-end gap-1">
                  <button
                    type="button"
                    onClick={() => splitBin(i)}
                    disabled={disabled || bin.min == null || bin.max == null}
                    title="split this band in two"
                    className="rounded border border-veil px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-widest2 text-mist hover:border-amber hover:text-amber disabled:opacity-30"
                  >
                    split
                  </button>
                  <button
                    type="button"
                    onClick={() => removeBin(i)}
                    disabled={disabled || bins.length <= 1}
                    title="remove band"
                    className="rounded border border-veil px-1.5 py-0.5 font-mono text-[9px] text-mist hover:border-crimson hover:text-crimson disabled:opacity-30"
                  >
                    ×
                  </button>
                </div>
              </div>
            ))}
          </div>
          <button
            type="button"
            onClick={addBin}
            disabled={disabled}
            className="mt-3 rounded-lg border border-dashed border-veil px-3 py-1.5 font-mono text-[10px] uppercase tracking-widest2 text-mist transition-colors hover:border-amber hover:text-amber disabled:opacity-50"
          >
            + add band
          </button>
        </div>
      )}
    </div>
  );
}

function KeywordRulesBlock({
  varKey,
  label,
  rules,
  isOpen,
  onToggle,
  onChange,
  disabled,
}: {
  varKey: string;
  label: string;
  rules: KeywordRule[];
  isOpen: boolean;
  onToggle: () => void;
  onChange: (rules: KeywordRule[]) => void;
  disabled: boolean;
}) {
  const updateRule = (idx: number, patch: Partial<KeywordRule>) => {
    const next = rules.slice();
    next[idx] = { ...next[idx], ...patch };
    onChange(next);
  };

  const removeRule = (idx: number) => {
    if (rules.length <= 1) return;
    const next = rules.slice();
    next.splice(idx, 1);
    onChange(next);
  };

  const addRule = () => onChange([...rules, emptyKeywordRule()]);

  return (
    <div className="overflow-hidden rounded-2xl border border-veil/60 bg-ink/40">
      <VarHeader
        varKey={varKey}
        label={label}
        meta={`${rules.length} rule${rules.length === 1 ? "" : "s"} · keyword-based`}
        isOpen={isOpen}
        onToggle={onToggle}
      />

      {isOpen && (
        <div className="border-t border-veil/50 px-4 py-4">
          <div className="space-y-1.5">
            {rules.map((rule, i) => (
              <div
                key={i}
                className="grid grid-cols-1 gap-2 rounded-lg border border-veil/50 bg-canvas/60 p-2 transition-colors hover:border-jade/30 sm:grid-cols-[1.2fr_4fr_minmax(0,80px)_auto]"
              >
                <input
                  type="text"
                  value={rule.label}
                  disabled={disabled}
                  onChange={(e) => updateRule(i, { label: e.target.value })}
                  className="rounded border border-veil bg-ink/60 px-2 py-1 text-[12px] text-bone"
                  placeholder="label"
                />
                <input
                  type="text"
                  value={rule.keywords.join(", ")}
                  disabled={disabled}
                  onChange={(e) =>
                    updateRule(i, {
                      keywords: e.target.value
                        .split(",")
                        .map((k) => k.trim())
                        .filter(Boolean),
                    })
                  }
                  className="rounded border border-veil bg-ink/60 px-2 py-1 font-mono text-[11px] text-bone"
                  placeholder="keyword1, keyword2, …"
                />
                <input
                  type="number"
                  step="0.01"
                  value={rule.score}
                  disabled={disabled}
                  onChange={(e) =>
                    updateRule(i, { score: Number(e.target.value) })
                  }
                  className="rounded border border-jade/30 bg-jade/5 px-2 py-1 font-mono text-[11px] tabular-nums text-jade"
                />
                <button
                  type="button"
                  onClick={() => removeRule(i)}
                  disabled={disabled || rules.length <= 1}
                  className="justify-self-end rounded border border-veil px-2 py-0.5 font-mono text-[9px] text-mist hover:border-crimson hover:text-crimson disabled:opacity-30"
                >
                  ×
                </button>
              </div>
            ))}
          </div>
          <button
            type="button"
            onClick={addRule}
            disabled={disabled}
            className="mt-3 rounded-lg border border-dashed border-veil px-3 py-1.5 font-mono text-[10px] uppercase tracking-widest2 text-mist transition-colors hover:border-jade hover:text-jade disabled:opacity-50"
          >
            + add rule
          </button>
        </div>
      )}
    </div>
  );
}
