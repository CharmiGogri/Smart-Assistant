"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { useRouter } from "next/navigation";
import { KeyRound, Save, Trash2, CheckCircle } from "lucide-react";
import api from "@/lib/api";

export default function ConfigurationPage() {
  const { user } = useAuth();
  const router = useRouter();

  const [keyStatus, setKeyStatus] = useState<{
    is_set: boolean;
    preview: string | null;
    updated_at: string | null;
  } | null>(null);
  const [newKey, setNewKey] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (user && user.role !== "superadmin") router.replace("/dashboard");
  }, [user, router]);

  const fetchStatus = async () => {
    try {
      const r = await api.get("/api/config/groq-key");
      setKeyStatus(r.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchStatus(); }, []);

  const handleSave = async () => {
    if (!newKey.trim()) return;
    setSaving(true);
    try {
      await api.put("/api/config/groq-key", { value: newKey.trim() });
      setNewKey("");
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
      await fetchStatus();
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm("Remove the stored Groq API key? The bot will fall back to the environment variable.")) return;
    await api.delete("/api/config/groq-key");
    await fetchStatus();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600" />
      </div>
    );
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-800 mb-1">Configuration</h1>
      <p className="text-sm text-gray-500 mb-6">
        API keys stored here take priority over environment variables.
      </p>

      <div className="bg-white rounded-xl border border-gray-200 p-6">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2 bg-orange-50 rounded-lg">
            <KeyRound size={20} className="text-orange-500" />
          </div>
          <div>
            <h2 className="font-semibold text-gray-800">Groq API Key</h2>
            <p className="text-xs text-gray-400">Used for transcription (Whisper) and summarization (Llama 3.3)</p>
          </div>
        </div>

        {keyStatus?.is_set && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle size={16} className="text-green-600" />
              <div>
                <p className="text-sm font-medium text-green-800">Key is configured</p>
                <p className="text-xs text-green-600 font-mono mt-0.5">{keyStatus.preview}</p>
                {keyStatus.updated_at && (
                  <p className="text-xs text-gray-400 mt-0.5">
                    Updated {new Date(keyStatus.updated_at).toLocaleDateString("en", {
                      day: "numeric", month: "short", year: "numeric"
                    })}
                  </p>
                )}
              </div>
            </div>
            <button
              onClick={handleDelete}
              className="text-gray-400 hover:text-red-500 transition-colors ml-4"
              title="Remove key"
            >
              <Trash2 size={16} />
            </button>
          </div>
        )}

        {!keyStatus?.is_set && (
          <div className="mb-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg text-sm text-yellow-700">
            No key stored — bot uses the <code className="bg-yellow-100 px-1 rounded text-xs">GROQ_API_KEY</code> environment variable as fallback.
          </div>
        )}

        <label className="block text-sm font-medium text-gray-700 mb-1.5">
          {keyStatus?.is_set ? "Replace with new key" : "Enter Groq API key"}
        </label>
        <div className="flex gap-2">
          <input
            type="password"
            className="flex-1 border border-gray-200 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-green-400"
            placeholder="gsk_..."
            value={newKey}
            onChange={(e) => setNewKey(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSave()}
          />
          <button
            onClick={handleSave}
            disabled={saving || !newKey.trim()}
            className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50 transition-colors"
          >
            <Save size={14} />
            {saving ? "Saving..." : "Save"}
          </button>
        </div>
        {saved && (
          <p className="text-sm text-green-600 mt-2 flex items-center gap-1">
            <CheckCircle size={14} /> Key saved successfully
          </p>
        )}
        <p className="text-xs text-gray-400 mt-3">
          Get your key at <span className="font-medium">console.groq.com</span> → API Keys
        </p>
      </div>
    </div>
  );
}
