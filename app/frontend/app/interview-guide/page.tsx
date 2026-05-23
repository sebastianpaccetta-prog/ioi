"use client";

export default function InterviewGuidePage() {
  return (
    <div className="flex min-h-screen flex-col bg-white">
      {/* Top bar */}
      <div className="flex items-center justify-between border-b border-gray-200 bg-white px-6 py-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-green-700">
            Wisdom for Humanity
          </p>
          <p className="text-sm text-gray-500">IOI Impact Interview Guide</p>
        </div>
        <div className="flex gap-3">
          <a
            href="/"
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-600 hover:bg-gray-50"
          >
            ← Back
          </a>
          <a
            href="/interview-guide.pdf"
            download="interview-guide.pdf"
            className="rounded-lg bg-green-700 px-4 py-2 text-sm font-medium text-white hover:bg-green-800"
          >
            Download PDF
          </a>
        </div>
      </div>

      {/* PDF viewer */}
      <div className="flex flex-1 flex-col">
        <iframe
          src="/interview-guide.pdf"
          className="h-full w-full flex-1"
          style={{ minHeight: "calc(100vh - 57px)" }}
          title="IOI Impact Interview Guide"
        />
      </div>
    </div>
  );
}
