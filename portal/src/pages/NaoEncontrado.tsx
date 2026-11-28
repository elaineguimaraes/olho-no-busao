import { Link } from 'react-router-dom'
import { Vazio } from '../components/Estados'

export default function NaoEncontrado() {
  return (
    <Vazio mensagem="Página não encontrada.">
      <Link to="/" className="text-blue-700 hover:underline">
        Ir para o painel
      </Link>
    </Vazio>
  )
}
