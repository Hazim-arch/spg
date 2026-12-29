# Window

The Window Widget is the main screen of a SPG application. It auto sets size, title, fps, and background color (Controlled by [Theme](docs/Widgets/InterWidgets/Theme.md)).


## Signature

```python
class Window:
    def __init__(
        self,
        uid: str = "Window",
        title: str = "SPG Window",
        size: SizeSpec = (800, 600),
        bg: ColorSpec | None = None,
    )
```

`widget_type = W.WINDOW`  

## Args

* `uid`: The uid it should be unique
* `title`: The title that the window will get (`pg.display.set_caption(title)`)
* `size`: The size of the window (`pg.display.set_mode(size)`)
* `bg`: The background color, Its basilly usless

## methods (Recommended don't use)

* `fill(self, color: ColorSpec | None = None) -> None`: Fills the screen does `self.screen.fill(color)`

* `flip(self) -> None`: Flips the screen does `pg.display.flip()`

* `close(self) -> None`: Closes the window

## Properties

* `size(self) -> tuple[int, int]`: Returns the current size of the window.

* `width(self) -> int`: Returns the current width of the window.

* `height(self) -> int`: Returns the current height of the window.

* `screen(self) -> py.Surface`: Returns the current screen of the window (pg.display.get_surface()).

* `clock(self) -> py.time.Clock`: Returns the current clock of the window.

* `title(self) -> str`: Returns the current title of the window. 

* `bg(self) -> py.Color`: Returns the current background color of the window. 

All have setters

## App passes window args and an Edge case

* App is a Window (technically)
    In the [App](../docs/App.md) you get these 2 parameters: `title` and `size`
    these 2 parameters are passed to title and size of the Apps Window's instance

* color change, change color

    there are 2 ways to change color first is simply doing `app.window.bg` and the second is using Theme
    doing `app.theme.set_active("theme")` will also change the color

## Example

* window

    * Code

        ```python
        from spg import App, run

        class WindowExample(App):
            def __init__(self):
                super().__init__() # Creates a Window inside app

                self.window # This is the global window instance
                self.window.title = "Window Example" # Sets the title of the window
                self.window.size = (800, 600) # Sets the size of the window
                self.window.bg = (255, 228, 236) # Sets the background color

        run(App)
        ```
        
        also this is the same thing too

        ```python
        from spg import App, run

        class WindowExample(App):
            def __init__(self):
                super().__init__(title="Window Example", size=(800, 600)) # Creates a Window inside app with title and size
                self.theme.set_active("Cherry Blossom") # the App already sets the theme to Cherry blossom and the theme has the same color (255, 228, 236)

        run(WindowExample)
        ```

    * Output (GUI):

        <img src="screen_shots/Window%20Example1.png" alt="Window Example" width="1000"/>

        > [NOTE]
        > This screen shot was shot on a riced hyprland set up so borders and rounded borders are form hyprland (wayland)

    * Output (Terminal):
        ```
        pygame 2.6.1 (SDL 2.28.4, Python 3.12.16)
        Hello from the pygame community. https://www.pygame.org/contribute.html
        [Taichi] version 1.7.4, llvm 15.0.4, commit b4b956fd, linux, python 3.12.16
        [Taichi] Starting on arch=vulkan
        SPG [Logger]   Created Theme with properties: {uid='theme', active='cherry blossom', themes=['cherry blossom', 'midnight', 'matcha', 'ocean', 'sunset'], animations=True}
        SPG [Logger]   Created App with properties: {title='Window Example', size=(800, 600), debug=False}
        SPG [Logger]   Created Animator with properties: {targeted=<spg.widgets.window.Window object at 0x7fd6c73db440>}
        SPG [Logger]   Created Window with properties: {uid='window', title='Window Example', size=(800, 600), bg=(255, 228, 236, 255)}
        ```