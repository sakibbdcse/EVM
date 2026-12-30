const rawBaseUrl = import.meta.env.VITE_BASE_URL as string | undefined;

export const BASE_URL: string =
  rawBaseUrl !== undefined
    ? rawBaseUrl.trim()
    : import.meta.env.PROD
      ? "/api"
      : "http://localhost:5000";

/**
 * Returns a normalized, safe image URL preventing double slashes or missing base URLs.
 */
export const getImageUrl = (path?: string | null): string => {
  if (!path) return "";
  if (
    path.startsWith("http://") ||
    path.startsWith("https://") ||
    path.startsWith("blob:") ||
    path.startsWith("data:")
  ) {
    return path;
  }
  const cleanBase = BASE_URL.replace(/\/+$/, "");
  const cleanPath = path.replace(/^\/+/, "");
  // In same-origin deployments (e.g. BASE_URL="/api"), keep root-relative media paths
  // (/uploads/..., /user/uploads/...) so PythonAnywhere static mappings can serve them directly.
  if (!cleanBase || cleanBase.startsWith("/")) {
    return `/${cleanPath}`;
  }
  return `${cleanBase}/${cleanPath}`;
};
