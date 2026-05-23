"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { TranscriptUploader } from "@/components/TranscriptUploader";
import { IUScoreDisplay } from "@/components/IUScoreDisplay";
import { ClaimCard } from "@/components/ClaimCard";
import { RubricBandsPanel } from "@/components/RubricBandsPanel";
import {
  analyze as apiAnalyze,
  recompute as apiRecompute,
  fetchStats,
  type AnalysisResult,
} from "@/lib/api";

export default function Home() {
  const [files, setFiles] = useState<File[]>([]);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isRecomputing, setIsRecomputing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [transcriptCount, setTranscriptCount] = useState<number>(24);

  useEffect(() => {
    fetchStats().then((s) => setTranscriptCount(s.transcript_count)).catch(() => {});
  }, []);

  const handleAnalyze = async () => {
    setError(null);
    setIsAnalyzing(true);
    try {
      const r = await apiAnalyze(files);
      setResult(r);
      fetchStats().then((s) => setTranscriptCount(s.transcript_count)).catch(() => {});
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleOverride = async (
    claimId: string,
    key: string,
    value: number
  ) => {
    if (!result) return;
    setIsRecomputing(true);
    setError(null);
    try {
      const updated = await apiRecompute(result.analysis_id, claimId, {
        [key]: value,
      });
      setResult(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Recompute failed");
    } finally {
      setIsRecomputing(false);
    }
  };

  const reset = () => {
    setFiles([]);
    setResult(null);
    setError(null);
  };

  return (
    <main className="relative z-10 min-h-screen">
      {/* TOP NAV */}
      <nav className="px-6 pt-6 sm:px-10 lg:px-16">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-6">
          <div className="flex items-center gap-5">
            <div className="relative h-14 w-[224px] shrink-0 sm:h-16 sm:w-[256px]">
              <Image
                src="/w4h-logo.png"
                alt="Wisdom for Humanity"
                fill
                sizes="(min-width: 640px) 256px, 224px"
                className="object-contain object-left drop-shadow-[0_2px_12px_rgba(91,163,65,0.25)]"
                priority
              />
            </div>
            <div className="hidden flex-col border-l border-veil/60 pl-5 leading-none md:flex">
              <span className="font-mono text-[10px] uppercase tracking-widest2 text-amber">
                IOI · Console
              </span>
              <span className="mt-1 font-display text-[14px] font-light tracking-tightish text-bonedim">
                Impact-of-Investment Analyzer
              </span>
            </div>
          </div>

          <div className="hidden items-center gap-6 sm:flex">
            <div className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-jade" />
              <span className="font-mono text-[10px] uppercase tracking-widest2 text-mist">
                Online Console · v1.0
              </span>
            </div>
            {result && (
              <button type="button" onClick={reset} className="btn-ghost">
                <span className="font-mono text-[10px] tracking-widest2">
                  ↺ NEW SESSION
                </span>
              </button>
            )}
          </div>
        </div>
        <div className="hairline mt-6" />
      </nav>

      {/* CONTENT */}
      <div className="px-6 pb-24 pt-10 sm:px-10 lg:px-16">
        <div className="mx-auto max-w-[1400px]">
          {!result && (
            <section className="grid grid-cols-1 gap-12 lg:grid-cols-12 lg:gap-16">
              {/* HERO TEXT */}
              <div className="lg:col-span-7 lg:pt-6">
                <div className="flex items-center gap-3">
                  <span className="h-px w-10 bg-amber" />
                  <span className="eyebrow text-amber">
                    Impact · of · Investment
                  </span>
                </div>

                <h1 className="mt-7 font-display text-[clamp(2.8rem,7vw,5.6rem)] font-light leading-[0.95] tracking-ultratight text-bone">
                  <span className="block animate-riseIn [animation-delay:0.05s]">
                    Read the
                  </span>
                  <span className="block animate-riseIn [animation-delay:0.18s]">
                    <em className="not-italic text-amber">unspoken</em> signal
                  </span>
                  <span className="block animate-riseIn [animation-delay:0.32s]">
                    inside the council.
                  </span>
                </h1>

                <p className="mt-8 max-w-xl text-[15px] leading-relaxed text-bonedim animate-fadeIn [animation-delay:0.6s]">
                  Upload Wisdom Council transcripts. The IOI engine extracts
                  every claim, scores it across eight rubric variables, and
                  surfaces a single, defensible Impact-of-Investment number — so
                  judgment can stay where it belongs:{" "}
                  <span className="text-bone">with you</span>.
                </p>

                <div className="mt-10 grid grid-cols-3 gap-4 border-t border-veil/60 pt-6 animate-fadeIn [animation-delay:0.85s]">
                  <Stat n="08" label="Rubric variables" />
                  <Stat n={String(transcriptCount)} label="Transcripts analyzed" />
                  <Stat n="100%" label="Cloud · secure" />
                </div>
              </div>

              {/* UPLOADER */}
              <div className="lg:col-span-5">
                <div className="animate-riseIn [animation-delay:0.4s]">
                  <TranscriptUploader
                    files={files}
                    onChange={setFiles}
                    onAnalyze={handleAnalyze}
                    isAnalyzing={isAnalyzing}
                  />
                </div>
              </div>

              {/* MARQUEE */}
              <div className="col-span-1 -mx-6 mt-4 overflow-hidden border-y border-veil/50 py-4 sm:-mx-10 lg:col-span-12 lg:-mx-16">
                <div className="marquee gap-12 font-display text-[2.2rem] font-light tracking-ultratight text-bone/30">
                  {Array.from({ length: 2 }).map((_, k) => (
                    <div
                      key={k}
                      className="flex shrink-0 items-center gap-12 pr-12"
                    >
                      <span>Beneficiaries</span>
                      <Dot />
                      <span className="italic text-amber/60">Frequency</span>
                      <Dot />
                      <span>Duration</span>
                      <Dot />
                      <span className="italic text-jade/60">Stage</span>
                      <Dot />
                      <span>Time-to-launch</span>
                      <Dot />
                      <span className="italic text-amber/60">Evidence</span>
                      <Dot />
                      <span>Attribution</span>
                      <Dot />
                      <span className="italic text-jade/60">Probability</span>
                      <Dot />
                    </div>
                  ))}
                </div>
              </div>

              {/* RUBRIC */}
              <div className="lg:col-span-12 animate-fadeIn [animation-delay:0.9s]">
                <RubricBandsPanel />
              </div>
            </section>
          )}

          {error && (
            <div
              role="alert"
              className="mb-6 mt-4 flex items-start gap-3 rounded-2xl border border-crimson/30 bg-crimson/5 px-5 py-4 text-sm text-crimson"
            >
              <span className="mt-0.5 inline-block h-1.5 w-1.5 shrink-0 rounded-full bg-crimson" />
              <span>{error}</span>
            </div>
          )}

          {result && (
            <section className="space-y-10">
              <IUScoreDisplay
                total={result.total_ioi_score}
                average={result.average_ioi_score}
                claims={result.claims.length}
                formula={result.formula}
                provider={result.provider}
              />

              <div>
                <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
                  <div className="flex items-baseline gap-4">
                    <span className="eyebrow text-amber">02 ·</span>
                    <h2 className="font-display text-3xl font-light tracking-ultratight text-bone">
                      Claim ledger
                    </h2>
                    <span className="font-mono text-[11px] text-mist">
                      [{result.claims.length} entries]
                    </span>
                  </div>
                  <p className="font-mono text-[11px] uppercase tracking-widest text-mist">
                    Source · {result.transcripts.join(", ")}
                    {result.interviewee_name && (
                      <>
                        {" "}
                        · interviewee{" "}
                        <span className="text-bone">
                          {result.interviewee_name}
                        </span>
                      </>
                    )}
                  </p>
                </div>

                <div className="space-y-6 stagger">
                  {result.claims.map((c) => (
                    <ClaimCard
                      key={c.claim_id}
                      claim={c}
                      onOverride={handleOverride}
                      isPending={isRecomputing}
                    />
                  ))}
                  {result.claims.length === 0 && (
                    <div className="surface rounded-2xl px-6 py-8 sm:px-8">
                      <div className="flex items-center justify-center gap-2">
                        <span
                          className="inline-block h-2 w-2 rounded-full bg-amber"
                          aria-hidden
                        />
                        <p className="text-center text-base font-semibold text-white">
                          No claims were detected in the transcript
                        </p>
                      </div>

                      {(result.no_claims_explanation?.summary ||
                        result.no_claims_reason) && (
                        <p className="mx-auto mt-3 max-w-2xl text-center text-sm leading-relaxed text-bone">
                          {result.no_claims_explanation?.summary ||
                            result.no_claims_reason}
                        </p>
                      )}

                      {result.no_claims_explanation?.topic && (
                        <div className="mt-6 w-full rounded-xl border border-veil/40 bg-white/[0.02] px-5 py-4">
                          <p className="mb-1 font-mono text-[10px] font-semibold uppercase tracking-widest2 text-bonedim">
                            What the transcript discusses
                          </p>
                          <p className="text-justify text-sm leading-relaxed text-bone hyphens-auto">
                            {result.no_claims_explanation.topic}
                          </p>
                        </div>
                      )}

                      {result.no_claims_explanation?.missing &&
                        result.no_claims_explanation.missing.length > 0 && (
                          <div className="mt-4 w-full">
                            <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-widest2 text-bonedim">
                              Missing for a scorable IOI claim
                            </p>
                            <ul className="space-y-2">
                              {result.no_claims_explanation.missing.map(
                                (item, i) => (
                                  <li
                                    key={i}
                                    className="flex gap-3 rounded-lg border border-veil/30 bg-white/[0.015] px-4 py-3"
                                  >
                                    <span
                                      className="mt-1.5 inline-block h-1.5 w-1.5 shrink-0 rounded-full bg-amber"
                                      aria-hidden
                                    />
                                    <span className="text-justify text-sm leading-relaxed text-bone hyphens-auto">
                                      {item}
                                    </span>
                                  </li>
                                )
                              )}
                            </ul>
                          </div>
                        )}
                    </div>
                  )}
                </div>
              </div>
            </section>
          )}
        </div>
      </div>

      {/* FOOTER */}
      <footer className="border-t border-veil/50 px-6 py-8 sm:px-10 lg:px-16">
        <div className="mx-auto flex max-w-[1400px] items-center justify-center font-mono text-[10px] uppercase tracking-widest2 text-mist">
          <span>© Wisdom for Humanity · IOI Engine</span>
        </div>
      </footer>
    </main>
  );
}

function Stat({ n, label }: { n: string; label: string }) {
  return (
    <div>
      <div className="font-display text-3xl font-light tracking-ultratight text-bone">
        {n}
      </div>
      <div className="mt-1 font-mono text-[10px] uppercase tracking-widest text-mist">
        {label}
      </div>
    </div>
  );
}

function Dot() {
  return <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-amber/40" />;
}
