import re
from pathlib import Path


def test_todas_las_tareas_tienen_criterio_y_rf():
    contenido = Path("specs/001-x-mvp/tasks.md").read_text(encoding="utf-8")
    tareas = re.findall(r"^- \[[ x]\] \*\*(T-\d+)\..*?\n(.*?)(?=^- \[[ x]\]|\Z)", contenido, re.M | re.S)
    assert tareas
    assert all("Hecho cuando:" in bloque for _, bloque in tareas)
    assert all("RF" in bloque or "RNF" in bloque for _, bloque in tareas)


def test_matriz_de_requisitos_principales_documentada():
    spec = Path("specs/001-x-mvp/spec.md").read_text(encoding="utf-8")
    tasks = Path("specs/001-x-mvp/tasks.md").read_text(encoding="utf-8")
    for requisito in [f"RF-{numero}" for numero in range(1, 15)]:
        assert requisito in spec
        assert requisito in tasks
