"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Run {
  id: string;
  company_name: string;
  status: string;
  total_sources: number;
  completed_sources: number;
  total_opportunities: number;
  error_summary: string | null;
  source_statuses: Record<string, string>;
  streaming_urls: Record<string, string>;
}

interface Opportunity {
  id: string;
  source_id: string;
  title: string;
  url: string;
  issuing_organization: string;
  deadline: string | null;
  budget: string | null;
  summary: string;
  match_score: number;
  match_reason: string;
  blockers: string[];
  recommended_action: string;
}

interface BriefItem {
  title: string;
  source: string;
  match: string;
  verdict: string;
  reason: string;
  deadline: string;
  blockers: string[];
  action: string;
}

interface Brief {
  company: string;
  total_opportunities: number;
  sources_searched: number;
  top_opportunities: BriefItem[];
}

const SOURCE_NAMES: Record<string, string> = {
  sam_gov: "SAM.gov",
  grants_gov: "Grants.gov",
  sbir_gov: "SBIR.gov",
};

const SOURCE_DESCRIPTIONS: Record<string, string> = {
  sam_gov: "Navigating SAM.gov contract listings...",
  grants_gov: "Searching Grants.gov federal grants...",
  sbir_gov: "Scanning SBIR/STTR solicitations...",
};

const STATUS_COLORS: Record<string, string> = {
  pending: "#8888a0",
  running: "#f59e0b",
  completed: "#22c55e",
  failed: "#ef4444",
};

const VERDICT_STYLES: Record<string, { bg: string; text: string; border: string }> = {
  PURSUE: { bg: "rgba(34,197,94,0.08)", text: "#22c55e", border: "rgba(34,197,94,0.25)" },
  REVIEW: { bg: "rgba(245,158,11,0.08)", text: "#f59e0b", border: "rgba(245,158,11,0.25)" },
  SKIP: { bg: "rgba(136,136,160,0.08)", text: "#8888a0", border: "rgba(136,136,160,0.25)" },
};

function ScoreBadge({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color = pct >= 70 ? "#22c55e" : pct >= 40 ? "#f59e0b" : "#8888a0";
  return (
    <span
      className="text-xs font-bold px-2 py-0.5 rounded-full shrink-0"
      style={{ background: `${color}15`, color, border: `1px solid ${color}33` }}
    >
      {pct}%
    </span>
  );
}

function ElapsedTimer() {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const interval = setInterval(() => setElapsed((e) => e + 1), 1000);
    return () => clearInterval(interval);
  }, []);
  const min = Math.floor(elapsed / 60);
  const sec = elapsed % 60;
  return (
    <span className="font-mono text-xs text-[#555]">
      {min}:{sec.toString().padStart(2, "0")}
    </span>
  );
}

export default function RunPage() {
  const { id } = useParams();
  const [run, setRun] = useState<Run | null>(null);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [polling, setPolling] = useState(true);

  useEffect(() => {
    if (!id || !polling) return;
    let active = true;

    async function poll() {
      try {
        const res = await fetch(`${API}/api/runs/${id}`);
        const data = await res.json();
        if (active) {
          setRun(data);
          if (data.status === "completed" || data.status === "failed") {
            setPolling(false);
            const [oppRes, briefRes] = await Promise.all([
              fetch(`${API}/api/runs/${id}/opportunities`),
              fetch(`${API}/api/runs/${id}/brief`),
            ]);
            const opps = await oppRes.json();
            setOpportunities(opps);
            try {
              const b = await briefRes.json();
              setBrief(b);
            } catch { /* brief is optional */ }
          }
        }
      } catch {
        // retry silently
      }
    }

    poll();
    const interval = setInterval(poll, 2000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [id, polling]);

  if (!run) {
    return (
      <div className="text-center py-20">
        <div className="animate-spin w-8 h-8 border-2 border-[#4f8fff] border-t-transparent rounded-full mx-auto mb-4" />
        <p className="text-[#8888a0]">Loading run...</p>
      </div>
    );
  }

  const isRunning = run.status === "running" || run.status === "pending";
  const pursueCount = opportunities.filter((o) => o.match_score >= 0.5).length;

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold mb-1">
            {isRunning ? "Searching..." : `${run.total_opportunities} Opportunities Found`}
          </h1>
          <p className="text-sm text-[#8888a0]">
            {run.company_name}
            {!isRunning && pursueCount > 0 && (
              <span className="text-[#22c55e] ml-2 font-medium">{pursueCount} recommended to pursue</span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-3">
          {isRunning && <ElapsedTimer />}
          <span
            className="text-xs font-bold px-3 py-1.5 rounded-full uppercase tracking-wider"
            style={{
              color: STATUS_COLORS[run.status] || "#8888a0",
              background: `${STATUS_COLORS[run.status] || "#8888a0"}15`,
              border: `1px solid ${STATUS_COLORS[run.status] || "#8888a0"}33`,
            }}
          >
            {run.status}
          </span>
        </div>
      </div>

      {/* Source Progress */}
      <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6 mb-8">
        <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-4">Source Progress</h2>
        <div className="space-y-3">
          {Object.entries(run.source_statuses || {}).map(([sourceId, status]) => {
            const statusStr = String(status);
            const isActive = statusStr === "running" || statusStr.startsWith("running |");
            const isDone = statusStr.startsWith("completed");
            const isFailed = statusStr.startsWith("failed");
            const streamUrl = run.streaming_urls?.[sourceId];
            // Extract progress message from "running | Doing something..."
            const progressMsg = statusStr.startsWith("running | ")
              ? statusStr.slice(10)
              : isActive ? SOURCE_DESCRIPTIONS[sourceId] || "Working..." : statusStr;

            return (
              <div key={sourceId}>
                <div className="flex items-center gap-3">
                  <div className="w-2.5 h-2.5 rounded-full shrink-0" style={{
                    background: isDone ? "#22c55e" : isFailed ? "#ef4444" : isActive ? "#f59e0b" : "#555",
                    boxShadow: isActive ? "0 0 8px #f59e0b" : "none",
                  }} />
                  <span className="font-medium text-sm w-24">{SOURCE_NAMES[sourceId] || sourceId}</span>
                  <span className="text-xs text-[#8888a0] flex-1 truncate">
                    {isActive ? progressMsg : statusStr}
                  </span>
                  {isActive && (
                    <div className="animate-spin w-4 h-4 border-2 border-[#f59e0b] border-t-transparent rounded-full" />
                  )}
                  {isDone && <span className="text-xs text-[#22c55e]">Done</span>}
                </div>
                {isActive && streamUrl && (
                  <div className="ml-[22px] mt-1">
                    <a
                      href={streamUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[10px] font-medium px-2 py-0.5 rounded border border-[rgba(34,211,238,0.25)] text-[#22d3ee] bg-[rgba(34,211,238,0.05)] hover:bg-[rgba(34,211,238,0.1)] transition-colors"
                    >
                      Watch Live &rarr;
                    </a>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Error Summary */}
      {run.error_summary && (
        <div className="rounded-xl border border-[rgba(239,68,68,0.2)] bg-[rgba(239,68,68,0.05)] p-4 mb-8">
          <p className="text-sm text-[#ef4444]">{run.error_summary}</p>
        </div>
      )}

      {/* Action Brief */}
      {brief && brief.top_opportunities.length > 0 && (
        <div className="rounded-xl border border-[rgba(79,143,255,0.2)] bg-[rgba(79,143,255,0.03)] p-6 mb-8">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#4f8fff] mb-4">Action Brief</h2>
          <div className="space-y-3">
            {brief.top_opportunities.map((item, i) => {
              const style = VERDICT_STYLES[item.verdict] || VERDICT_STYLES.SKIP;
              return (
                <div key={i} className="flex items-start gap-3 py-2" style={{ borderBottom: i < brief.top_opportunities.length - 1 ? "1px solid #1e1e2e" : "none" }}>
                  <span
                    className="text-[10px] font-black px-2 py-0.5 rounded shrink-0 mt-0.5"
                    style={{ background: style.bg, color: style.text, border: `1px solid ${style.border}` }}
                  >
                    {item.verdict}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium leading-snug truncate">{item.title}</p>
                    <p className="text-xs text-[#8888a0] mt-0.5">
                      {item.match} match | {SOURCE_NAMES[item.source] || item.source} | Due: {item.deadline}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Results */}
      {opportunities.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-bold">
              All Results <span className="text-[#8888a0] font-normal text-sm">sorted by relevance</span>
            </h2>
            <Link
              href="/"
              className="text-xs font-medium px-3 py-1.5 rounded-lg border border-[#1e1e2e] text-[#8888a0] hover:text-[#e0e0e8] hover:border-[#4f8fff33] transition-colors"
            >
              New Search
            </Link>
          </div>
          <div className="space-y-3">
            {opportunities.map((opp) => {
              const hasBl = opp.blockers && opp.blockers.length > 0;
              return (
                <Link
                  key={opp.id}
                  href={`/opportunity/${opp.id}`}
                  className="block rounded-xl border border-[#1e1e2e] bg-[#12121a] p-5 transition-colors hover:border-[#4f8fff33]"
                >
                  <div className="flex items-start justify-between gap-4 mb-2">
                    <h3 className="font-semibold text-sm leading-snug">{opp.title}</h3>
                    <ScoreBadge score={opp.match_score} />
                  </div>
                  <div className="flex flex-wrap gap-3 text-xs text-[#8888a0] mb-2">
                    <span>{SOURCE_NAMES[opp.source_id] || opp.source_id}</span>
                    {opp.issuing_organization && <span>| {opp.issuing_organization}</span>}
                    {opp.deadline && <span>| Due: {opp.deadline}</span>}
                    {opp.budget && <span>| {opp.budget}</span>}
                  </div>
                  {opp.summary && (
                    <p className="text-xs text-[#b0b0c0] line-clamp-2">{opp.summary}</p>
                  )}
                  <div className="flex items-center gap-3 mt-2">
                    {opp.match_reason && (
                      <span className="text-xs text-[#4f8fff]">{opp.match_reason}</span>
                    )}
                    {hasBl && (
                      <span className="text-[10px] text-[#ef4444] bg-[rgba(239,68,68,0.08)] px-1.5 py-0.5 rounded">
                        {opp.blockers.length} blocker{opp.blockers.length > 1 ? "s" : ""}
                      </span>
                    )}
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      )}

      {/* Empty state */}
      {!isRunning && opportunities.length === 0 && (
        <div className="text-center py-16">
          <p className="text-[#8888a0] mb-4">No opportunities found matching your criteria.</p>
          <Link href="/" className="text-[#4f8fff] text-sm hover:underline">
            Try a different search
          </Link>
        </div>
      )}

      {/* Loading state */}
      {isRunning && (
        <div className="text-center py-16">
          <div className="relative w-16 h-16 mx-auto mb-6">
            <div className="absolute inset-0 rounded-full border-2 border-[#1e1e2e]" />
            <div className="absolute inset-0 rounded-full border-2 border-t-[#4f8fff] border-r-[#22d3ee] border-b-transparent border-l-transparent animate-spin" />
          </div>
          <p className="text-[#e0e0e8] font-medium mb-1">TinyFish agents are searching live portals</p>
          <p className="text-xs text-[#555]">
            Web agents navigate real government sites in real-time. This typically takes 2-4 minutes.
          </p>
        </div>
      )}

      {/* Footer */}
      {!isRunning && opportunities.length > 0 && (
        <div className="text-center mt-12 mb-4">
          <p className="text-xs text-[#555]">
            Powered by <span className="text-[#22d3ee]">TinyFish</span> web agents
          </p>
        </div>
      )}
    </div>
  );
}
