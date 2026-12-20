import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import api from "../api";
import { isAccessTokenValid } from "../auth";
import "../styles/BugReport.css";

const DESCRIPTION_MAX = 2000;
const MAX_RECENT_ERRORS = 5;
const recentErrors = [];

function rememberError(message) {
  const text = String(message || "").trim().slice(0, 300);
  if (!text) return;
  recentErrors.push(text);
  if (recentErrors.length > MAX_RECENT_ERRORS) recentErrors.shift();
}

if (typeof window !== "undefined") {
  window.addEventListener("error", (event) => {
    rememberError(event.message || event.error?.message);
  });
  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    rememberError(reason?.message || reason);
  });
}

function BugIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M20 8h-2.81a5.985 5.985 0 0 0-1.82-1.96L17 4.41 15.59 3l-2.17 2.17a6.002 6.002 0 0 0-2.83 0L8.41 3 7 4.41l1.62 1.63C7.88 6.55 7.26 7.22 6.81 8H4v2h2.09c-.05.33-.09.66-.09 1v1H4v2h2v1c0 .34.04.67.09 1H4v2h2.81c1.04 1.79 2.97 3 5.19 3s4.15-1.21 5.19-3H20v-2h-2.09c.05-.33.09-.66.09-1v-1h2v-2h-2v-1c0-.34-.04-.67-.09-1H20V8zm-6 8h-4v-2h4v2zm0-4h-4v-2h4v2z"
      />
    </svg>
  );
}

function isPrintPage(pathname) {
  return pathname.endsWith("/flyer");
}

export default function BugReportButton() {
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [description, setDescription] = useState("");
  const [email, setEmail] = useState("");
  const [website, setWebsite] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [signedIn, setSignedIn] = useState(false);
  const textareaRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    setSignedIn(isAccessTokenValid());
    textareaRef.current?.focus();
    const onKey = (e) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  useEffect(() => {
    if (!success) return undefined;
    const timer = window.setTimeout(() => {
      setOpen(false);
      setSuccess("");
    }, 2500);
    return () => window.clearTimeout(timer);
  }, [success]);

  if (isPrintPage(pathname)) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const res = await api.post("/api/bug-report/", {
        description: description.trim(),
        email: signedIn ? "" : email.trim(),
        page_url: window.location.href.slice(0, 500),
        user_agent: navigator.userAgent.slice(0, 500),
        screen: `${window.innerWidth}x${window.innerHeight}`,
        recent_errors: [...recentErrors],
        website,
      });
      setSuccess(res.data?.detail || "Thanks — your bug report was sent.");
      setDescription("");
      setEmail("");
    } catch (err) {
      const status = err.response?.status;
      const data = err.response?.data;
      if (status === 429) {
        setError("You've sent several reports recently. Please try again later.");
      } else if (data && typeof data === "object") {
        const val = data.description || data.email || data.detail;
        setError(Array.isArray(val) ? val[0] : val || "Could not send the report.");
      } else {
        setError("Could not send the report. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bug-report">
      {open && (
        <div
          className="bug-report-panel"
          role="dialog"
          aria-modal="false"
          aria-labelledby="bug-report-title"
        >
          <div className="bug-report-header">
            <h2 id="bug-report-title">Report a bug</h2>
            <button
              type="button"
              className="bug-report-close"
              onClick={() => setOpen(false)}
              aria-label="Close bug report"
            >
              ×
            </button>
          </div>

          {success ? (
            <p className="bug-report-success" role="status">
              {success}
            </p>
          ) : (
            <form onSubmit={handleSubmit} className="bug-report-form">
              <label htmlFor="bug-report-description">What went wrong?</label>
              <textarea
                id="bug-report-description"
                ref={textareaRef}
                value={description}
                onChange={(e) => setDescription(e.target.value.slice(0, DESCRIPTION_MAX))}
                placeholder="What were you trying to do, and what happened instead?"
                rows={5}
                maxLength={DESCRIPTION_MAX}
                required
              />

              {!signedIn && (
                <>
                  <label htmlFor="bug-report-email">Your email (optional, so we can follow up)</label>
                  <input
                    id="bug-report-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    maxLength={254}
                    autoComplete="email"
                  />
                </>
              )}

              <input
                type="text"
                className="bug-report-honeypot"
                tabIndex={-1}
                autoComplete="off"
                aria-hidden="true"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
              />

              <p className="bug-report-note">
                We'll include this page's address and your browser details
                {signedIn ? ", plus your account name so we can reply." : "."}
              </p>

              {error && <p className="bug-report-error">{error}</p>}

              <button
                type="submit"
                className="bug-report-submit"
                disabled={submitting || !description.trim()}
              >
                {submitting ? "Sending..." : "Send bug report"}
              </button>
            </form>
          )}
        </div>
      )}

      <button
        type="button"
        className="bug-report-fab"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        aria-label="Report a bug"
        title="Report a bug"
      >
        <BugIcon />
        <span className="bug-report-fab-label">Bug report</span>
      </button>
    </div>
  );
}
