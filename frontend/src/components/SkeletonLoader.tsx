export function SkeletonLoader({ lines = 3 }: { lines?: number }) {
  return (
    <div className="space-y-3" aria-hidden="true">
      {Array.from({ length: lines }, (_, index) => (
        <div
          key={index}
          className="h-4 animate-pulse rounded bg-line"
          style={{ width: `${100 - index * 12}%` }}
        />
      ))}
    </div>
  );
}
