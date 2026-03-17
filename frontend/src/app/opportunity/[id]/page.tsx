"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Opportunity {
  id: string;
  run_id: string;
  source_id: string;
  title: string;
  url: string;
  issuing_organization: string;
  deadline: string | null;
  budget: string | null;
  location: string | null;
  summary: string;
  required_documents: string[];
  eligibility: string;
  submission_steps: string;
  confidence_score: number;
  match_score: number;
  match_reason: string;
  blockers: string[];
  recommended_action: string;
}

const SOURCE_NAMES: Record<string, string> = {
  sam_gov: "SAM.gov",
  grants_gov: "Grants.gov",
  sbir_gov: "SBIR.gov",
};

function InfoRow({ label, value }: { label: string; value: string | null | undefined }) {
  if (!value) return null;
  return (
    <div className="flex gap-4 py-2" style={{ borderBottom: "1px solid #1e1e2e" }}>
      <span className="text-xs text-[#8888a0] w-36 shrink-0">{label}</span>
      <span className="text-sm">{value}</span>
    </div>
  );
}

export default function OpportunityPage() {
  const { id } = useParams();
  const [opp, setOpp] = useState<Opportunity | null>(null);

  useEffect(() => {
    if (!id) return;
    fetch(`${API}/api/opportunities/${id}`)
      .then((r) => r.json())
      .then(setOpp)
      .catch(console.error);
  }, [id]);

  if (!opp) {
    return (
      <div className="text-center py-20">
        <div className="animate-spin w-8 h-8 border-2 border-[#4f8fff] border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-[#8888a0]">Loading opportunity...</p>
      </div>
    );
  }

  const scorePct = Math.round(opp.match_score * 100);
  const scoreColor = scorePct >= 70 ? "#22c55e" : scorePct >= 40 ? "#f59e0b" : "#8888a0";

  return (
    <div className="max-w-3xl mx-auto">
      <Link href={`/run/${opp.run_id}`} className="text-sm text-[#4f8fff] hover:underline mb-4 inline-block">
        &larr; Back to results
      </Link>

      {/* Header */}
      <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6 mb-6">
        <div className="flex items-start justify-between gap-4 mb-4">
          <h1 className="text-xl font-bold leading-snug">{opp.title}</h1>
          <span
            className="text-sm font-bold px-3 py-1 rounded-full shrink-0"
            style={{ background: `${scoreColor}15`, color: scoreColor, border: `1px solid ${scoreColor}33` }}
          >
            {scorePct}% match
          </span>
        </div>

        <InfoRow label="Source" value={SOURCE_NAMES[opp.source_id] || opp.source_id} />
        <InfoRow label="Issuing Organization" value={opp.issuing_organization} />
        <InfoRow label="Deadline" value={opp.deadline} />
        <InfoRow label="Budget" value={opp.budget} />
        <InfoRow label="Location" value={opp.location} />
        <InfoRow label="Match Reason" value={opp.match_reason} />

        <div className="flex gap-3 mt-4">
          {opp.url && (
            <a
              href={opp.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-block px-4 py-2 rounded-lg text-sm font-semibold text-white hover:opacity-90 transition-opacity"
              style={{ background: "linear-gradient(135deg, #22d3ee, #4f8fff)" }}
            >
              View on {SOURCE_NAMES[opp.source_id] || "Source"} &rarr;
            </a>
          )}
          <Link
            href={`/run/${opp.run_id}`}
            className="inline-block px-4 py-2 rounded-lg text-sm font-medium border border-[#1e1e2e] text-[#8888a0] hover:text-[#e0e0e8] hover:border-[#4f8fff33] transition-colors"
          >
            All Results
          </Link>
        </div>
      </div>

      {/* Summary */}
      {opp.summary && (
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6 mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-3">Summary</h2>
          <p className="text-sm leading-relaxed text-[#c8c8d4]">{opp.summary}</p>
        </div>
      )}

      {/* Eligibility */}
      {opp.eligibility && (
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6 mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-3">Eligibility</h2>
          <p className="text-sm leading-relaxed text-[#c8c8d4]">{opp.eligibility}</p>
        </div>
      )}

      {/* Required Documents */}
      {opp.required_documents && opp.required_documents.length > 0 && (
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6 mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-3">Required Documents</h2>
          <ul className="space-y-1">
            {opp.required_documents.map((doc, i) => (
              <li key={i} className="text-sm text-[#c8c8d4] flex gap-2">
                <span className="text-[#4f8fff]">•</span> {doc}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Blockers */}
      {opp.blockers && opp.blockers.length > 0 && (
        <div className="rounded-xl border border-[rgba(239,68,68,0.2)] bg-[rgba(239,68,68,0.03)] p-6 mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#ef4444] mb-3">Potential Blockers</h2>
          <ul className="space-y-1">
            {opp.blockers.map((b, i) => (
              <li key={i} className="text-sm text-[#c8c8d4] flex gap-2">
                <span className="text-[#ef4444]">!</span> {b}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Recommendation */}
      {opp.recommended_action && (
        <div className="rounded-xl border border-[rgba(34,197,94,0.2)] bg-[rgba(34,197,94,0.03)] p-6 mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#22c55e] mb-3">Recommended Action</h2>
          <p className="text-sm leading-relaxed text-[#c8c8d4]">{opp.recommended_action}</p>
        </div>
      )}
    </div>
  );
}
