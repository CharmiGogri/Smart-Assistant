"use client";
import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import api from "@/lib/api";

declare global {
  interface Window {
    google: any;
  }
}

export default function LoginPage() {
  const { login, user } = useAuth();
  const router = useRouter();
  const btnRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (user) router.replace("/dashboard");
  }, [user, router]);

  useEffect(() => {
    const clientId = process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID;
    if (!clientId) return;

    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => {
      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: async (response: any) => {
          try {
            const { data } = await api.post("/api/auth/google", {
              id_token: response.credential,
            });
            login(data.token, data.user);
            router.replace("/dashboard");
          } catch {
            alert("Login failed. Make sure your account is registered.");
          }
        },
      });
      if (btnRef.current) {
        window.google.accounts.id.renderButton(btnRef.current, {
          theme: "outline",
          size: "large",
          width: 280,
        });
      }
    };
    document.body.appendChild(script);
  }, []);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-green-50 to-teal-100">
      <div className="bg-white rounded-2xl shadow-xl p-10 w-full max-w-sm text-center">
        <div className="text-4xl mb-3">🥗</div>
        <h1 className="text-2xl font-bold text-gray-800 mb-1">Nutrition Assistant</h1>
        <p className="text-gray-500 text-sm mb-8">Admin Panel — Sign in to continue</p>
        <div ref={btnRef} className="flex justify-center" />
        <p className="text-xs text-gray-400 mt-6">
          Access restricted to registered team members only.
        </p>
      </div>
    </div>
  );
}
