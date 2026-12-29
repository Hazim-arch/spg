# App

Creates and manages the application itself. It is the container in which the full application lives.

> [!NOTE]
> All `_`-prefixed variables are not recommended to use. They are private/internal and may change without notice.

## Signature

```python
class App:
    def __init__(
        self,
        title: st = "SPG",
        logging: bool = False,
        debug: bool = False,
        size: SizeSpec = (800, 600),
        theme: Theme | None = None,
    )
```

`widget_type = W.APP`

## Args 

* `title: str`: Sets the title of the screen (`app.window.title = title`)
* `size: SizeSpec`: Creates the screen with given size

## methods 

* `_children_of(widget: Renderable) -> Iterable[Renderable]`: Returns a list of widget's children
* `_walk(root: Renderable) -> Iterable[Renderable]`: Returns the list Widgets's children
* `_register(root: Renderable) -> None`: Adds a widget to the list of widgets
* `_repaint_full() -> None`: Redraws the full screen 
* `_blit_widget(w: Any, screen: py.Surface) -> None`: Draws all widgets with alphas even if its overwritten
* `run() -> None`: stores the game loop of the application and runs it until the application is closed

* `invalidate_screen() -> None`: Requests a full screen redraw
* `add(widget: Renderable) -> None`: Adds a widget to the widget list and draws it 
* `redraw(widget: Renderable) -> None`: Removes a widget from the widget list and visually removes it by updating
* `register(widget: WidgetType) -> None`: Adds a widget without rendering it
* `get(uid: str, cls: type[Any] | None = None) -> Any`: Returns a widget by uid and an optional cls for pylace
* `events(ev: py.event.EventType) -> None`: Runs in the event part of the game loop 
* `draw() -> None`: Called once after widget blitting and before updating
* `resize(size: tuple[int, int]) -> None`: Called when a screen resizes
* `update(dt: float) -> None`: Called after blitting drawing
* `wait(seconds: float, callback: Callable[[], Any]) -> None`: An Async timer that calls `callback` after `seconds`
* `rotate_widget(widget: Renderable, angle: float) -> None`: Rotates a `widget` by `angle`
* `collect_dirty_rects(widgets: Iterable[Any] | None = None, extra_rects: Iterable[py.Rect] = (), *, clear_dirty: bool = True) -> list[py.Rect]`: Collects all Dirty, extra, non-empty, previous on-screen, rects and returns them
* `present_dirty(self, dirty_rects: list[py.Rect]) -> None`: Presents (updates) only the rects passed to `dirty_rects`

## Properties

* `widgets() -> list[Renderable]`: Returns the current widgets

## Attributes (Recommended don't change)

* `window`: Stores the [Window](../docs/Window.md) widget
* `clock` Stores the global py.Clock instance

## Attributes

* `_widgets: list[Renderable]` Stores the raw widget list (use property `widget` instead)
* `_by_uid: dict[str, Any]`: Stores the raw UID list (use `widget.uid` instead)
* `_full_screen_dirty: bool `: Flag variable for full screen updating (Request using `invalidate_screen()` instead)
* `_last_window_bg: py.Color`: Stores the last window background (Get the current using `app.window.bg` or `self.window.bg` instead)

* `target_fps`: Stores the FPS
* `state: StateMachine | None`: Stores the StateMachine which the user should define and if it has a start state it will auto run
* `theme`: Stores a Theme instance (if not defined its same as `ctx.theme`)