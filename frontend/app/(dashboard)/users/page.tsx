"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { useRouter } from "next/navigation";
import { format } from "date-fns";
import { Shield, Trash2 } from "lucide-react";
import api from "@/lib/api";

export default function UsersPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [users, setUsers] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user && user.role !== "superadmin") router.replace("/dashboard");
  }, [user]);

  const fetchUsers = () => {
    api.get("/api/users").then((r) => setUsers(r.data)).finally(() => setLoading(false));
  };

  useEffect(() => { fetchUsers(); }, []);

  const toggleRole = async (userId: string, currentRole: string) => {
    const newRole = currentRole === "superadmin" ? "admin" : "superadmin";
    if (!confirm(`Change role to ${newRole}?`)) return;
    await api.put(`/api/users/${userId}/role`, { role: newRole });
    fetchUsers();
  };

  const deleteUser = async (userId: string) => {
    if (!confirm("Remove this user? They will no longer be able to log in.")) return;
    await api.delete(`/api/users/${userId}`);
    fetchUsers();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-green-600" />
      </div>
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-gray-800 mb-1">Team Members</h1>
      <p className="text-sm text-gray-500 mb-6">
        Users who sign in with Google are added as Admins automatically. Promote to Superadmin as needed.
      </p>

      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">User</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Role</th>
              <th className="text-left px-4 py-3 text-gray-500 font-medium">Joined</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className="border-b border-gray-100 last:border-0">
                <td className="px-4 py-3">
                  <div className="flex items-center gap-3">
                    {u.avatar_url ? (
                      <img src={u.avatar_url} alt="" className="w-8 h-8 rounded-full" />
                    ) : (
                      <div className="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center text-green-700 font-bold text-sm">
                        {u.name?.[0]?.toUpperCase()}
                      </div>
                    )}
                    <div>
                      <p className="font-medium text-gray-800">{u.name}</p>
                      <p className="text-xs text-gray-400">{u.email}</p>
                    </div>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                    u.role === "superadmin"
                      ? "bg-purple-100 text-purple-700"
                      : "bg-gray-100 text-gray-600"
                  }`}>
                    {u.role}
                  </span>
                </td>
                <td className="px-4 py-3 text-gray-500">
                  {format(new Date(u.created_at), "dd MMM yyyy")}
                </td>
                <td className="px-4 py-3">
                  {u.id !== user?.id && (
                    <div className="flex items-center gap-3 justify-end">
                      <button
                        onClick={() => toggleRole(u.id, u.role)}
                        className="flex items-center gap-1 text-xs text-gray-400 hover:text-purple-600 transition-colors"
                        title={u.role === "superadmin" ? "Demote to Admin" : "Promote to Superadmin"}
                      >
                        <Shield size={14} />
                        {u.role === "superadmin" ? "Demote" : "Promote"}
                      </button>
                      <button
                        onClick={() => deleteUser(u.id)}
                        className="text-gray-400 hover:text-red-500 transition-colors"
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
