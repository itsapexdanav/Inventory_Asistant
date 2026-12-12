const base = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = sessionStorage.getItem("accessToken");
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(base + path, { ...options, headers });
  } catch {
    throw new Error(
      "Backend unavailable. Start the API on port 8000 and retry.",
    );
  }
  if (!response.ok) {
    const data = (await response
      .json()
      .catch(() => ({ detail: "Request failed" }))) as { detail: unknown };
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Please check the entered values.",
    );
  }
  return response.json() as Promise<T>;
}
export const post = <T>(path: string, data: unknown = {}) =>
  api<T>(path, { method: "POST", body: JSON.stringify(data) });
export async function download(path: string, filename: string) {
  const token = sessionStorage.getItem("accessToken");
  const response = await fetch(base + path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) throw new Error("Download failed. Check access and retry.");
  const url = URL.createObjectURL(await response.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
export const money = (value: string | number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(Number(value));
export const number = (value: number) =>
  new Intl.NumberFormat("en-IN", { maximumFractionDigits: 1 }).format(value);

export const apiDocsUrl = base.startsWith("http")
  ? new URL("/docs", base).href
  : import.meta.env.DEV
    ? "http://127.0.0.1:8000/docs"
    : "/docs";
