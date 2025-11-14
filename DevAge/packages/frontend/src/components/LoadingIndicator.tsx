export default function LoadingIndicator({ label = 'Loading...' }: { label?: string }) {
  return (
    <div className="animate-pulse" aria-live="polite" aria-busy="true">
      <div className="h-4 w-1/2 bg-gray-200 rounded mb-2" />
      <div className="h-4 w-2/3 bg-gray-200 rounded mb-2" />
      <div className="h-4 w-1/3 bg-gray-200 rounded" />
      <span className="sr-only">{label}</span>
    </div>
  );
}

