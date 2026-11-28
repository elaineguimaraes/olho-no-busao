import { Component, type ReactNode } from 'react'
import { Erro } from '../Estados'

/** Se o pedaço do mapa (Leaflet, carregado sob demanda) falhar, só o mapa mostra o erro; o painel continua. */
export class LimiteErroMapa extends Component<{ children: ReactNode }, { erro: unknown }> {
  state: { erro: unknown } = { erro: null }

  static getDerivedStateFromError(erro: unknown) {
    return { erro }
  }

  render() {
    if (this.state.erro) {
      return <Erro erro={this.state.erro} aoTentarDeNovo={() => this.setState({ erro: null })} />
    }
    return this.props.children
  }
}
