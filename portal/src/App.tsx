import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { ehErroApi } from './api/cliente'
import { Layout } from './components/Layout'
import { ProvedorDemonstracao } from './components/ProvedorDemonstracao'
import Chat from './pages/Chat'
import DetalheDenuncia from './pages/DetalheDenuncia'
import ListaDenuncias from './pages/ListaDenuncias'
import NaoEncontrado from './pages/NaoEncontrado'
import Painel from './pages/Painel'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      // não insiste em erro do cliente (400/401/404/422); tenta de novo em rede e 5xx
      retry: (falhas, erro) => {
        if (ehErroApi(erro) && erro.status >= 400 && erro.status < 500) return false
        return falhas < 2
      },
    },
  },
})

// Em produção, o Caddy precisa devolver index.html para rotas do portal (SPA fallback).
const router = createBrowserRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <Painel /> },
      { path: '/denuncias', element: <ListaDenuncias /> },
      { path: '/denuncias/:protocolo', element: <DetalheDenuncia /> },
      { path: '/chat', element: <Chat /> },
      { path: '*', element: <NaoEncontrado /> },
    ],
  },
])

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ProvedorDemonstracao>
        <RouterProvider router={router} />
      </ProvedorDemonstracao>
    </QueryClientProvider>
  )
}
