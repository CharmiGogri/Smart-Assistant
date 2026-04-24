"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { format } from "date-fns";
import { ArrowLeft, Copy, Check } from "lucide-react";
import api from "@/lib/api";

export default function TranscriptionDetailPage() {
  const { id } = useParams();
  const router = useRouter();
  const [record, setRecord] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState<"summary" | "transcript" | null>(null);

  useEffect(() => {
    api.get(`/api/transcriptions/${id}`)
      .then((r) => setRecord(r.data))
      .finally(() => setLoading(false));
  }, [id]);

  const copyText = async (text: string, type: "summary" | "transcript") => {
    await navigator.clipboard.writeText(text);
    setCopied(type);
    setTimeout(() => setCopied(null), 2000);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600" />
      </div>
    );
  }

  if (!record) return <div className="text-gray-500">Record not found.</div>;

  return (
    <div className="max-w-4xl">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 mb-5"
      >
        <ArrowLeft size={16} /> Back
      </button>

      <div className="bg-white rounded-xl border border-gray-200 p-6 mb-4">
        <div className="flex items-start justify-between mb-4">
          <div>
            <h1 className="text-lg font-semibold text-gray-800">{record.file_name}</h1>
            <p className="text-sm text-gray-500 mt-1">
              @{record.telegram_username || record.telegram_user_id} ·{" "}
              {format(new Date(record.created_at), "dd MMM yyyy, HH:mm")} ·{" "}
              {record.duration_seconds
                ? `${Math.floor(record.duration_seconds / 60)}m ${record.duration_seconds % 60}s`
                : "Unknown duration"}
            </p>
          </div>
          <span className={`px-2 py-1 rounded-full text-xs font-medium ${
            record.status === "done" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
          }`}>
            {record.status}
          </span>
        </div>

        {record.error_message && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700 mb-4">
            Error: {record.error_message}
          </div>
        )}
      </div>

      {record.summary && (
        <div className="bg-white rounded-xl border border-gray-200 p-6 mb-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-gray-700">Summary</h2>
            <button
              onClick={() => copyText(record.summary, "summary")}
              className="flex items-center gap-1.5 text-xs text-gray-400 hover:text-gray-600"
            >
              {copied === "summary" ? <Check size={14} className="text-green-500" /> : <Copy size={14} />}
              {copied === "summary" ? "Copied" : "Copy"}
            </button>
          </div>
          <div className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">
            {record.summary}
          </div>
        </div>
      )}

      {record.transcript && (
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-gray-700">Full Transcript</h2>
            <button
              onClick={() => copyText(record.transcript, "transcript")}
              className="flex items-center gap-1.5 text-xs text-gray-400 hover:text-gray-600"
            >
              {copied === "transcript" ? <Check size={14} className="text-green-500" /> : <Copy size={14} />}
              {copied === "transcript" ? "Copied" : "Copy"}
            </button>
          </div>
          <div className="text-sm text-gray-600 whitespace-pre-wrap leading-relaxed font-mono bg-gray-50 rounded-lg p-4">
            {record.transcript}
          </div>
        </div>
      )}
    </div>
  );
}
