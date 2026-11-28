import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { ehErroApi } from './api/cliente'
import { LayoutPublico, LayoutServidor } from './components/Layout'
import { ProvedorDemonstracao } from './components/ProvedorDemonstracao'
import Chat from './pages/Chat'
import ConsultaProtocolo from './pages/ConsultaProtocolo'
import DetalheDenuncia from './pages/DetalheDenuncia'
import Fiscalizacao from './pages/Fiscalizacao'
import LandingPage from './pages/LandingPage'
import ListaDenuncias from './pages/ListaDenuncias'
import Login from './pages/Login'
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
// Público: página inicial, consulta de protocolo, chat e login. Área do servidor (/portal) exige login.
const router = createBrowserRouter([
  {
    element: <LayoutPublico />,
    children: [
      { path: '/', element: <LandingPage /> },
      { path: '/consulta', element: <ConsultaProtocolo /> },
      { path: '/chat', element: <Chat /> },
      { path: '/login', element: <Login /> },
      { path: '*', element: <NaoEncontrado /> },
    ],
  },
  {
    path: '/portal',
    element: <LayoutServidor />,
    children: [
      { index: true, element: <Painel /> },
      { path: 'denuncias', element: <ListaDenuncias /> },
      { path: 'denuncias/:protocolo', element: <DetalheDenuncia /> },
      { path: 'fiscalizacao', element: <Fiscalizacao /> },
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
