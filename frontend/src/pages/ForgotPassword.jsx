import { Link } from "react-router-dom";
import { useState } from "react";
import API from "../services/api";

export default function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    setError("");
    try {
      const response = await API.post("/auth/forgot-password", { email: email.trim().toLowerCase() });
      setMessage(response.data.message);
    } catch (err) {
      setError(err.response?.data?.detail || "We could not process the request right now.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-neutral-50 text-black flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="text-2xl font-semibold tracking-tight">SmartHire</Link>
          <h1 className="mt-8 text-3xl font-semibold tracking-tight">Forgot password?</h1>
          <p className="mt-3 text-sm text-neutral-500">Enter your email and we’ll send a secure reset link.</p>
        </div>
        <div className="bg-white border border-neutral-200 rounded-3xl p-7 sm:p-8 shadow-sm">
          {message && <div className="mb-5 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-700">{message}</div>}
          {error && <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">{error}</div>}
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label htmlFor="reset-email" className="block text-sm font-medium mb-1.5">Email address</label>
              <input id="reset-email" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="you@example.com" className="w-full border border-neutral-300 rounded-xl px-4 py-2.5 text-sm outline-none focus:border-black focus:ring-1 focus:ring-black" />
            </div>
            <button type="submit" disabled={loading} className="w-full rounded-xl bg-black py-3 text-sm font-medium text-white hover:bg-neutral-800 disabled:opacity-50">
              {loading ? "Sending reset link..." : "Send reset link"}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-neutral-500"><Link to="/login" className="font-medium text-black hover:underline">← Back to sign in</Link></p>
        </div>
      </div>
    </main>
  );
}
