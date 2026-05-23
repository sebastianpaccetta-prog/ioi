export type Parameter = {
  key: string; // "B" | "F" | "D" | "S" | "T" | "E" | "A" | "P"
  name: string;
  value: number;
  min: number;
  max: number;
  raw: string;
  evidence: string;
  reasoning: string;
  ai_reasoning: string;
  rubric_applied: boolean;
};

export type Claim = {
  claim_id: string;
  summary: string;
  confidence: number;
  needs_manual_review: boolean;
  ioi_score: number;
  mass: number;
  velocity: number;
  causal_credibility: number;
  probability: number;
  formula: string;
  parameters: Parameter[];
  supporting_quotes: string[];
  missing_information: string[];
  ai_extraction_notes: string;
};

export type NoClaimsExplanation = {
  summary: string;
  topic: string;
  missing: string[];
};

export type AnalysisResult = {
  analysis_id: string;
  transcripts: string[];
  interviewee_name: string;
  total_ioi_score: number;
  average_ioi_score: number;
  average_extraction_confidence: number;
  formula: string;
  provider: string;
  claims: Claim[];
  no_claims_reason?: string;
  no_claims_explanation?: NoClaimsExplanation | null;
};

const BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export async function analyze(files: File[]): Promise<AnalysisResult> {
  const fd = new FormData();
  for (const f of files) fd.append("files", f);

  const res = await fetch(`${BASE}/analyze`, { method: "POST", body: fd });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function recompute(
  analysisId: string,
  claimId: string,
  overrides: Record<string, number>
): Promise<AnalysisResult> {
  const res = await fetch(`${BASE}/recompute`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      analysis_id: analysisId,
      claim_overrides: { [claimId]: overrides },
    }),
  });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export type NumericBin = {
  label: string;
  min: number | null;
  max: number | null;
  min_inclusive: boolean;
  max_inclusive: boolean;
  score: number;
};

export type KeywordRule = {
  label: string;
  score: number;
  keywords: string[];
};

export type RubricState = {
  numeric: Record<"B" | "F" | "T" | "A" | "P", NumericBin[]>;
  keyword: Record<"S" | "E", KeywordRule[]>;
};

export async function fetchRubric(): Promise<RubricState> {
  const res = await fetch(`${BASE}/rubric`);
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function saveRubric(state: RubricState): Promise<RubricState> {
  const res = await fetch(`${BASE}/rubric`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(state),
  });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function resetRubric(): Promise<RubricState> {
  const res = await fetch(`${BASE}/rubric/reset`, { method: "POST" });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function fetchStats(): Promise<{ transcript_count: number }> {
  const res = await fetch(`${BASE}/stats`);
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

async function readError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    return typeof data.detail === "string"
      ? data.detail
      : `Request failed (${res.status})`;
  } catch {
    return `Request failed (${res.status})`;
  }
}
