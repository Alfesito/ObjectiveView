import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Configuracion:
    noticias_url: str = "https://raw.githubusercontent.com/Alfesito/ES-News-Topics/refs/heads/main/data/noticias_72h.json"
    tags_url: str = "https://raw.githubusercontent.com/Alfesito/News_Intelligence/refs/heads/main/data/tag_dictionary.json"
    ruta_historico: Path = Path("data/analisis_historico.json")
    limite_x: int | None = None
    cuenta_x: str | None = None
    proveedor_modelo: str | None = None
    modelo: str | None = None
    ollama_host: str = "http://localhost:11434"
    ollama_modelo: str = "qwen2.5:1.5b"
    ollama_temperatura: float = 0.0
    ollama_timeout: float = 300.0
    ollama_num_ctx: int = 8192
    ollama_num_predict: int = 2048

    ollama_keep_alive: str | int = "5m"

    @classmethod
    def desde_entorno(cls):
        limite = os.getenv("X_LIMITE_CARACTERES")
        return cls(
            noticias_url=os.getenv("NEWS_JSON_URL", cls.noticias_url),
            tags_url=os.getenv("TAGS_JSON_URL", cls.tags_url),
            ruta_historico=Path(os.getenv("DATA_ANALISIS_PATH", str(cls.ruta_historico))),
            limite_x=int(limite) if limite else None,
            cuenta_x=os.getenv("X_CUENTA_DESTINO"),
            proveedor_modelo=os.getenv("PROVEEDOR_MODELO"),
            modelo=os.getenv("MODELO"),
            ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            ollama_modelo=os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
            ollama_temperatura=float(os.getenv("OLLAMA_TEMPERATURE", "0")),
            ollama_timeout=float(os.getenv("OLLAMA_TIMEOUT", "300")),
            ollama_num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "8192")),
            ollama_num_predict=int(os.getenv("OLLAMA_NUM_PREDICT", "2048")),
            ollama_keep_alive=os.getenv("OLLAMA_KEEP_ALIVE", "5m"),
        )

    def __repr__(self):
        return (
            "Configuracion(noticias_url={!r}, tags_url={!r}, ruta_historico={!r}, "
            "ollama_host={!r}, ollama_modelo={!r}, "
            "ollama_temperatura={!r}, ollama_timeout={!r}, ollama_num_ctx={!r}, "
            "ollama_keep_alive={!r}, ollama_num_predict={!r})"
        ).format(
            self.noticias_url, self.tags_url, self.ruta_historico,
            self.ollama_host, self.ollama_modelo,
            self.ollama_temperatura, self.ollama_timeout, self.ollama_num_ctx,
            self.ollama_keep_alive, self.ollama_num_predict,
        )
