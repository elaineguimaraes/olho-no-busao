"""Cache em memória com TTL para deduplicar message_id (a Meta reenvia webhooks)."""
import threading
import time
from collections import OrderedDict


class CacheTTL:
    def __init__(self, ttl_segundos: float = 24 * 3600, maximo: int = 50_000, relogio=time.monotonic):
        self.ttl = ttl_segundos
        self.maximo = maximo
        self._relogio = relogio
        self._itens: OrderedDict[str, float] = OrderedDict()
        self._lock = threading.Lock()

    def primeira_vez(self, chave: str) -> bool:
        """True se a chave ainda não foi vista (e a registra). False se é repetida dentro do TTL."""
        agora = self._relogio()
        with self._lock:
            self._expirar(agora)
            if chave in self._itens:
                return False
            self._itens[chave] = agora + self.ttl
            while len(self._itens) > self.maximo:
                self._itens.popitem(last=False)
            return True

    def limpar(self) -> None:
        with self._lock:
            self._itens.clear()

    def _expirar(self, agora: float) -> None:
        # Itens entram em ordem de expiração crescente (TTL fixo), então basta olhar o começo.
        while self._itens:
            chave, expira = next(iter(self._itens.items()))
            if expira > agora:
                break
            self._itens.popitem(last=False)
