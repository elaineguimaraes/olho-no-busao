/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL base da API. Vazio = chamadas relativas (/api/...). Ver portal/.env.example. */
  readonly VITE_API_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
