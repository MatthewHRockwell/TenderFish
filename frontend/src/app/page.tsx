"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const SAMPLE_PROFILE = {
  company_name: "Rockwell Intelligence LLC",
  capabilities: "Artificial intelligence, delta-state computing, embedded systems, FPGA development, formal verification, cybersecurity research",
  keywords: ["cybersecurity", "artificial intelligence"],
  sectors: ["Defense"],
  geography: "United States",
  certifications: "",
  opportunity_types: ["SBIR", "STTR", "Contract", "Grant"],
  exclusions: "Construction, janitorial, food services",
};

const SOURCES = [
  { id: "sam_gov", name: "SAM.gov", desc: "Federal contract opportunities" },
  { id: "grants_gov", name: "Grants.gov", desc: "Federal grants" },
  { id: "sbir_gov", name: "SBIR.gov", desc: "SBIR/STTR solicitations" },
];

export default function Home() {
  const router = useRouter();
  const [form, setForm] = useState(SAMPLE_PROFILE);
  const [selectedSources, setSelectedSources] = useState(["sam_gov", "grants_gov"]);
  const [loading, setLoading] = useState(false);

  function update(field: string, value: string | string[]) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  function toggleSource(id: string) {
    setSelectedSources((prev) =>
      prev.includes(id) ? prev.filter((s) => s !== id) : [...prev, id]
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);

    try {
      const res = await fetch(`${API}/api/runs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          selected_sources: selectedSources,
        }),
      });
      const run = await res.json();
      router.push(`/run/${run.id}`);
    } catch (err) {
      console.error("Failed to create run:", err);
      setLoading(false);
    }
  }

  const inputClass =
    "w-full px-4 py-2.5 rounded-lg text-sm bg-[#0a0a0f] border border-[#1e1e2e] text-[#e0e0e8] outline-none focus:ring-2 focus:ring-[#4f8fff] placeholder-[#555]";

  return (
    <div>
      {/* Hero */}
      <div className="text-center mb-10">
        <h1 className="text-3xl font-bold tracking-tight mb-3">
          Find Your Next Opportunity
        </h1>
        <p className="text-[#8888a0] max-w-lg mx-auto">
          TenderFish uses AI web agents to search live government procurement portals and returns ranked, actionable results in minutes.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6 max-w-3xl mx-auto">
        {/* Company Profile */}
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-4">Company Profile</h2>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1.5">Company Name</label>
              <input
                required
                className={inputClass}
                value={form.company_name}
                onChange={(e) => update("company_name", e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Geography</label>
              <input
                className={inputClass}
                value={form.geography}
                onChange={(e) => update("geography", e.target.value)}
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs font-medium mb-1.5">Capabilities</label>
              <textarea
                className={inputClass + " resize-y"}
                rows={2}
                value={form.capabilities}
                onChange={(e) => update("capabilities", e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Search Criteria */}
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-4">Search Criteria</h2>
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1.5">Keywords (comma-separated)</label>
              <input
                className={inputClass}
                value={form.keywords.join(", ")}
                onChange={(e) => update("keywords", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Target Sectors (comma-separated)</label>
              <input
                className={inputClass}
                value={form.sectors.join(", ")}
                onChange={(e) => update("sectors", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Opportunity Types (comma-separated)</label>
              <input
                className={inputClass}
                value={form.opportunity_types.join(", ")}
                onChange={(e) => update("opportunity_types", e.target.value.split(",").map((s) => s.trim()).filter(Boolean))}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1.5">Exclusions</label>
              <input
                className={inputClass}
                value={form.exclusions}
                onChange={(e) => update("exclusions", e.target.value)}
              />
            </div>
          </div>
        </div>

        {/* Source Selection */}
        <div className="rounded-xl border border-[#1e1e2e] bg-[#12121a] p-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-[#8888a0] mb-4">Target Sources</h2>
          <div className="grid md:grid-cols-3 gap-3">
            {SOURCES.map((src) => (
              <button
                key={src.id}
                type="button"
                onClick={() => toggleSource(src.id)}
                className={`rounded-lg border p-4 text-left transition-all ${
                  selectedSources.includes(src.id)
                    ? "border-[#4f8fff] bg-[rgba(79,143,255,0.08)]"
                    : "border-[#1e1e2e] bg-[#0a0a0f]"
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className={`w-3 h-3 rounded-full border-2 ${
                      selectedSources.includes(src.id)
                        ? "bg-[#4f8fff] border-[#4f8fff]"
                        : "border-[#555]"
                    }`}
                  />
                  <span className="font-semibold text-sm">{src.name}</span>
                </div>
                <span className="text-xs text-[#8888a0]">{src.desc}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Submit */}
        <button
          type="submit"
          disabled={loading || selectedSources.length === 0}
          className="w-full py-3.5 rounded-xl text-sm font-bold transition-all disabled:opacity-50"
          style={{ background: "linear-gradient(135deg, #22d3ee, #4f8fff)", color: "#fff" }}
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
              Launching Agents...
            </span>
          ) : (
            `Search ${selectedSources.length} Source${selectedSources.length !== 1 ? "s" : ""}`
          )}
        </button>
      </form>

      <p className="text-center text-xs text-[#555] mt-8">
        Powered by <span className="text-[#22d3ee]">TinyFish</span> web agents | Built for the TinyFish Hackathon
      </p>
    </div>
  );
}
