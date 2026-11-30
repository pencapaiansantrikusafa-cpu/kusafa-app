import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Hasil build adalah file statis. Mode bawaan -> dist/ (produksi).
// Mode QA (`vite build --mode qa`) -> dist-qa/ (T7g-B butir 1), gitignored,
// memakai VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY milik QA.
export default defineConfig(({ mode }) => ({
  plugins: [react()],
  build: {
    outDir: mode === "qa" ? "dist-qa" : "dist",
    emptyOutDir: true,
  },
}));
