/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL base da API. Vazio = chamadas relativas (/api/...). Ver portal/.env.example. */
  readonly VITE_API_URL?: string
  /** Supabase Auth (login dos servidores). Públicas; vêm do ambiente no build. */
  readonly VITE_SUPABASE_URL?: string
  readonly VITE_SUPABASE_ANON_KEY?: string
  /** Número do WhatsApp do atendente (E.164 sem +). Vazio = a página inicial não mostra o botão. */
  readonly VITE_WHATSAPP_NUMERO?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
