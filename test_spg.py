from spg import App
from spg.helpers import run

class WindowExample(App):
    def __init__(self):
        super().__init__(title="Window Example", size=(800, 600)) # Creates a Window inside app with title and size
        self.window.bg = (255, 228, 236)

run(WindowExample())