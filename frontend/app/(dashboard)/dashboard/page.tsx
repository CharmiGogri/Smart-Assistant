"use client";
import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { FileText, CheckCircle, XCircle, Clock, Users } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

interface Stats {
  total: number;
  done: number;
  failed: number;
  pending: number;
  total_users: number;
  recent_activity: { date: string; count: number }[];
}

function StatCard({
  label, value, icon: Icon, color,
}: {
  label: string; value: number; icon: any; color: string;
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 flex items-center gap-4">
      <div className={`p-3 rounded-lg ${color}`}>
        <Icon size={20} className="text-white" />
      </div>
      <div>
        <p className="text-2xl font-bold text-gray-800">{value}</p>
        <p className="text-sm text-gray-500">{label}</p>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    api.get("/api/stats").then((r) => setStats(r.data)).finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600" />
      </div>
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-800 mb-1">Dashboard</h1>
      <p className="text-gray-500 text-sm mb-6">
        Welcome back, {user?.name}
      </p>

      <div className={`grid gap-4 mb-8 ${user?.role === "superadmin" ? "grid-cols-2 md:grid-cols-5" : "grid-cols-2 md:grid-cols-4"}`}>
        <StatCard label="Total" value={stats?.total ?? 0} icon={FileText} color="bg-blue-500" />
        <StatCard label="Completed" value={stats?.done ?? 0} icon={CheckCircle} color="bg-green-500" />
        <StatCard label="Failed" value={stats?.failed ?? 0} icon={XCircle} color="bg-red-500" />
        <StatCard label="Pending" value={stats?.pending ?? 0} icon={Clock} color="bg-yellow-500" />
        {user?.role === "superadmin" && (
          <StatCard label="Team Members" value={stats?.total_users ?? 0} icon={Users} color="bg-purple-500" />
        )}
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-5">
        <h2 className="text-base font-semibold text-gray-700 mb-4">Transcriptions — Last 7 Days</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={stats?.recent_activity ?? []}>
            <XAxis
              dataKey="date"
              tickFormatter={(v) => new Date(v).toLocaleDateString("en", { month: "short", day: "numeric" })}
              tick={{ fontSize: 12 }}
            />
            <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
            <Tooltip
              labelFormatter={(v) => new Date(v).toLocaleDateString("en", { weekday: "short", month: "short", day: "numeric" })}
            />
            <Bar dataKey="count" fill="#16a34a" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
