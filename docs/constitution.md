# Constitución del proyecto

1. **Stack mínimo:** no añadir dependencias, servicios o capas sin necesidad demostrable. En este MVP se autorizan `ollama` y `pydantic` porque forman parte del contrato aprobado.
2. **Spec y código:** toda funcionalidad debe estar documentada y toda spec aprobada debe reflejarse en código y tests.
3. **Lógica separada de interfaz:** scraping, análisis y persistencia no dependerán de Streamlit ni de componentes visuales.
4. **Tests obligatorios:** todo cambio funcional debe incluir pruebas deterministas y ejecutables sin red ni APIs externas.
5. **Persistencia protegida:** conservar esquemas y datos existentes; cualquier migración requiere compatibilidad y validación explícitas.
6. **Idioma único:** código, nombres públicos, documentación, logs y mensajes de error se escribirán en español.
7. **Inferencia local:** las llamadas de IA se realizan mediante Ollama; las pruebas no dependen de un servidor Ollama activo.
8. **Fuera de alcance:** no se implementan X, redes sociales ni envíos automáticos.
