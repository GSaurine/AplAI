import adapter from "@sveltejs/adapter-static";

/** @type {import('@sveltejs/kit').Config} */
const config = {
  kit: {
    // Static build so FastAPI (apps/api) can serve the compiled UI directly
    // via StaticFiles -- see docs/architecture.md.
    adapter: adapter({
      pages: "build",
      assets: "build",
      fallback: "index.html",
    }),
  },
};

export default config;
