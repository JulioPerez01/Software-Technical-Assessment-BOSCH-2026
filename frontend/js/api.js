// Keep all panels on one batch. Health measures server liveness independently.
async function request(path) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(path, { signal: controller.signal, cache: "no-store" });
    if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) {
      throw new Error("Unexpected HTTP response");
    }
    return await response.json();
  } finally {
    clearTimeout(timeout);
  }
}

export async function checkHealth() {
  return (await request("/health")).status === "ok";
}

export async function fetchResults() {
  const data = await request("/api/v1/results");
  if (!data?.metrics?.production_count_by_machine || !data.metric_coverage || !data.data_quality) {
    throw new Error("Incomplete production report");
  }
  return data;
}

export const fetchOptions = () => request("/api/v1/filter-options");
export const fetchAnalytics = params => request("/api/v1/analytics?" + params.toString());
