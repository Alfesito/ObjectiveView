from src.agentes.article_analyst import analizar_noticia
from src.modelos.contratos_llm import AnalisisIndividualLLM


class ProveedorCapturador:
    def __init__(self):
        self.contexto = None

    def generar_json(self, instrucciones, contexto, esquema, temperatura=None):
        self.contexto = contexto
        assert esquema is AnalisisIndividualLLM
        return AnalisisIndividualLLM()


def test_runtime_skills_son_compactas_y_conservan_requisitos_esenciales():
    from src.agentes.skills import cargar_skill
    from src.agentes.prompts_runtime import cargar_skill_runtime

    for nombre in ("article-analysis", "news-writing"):
        completa = cargar_skill(nombre)
        compacta = cargar_skill_runtime(nombre)
        assert len(compacta) < len(completa)
    assert "No inventes" in cargar_skill_runtime("article-analysis")
    assert "No inventes" in cargar_skill_runtime("news-writing")
    assert "contradicciones" in cargar_skill_runtime("news-writing")


def test_article_analyst_recibe_solo_title_subtitle_body():
    proveedor = ProveedorCapturador()
    analizar_noticia(
        {
            "_indice_original": 7,
            "id": "n-7",
            "title": "Titular",
            "subtitle": "Subtítulo",
            "body": "Contenido completo",
            "tags": ["no debe enviarse"],
            "image": {"url": "no debe enviarse"},
            "hash": "no debe enviarse",
        },
        proveedor,
    )
    assert proveedor.contexto == {
        "title": "Titular",
        "subtitle": "Subtítulo",
        "body": "Contenido completo",
    }
