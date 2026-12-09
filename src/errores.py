class ErrorObjectiveView(ValueError):
    """Error base con mensaje apto para mostrar al usuario."""


class ErrorFuente(ErrorObjectiveView):
    pass


class ErrorEstructura(ErrorObjectiveView):
    pass


class ErrorProveedor(ErrorObjectiveView):
    pass


class ErrorPersistencia(ErrorObjectiveView):
    pass


class ErrorPublicacion(ErrorObjectiveView):
    pass


class ErrorIncierto(ErrorPublicacion):
    pass
