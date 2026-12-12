import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
    // Enable React support.
    plugins: [react()],

    server: {
        proxy: {
            // Forward API requests to the FastAPI backend.
            "/api": {
                target: "http://127.0.0.1:8000"
            }
        }
    }
});