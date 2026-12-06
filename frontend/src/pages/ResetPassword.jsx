import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useState } from "react";
import API from "../services/api";
import PasswordInput from "../components/PasswordInput";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setMessage("");
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const response = await API.post("/auth/reset-password", { token: params.get("token") || "", password });
      setMessage(response.data.message);
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      setError(err.response?.data?.detail || "This reset link is invalid or expired.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-neutral-50 text-black flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-8"><Link to="/" className="text-2xl font-semibold tracking-tight">SmartHire</Link><h1 className="mt-8 text-3xl font-semibold tracking-tight">Create a new password</h1></div>
        <div className="bg-white border border-neutral-200 rounded-3xl p-7 sm:p-8 shadow-sm">
          {message && <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-700">{message}</div>}
          {error && <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">{error}</div>}
          <form onSubmit={submit} className="space-y-4">
            <PasswordInput id="password" label="New password" value={password} onChange={(event) => setPassword(event.target.value)} />
            <PasswordInput id="confirm-reset-password" label="Confirm new password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} />
            <button type="submit" disabled={loading || !params.get("token")} className="w-full rounded-xl bg-black py-3 text-sm font-medium text-white hover:bg-neutral-800 disabled:opacity-50">{loading ? "Updating password..." : "Update password"}</button>
          </form>
          <p className="mt-6 text-center text-sm text-neutral-500"><Link to="/login" className="font-medium text-black hover:underline">Back to sign in</Link></p>
        </div>
      </div>
    </main>
  );
}
