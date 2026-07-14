/// <reference types="vite/client" />
/// <reference types="vite-plugin-pwa/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
  readonly VITE_SUPABASE_URL: string
  readonly VITE_SUPABASE_PUBLISHABLE_KEY: string
  readonly VITE_SUPABASE_BUCKET?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
/// <reference types="vite-plugin-pwa/client" />
