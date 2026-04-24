"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { useRouter } from "next/navigation";
import { Save, RotateCcw } from "lucide-react";
import api from "@/lib/api";

const DEFAULT_FORMAT = `You are a clinical nutritionist assistant.
Summarize the following consultation transcript using this exact format:

**Client:** [name if mentioned, otherwise Unknown]
**Date:** {date}
**Duration:** {duration}

**Chief Complaint**
[What the client came in for]

**Dietary Assessment**
[Current eating habits, deficiencies, patterns discussed]

**Recommendations**
[Specific advice given by the nutritionist]

**Follow-up**
[Next steps or follow-up plan]

Keep it professional, concise, and clinically relevant.`;

export default function SettingsPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [value, setValue] = useState("");
  const [savedValue, setSavedValue] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (user && user.role !== "superadmin") router.replace("/dashboard");
  }, [user]);

  useEffect(() => {
    api.get("/api/settings/summary-format").then((r) => {
      const v = r.data.value || DEFAULT_FORMAT;
      setValue(v);
      setSavedValue(v);
    }).finally(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put("/api/settings/summary-format", { value });
      setSavedValue(value);
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } finally {
      setSaving(false);
    }
  };

  const handleReset = () => {
    if (confirm("Reset to default format?")) setValue(DEFAULT_FORMAT);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600" />
      </div>
    );
  }

  const isDirty = value !== savedValue;

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-bold text-gray-800 mb-1">Summary Format</h1>
      <p className="text-sm text-gray-500 mb-6">
        This prompt template is sent to the AI when generating summaries.
        Use <code className="bg-gray-100 px-1 rounded text-xs">{"{date}"}</code> and{" "}
        <code className="bg-gray-100 px-1 rounded text-xs">{"{duration}"}</code> as placeholders.
      </p>

      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <textarea
          className="w-full h-96 text-sm font-mono text-gray-700 border border-gray-200 rounded-lg p-4 focus:outline-none focus:ring-2 focus:ring-green-400 resize-y"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          spellCheck={false}
        />

        <div className="flex items-center justify-between mt-4">
          <button
            onClick={handleReset}
            className="flex items-center gap-2 text-sm text-gray-400 hover:text-gray-600"
          >
            <RotateCcw size={14} />
            Reset to default
          </button>
          <div className="flex items-center gap-3">
            {saved && <span className="text-sm text-green-600">Saved!</span>}
            <button
              onClick={handleSave}
              disabled={saving || !isDirty}
              className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50 transition-colors"
            >
              <Save size={14} />
              {saving ? "Saving..." : "Save changes"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
