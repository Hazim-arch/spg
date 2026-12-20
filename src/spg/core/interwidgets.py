class InterWidgets:
    def __init__(self, uid: str | None = None) -> None:
        self.uid = uid or f"{type(self).__name__.lower()}_{id(self)}"