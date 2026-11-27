const backendUrl =
  process.env.BACKEND_URL?.trim() ||
  (process.env.NODE_ENV === "production" ? "" : "http://localhost:8000");

/** @type {import("next").NextConfig} */
const nextConfig = {
  async rewrites() {
    if (!backendUrl) {
      return [];
    }

    return [
      {
        source: "/api/:path*",
        destination: `${backendUrl.replace(/\/+$/, "")}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
