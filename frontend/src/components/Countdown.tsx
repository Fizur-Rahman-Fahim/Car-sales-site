import { useEffect, useState } from "react";

function getRemaining(target: string, now: number): number {
  return Math.max(0, Math.floor((new Date(target).getTime() - now) / 1000));
}

function formatRemaining(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  return [hours, minutes, rest].map((value) => String(value).padStart(2, "0")).join(":");
}

export function Countdown({ expiresAt }: { expiresAt: string }) {
  const [now, setNow] = useState(() => Date.now());
  const remaining = getRemaining(expiresAt, now);

  useEffect(() => {
    const interval = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(interval);
  }, []);

  return (
    <span
      aria-label={remaining > 0 ? `Time remaining ${formatRemaining(remaining)}` : "Payment window expired"}
      className={remaining > 0 ? "font-mono font-bold text-blue-800" : "font-semibold text-red-700"}
      role="timer"
    >
      {remaining > 0 ? formatRemaining(remaining) : "Expired"}
    </span>
  );
}
