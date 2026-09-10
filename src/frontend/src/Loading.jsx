/**
 * Themed loading UI for MemberInsight.
 *
 * The signature piece is the "Signal" loader: a radar-like pulse that echoes
 * the engagement-scanning idea of the product (IEEE blue + emerald "live"
 * accent). Everything degrades gracefully under prefers-reduced-motion.
 */
import { useEffect, useState } from 'react';

/** Rotating status lines shown under the Signal loader. */
const SIGNAL_WORDS = [
  'Scanning engagement signals…',
  'Syncing member records…',
  'Crunching scores…',
  'Aligning events…',
  'Almost there…',
];

/** Round radar-style loader used for full-page and inline waits. */
export function SignalLoader({ size = 56, label = 'Loading' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3" role="status" aria-label={label}>
      <div className="mi-signal" style={{ width: size, height: size }}>
        <span className="mi-signal-ring" />
        <span className="mi-signal-ring mi-signal-ring-2" />
        <span className="mi-signal-dot" />
        <span className="mi-signal-sweep" />
      </div>
      <SignalLabel />
    </div>
  );
}

/** Full-page centered loader (detail pages, deep links). */
export function PageLoader({ label = 'Loading' }) {
  return (
    <div className="py-24 flex items-center justify-center">
      <SignalLoader size={72} label={label} />
    </div>
  );
}

/** Rotating caption; aria-hidden because the parent already labels itself. */
function SignalLabel() {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((v) => (v + 1) % SIGNAL_WORDS.length), 1400);
    return () => clearInterval(t);
  }, []);
  return (
    <p className="text-xs font-medium text-slate-400 animate-pulse" aria-hidden="true">
      {SIGNAL_WORDS[i]}
    </p>
  );
}

/** Three little dots for buttons / small inline spots. */
export function LoadingDots({ className = '' }) {
  return (
    <span className={`mi-dots ${className}`} aria-hidden="true">
      <span /><span /><span />
    </span>
  );
}

/** Shimmer block; compose card skeletons from these. */
export function Skeleton({ className = '' }) {
  return <div className={`mi-skeleton rounded-xl ${className}`} aria-hidden="true" />;
}

/** Pill-shaped line of text skeleton. */
export function SkeletonLine({ w = 'w-full' }) {
  return <Skeleton className={`h-3 ${w}`} />;
}

/** One member card placeholder (matches the real card's shape). */
export function MemberCardSkeleton() {
  return (
    <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <Skeleton className="w-12 h-12 rounded-2xl" />
          <div className="space-y-2">
            <SkeletonLine w="w-28" />
            <SkeletonLine w="w-20" />
          </div>
        </div>
        <div className="text-right space-y-2">
          <Skeleton className="h-6 w-8" />
          <SkeletonLine w="w-10" />
        </div>
      </div>
      <div className="flex gap-2">
        <Skeleton className="h-8 flex-1" />
        <Skeleton className="h-8 flex-1" />
      </div>
    </div>
  );
}

export function MembersSkeleton({ count = 6 }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6" role="status" aria-label="Loading members">
      {Array.from({ length: count }, (_, i) => <MemberCardSkeleton key={i} />)}
    </div>
  );
}

/** Dashboard: 4 KPI tiles + chart placeholders. */
export function DashboardSkeleton() {
  return (
    <div className="p-8 space-y-6" role="status" aria-label="Loading dashboard">
      <div className="flex justify-between items-center">
        <div className="space-y-2">
          <Skeleton className="h-8 w-56" />
          <SkeletonLine w="w-40" />
        </div>
        <Skeleton className="h-10 w-28 rounded-2xl" />
      </div>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 lg:gap-4 max-w-2xl lg:max-w-5xl">
        {Array.from({ length: 4 }, (_, i) => (
          <div key={i} className="bg-white p-4 rounded-2xl border border-slate-200 space-y-2">
            <Skeleton className="h-8 w-8 rounded-lg" />
            <SkeletonLine w="w-14" />
            <SkeletonLine w="w-20" />
          </div>
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 h-64 space-y-3">
          <SkeletonLine w="w-32" />
          <Skeleton className="h-44" />
        </div>
        <div className="bg-white p-5 rounded-2xl border border-slate-200 h-64 space-y-3">
          <SkeletonLine w="w-24" />
          <Skeleton className="h-44" />
        </div>
        <div className="bg-white p-5 rounded-2xl border border-slate-200 h-64 space-y-3">
          <SkeletonLine w="w-28" />
          <Skeleton className="h-44" />
        </div>
      </div>
    </div>
  );
}

/** Events: two-column card placeholders. */
export function EventsSkeleton({ count = 4 }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6" role="status" aria-label="Loading events">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
          <Skeleton className="h-28 rounded-none" />
          <div className="p-5 space-y-3">
            <SkeletonLine w="w-2/3" />
            <SkeletonLine w="w-1/3" />
            <div className="flex gap-2 pt-1">
              <Skeleton className="h-6 w-16 rounded-full" />
              <Skeleton className="h-6 w-20 rounded-full" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
