# Getting Started

> Note: This guide assumes you have a basic understanding of pygame. and is not AI-generated

**SPG (Simplified PyGame)** exists because using normal pygame is painful it requires a lot of boilerplate code to get started. By using Simple widgets and a simple API, SPG allows you to focus on creating your application rather than worrying about the underlying details of pygame. Since everything runs on Pygame you can still use pygame using given App function see [here](#Pygame-in-SPG) for more information.

> [!NOTE]
> All `_`-prefixed variables are not recommended to use. They are private/internal and may change without notice.

## Hello World!
Here is a quick Hello World example using SPG:

### Code

```python
from spg import *

app = App()
app.add(Label(text="Hello World!"))

if __name__ == "__main__":
    app.run()
```

### Output (GUI):
<img src="screen_shots/Hello%20World.png" alt="Hello World GUI" width="1000"/>

> [NOTE]
> This screen shot was shot on a riced hyprland set up so borders and rounded borders are form hyprland (wayland)

### Output (Terminal):
```
pygame 2.6.1 (SDL 2.28.4, Python 3.12.16)
Hello from the pygame community. https://www.pygame.org/contribute.html
[Taichi] version 1.7.4, llvm 15.0.4, commit b4b956fd, linux, python 3.12.16
[Taichi] Starting on arch=vulkan
SPG [Logger]   Created Theme with properties: {uid='theme', active='cherry blossom', themes=['cherry blossom', 'midnight', 'matcha', 'ocean', 'sunset'], animations=True}
SPG [Logger]   Created App with properties: {title='SPG', size=(800, 600), debug=False}
SPG [Logger]   Created Animator with properties: {targeted=<spg.widgets.window.Window object at 0x7fb3d21fb3e0>}
SPG [Logger]   Created Window with properties: {uid='window', title='SPG', size=(800, 600), bg=(255, 228, 236, 255)}
```

### Explanation

* `app = App()`: Creates an (800, 600) instance of the App class, which is the main application window. See [App](docs/Widgets/App.md) for more information.

* `app.add(Label(text="Hello World!"))`: 
    * `Label()` Creates the text with default text `"Hello World!"` and default font size 20. See [Label](docs/Widgets/Label/Label.md) for more information.  
    * `app.add()` simply adds the widget to the application. See [App.add()](docs/Widgets/App.md#add) for more information.  

In SPG (Simplified PyGame), Everything is a [Renderable](docs/Widgets/Renderable/Renderable.md) these widgets do something on the screen 
or an [InterWidgets](docs/Widgets/InterWidgets/InterWidgets.md) which displays no output but can be used to control other widgets. and
every widgets gives off a `widget_type` attribute used to identify the type of widget it is. See [Widget](docs/WidgetTypes.md) for more information.

## Installation

Simply install SPG (`simplified-pygame`) using normal python like pip:

```bash
pip install simplified-pygame
```

## Pygame in SPG

In Normal Pygame you had:  
- `run()`: the main game loop, 
- a resize area under `if event.type == pg.VIDEORSIZE`,  
- events loop the 'if event.type =='  

In SPG you get function for that:

* `events(self)`: Called once per frame, after events are dispatched to widgets.  

* `draw(self)`: Called once per frame, after widget draw, before flip.

* `resize(self, size: tuple[int, int])`: Called with the new (w, h) when the window is resized.

* `update(self, dt: float)`: Called with delta time every frame.

because SPG uses dirty recting you also have a `self._dirty` attribute that you have to change its value you to `True` to make drawing work