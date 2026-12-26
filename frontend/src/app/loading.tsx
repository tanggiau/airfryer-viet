export default function GlobalLoading() {
  return (
    <div className="min-h-[60vh] bg-[#FAFAF8]">
      {/* Top animated progress bar for instant navigation feedback */}
      <div className="h-1 w-full overflow-hidden bg-orange-100">
        <div className="h-full w-1/2 animate-pulse bg-[#F97316]" />
      </div>

      <div className="mx-auto max-w-7xl px-4 py-10">
        <div className="mb-8 space-y-3">
          <div className="h-4 w-36 animate-pulse rounded-full bg-stone-200" />
          <div className="h-9 w-80 max-w-full animate-pulse rounded-xl bg-stone-200" />
          <div className="h-4 w-96 max-w-full animate-pulse rounded-lg bg-stone-200/80" />
        </div>

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <div
              key={n}
              className="overflow-hidden rounded-2xl border border-stone-200 bg-white p-5"
            >
              <div className="aspect-[4/3] w-full animate-pulse rounded-xl bg-stone-200/70" />
              <div className="mt-4 h-4 w-24 animate-pulse rounded bg-stone-200" />
              <div className="mt-2 h-5 w-full animate-pulse rounded bg-stone-200" />
              <div className="mt-2 h-5 w-2/3 animate-pulse rounded bg-stone-200" />
              <div className="mt-5 h-10 w-full animate-pulse rounded-xl bg-orange-100" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
