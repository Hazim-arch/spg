# Widget Types

Widget Types stores all the Widget, resolvers, Types and Pydantic models for Themes

## Widget Types

```python
APP   
WINDOW   
EVENT   
YAML  
LABEL   
BUTTON   
IMAGE   
TEXT_BOX  
BAR   
LAYOUT   
HBOX   
VBOX  
CANVAS   
SIDEBAR  
SEARCH_BAR   
STATUS_HUD  
BAR_GRAPH  
VIDEO   
SURFACE 
```

## Types and their Resolvers

* Sizes

    * Spec

        ```python
        SizeSpec = Union[tuple[int, int], list[int], str]
        ```

    * Resolver

        ```python
        resolve_size(
            size: SizeSpec,
            screen: py.Surface | None = None,
            container: tuple[int, int] | list[int] | None = None,
        ) -> tuple[int, int]
        ```

    * String options
        ```python
        "full",
        "half"
        "quarter",
        ```

* Positions

    * Spec

        ```python
        PosSpec = Union[tuple[int, int], list[int], str]
        ```

    * Resolver

        ```python
        resolve_pos(
            pos: PosSpec,
            widget_size: tuple[int, int] = (0, 0),
            screen: py.Surface | None = None,
            container: tuple[int, int] | list[int] | None = None,
        ) -> tuple[int, int]
        ```

    * String options

        ```python
        "center",
        "top",
        "bottom",
        "left",
        "right",
        "top left",
        "top right",
        "bottom left",
        "bottom right",
        ```

* Colors

    * Spec

        ```python
        Uint8 = Annotated[int, Field(ge=0, le=255, strict=True)]

        RGBSpec = tuple[Uint8, Uint8, Uint8]
        RGBASpec = tuple[Uint8, Uint8, Uint8, Uint8]

        ColorSpec = Union[RGBSpec, RGBASpec, Sequence[Uint8], str, py.Color]
        ```
    * Resolver

        ```python
        resolve_color(color, fallback: ColorSpec | None = None) -> py.Color
        ```

    * String options

        * normal colors

            * Basic Colors
            
                ```python
                'black'
                'white'
                'red'
                'green'
                'blue'
                'yellow'
                'cyan'
                'magenta'
                ```

            * Extended shades

                ```python
                'aliceblue'
                'crimson'
                'darkorange'
                'forestgreen'
                'gold'
                'indigo'
                'royalblue'
                'slategray'
                'violet'
                'yellowgreen'
                ...
                ```

            * Number variants (1-4)

                ```python
                'dodgerblue1'
                'dodgerblue2'
                'dodgerblue3'
                'dodgerblue4'
                ```

            

        *  HTML Hex colors
            
            ```python
            "#RRGGBBAA"
            # or
            "#RRGGBB"
            ```

        * Hex Numbers

            ```python
            0xRRGGBBAA
            # or
            0xRRGGBB
            ``` 

        Basically all colors from py.Color are supported, you can check the full list [here](https://www.pygame.org/docs/ref/color.html#pygame.Color)

* Themes

    * Full scheme

        * Spec
            ```python
            FullThemeDict = dict[str, dict[str, dict[str, Any]]]
            ```

        * Pydantic Models

            ```python
            ValidatedColor = Annotated[py.Color, BeforeValidator(_validate_color)]
            
            class BaseStyle(BaseModel):
                model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
                bg_color: ValidatedColor
                text_color: ValidatedColor
                border_color: ValidatedColor

            class InteractiveStyle(BaseStyle):
                hover_color: ValidatedColor

            class FullBaseStyle(InteractiveStyle):
                accent_color: ValidatedColor

            class TextBoxStyle(BaseStyle):
                placeholder_color: ValidatedColor

            class SidebarStyle(BaseModel):
                model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
                bg_color: ValidatedColor
                handle_color: ValidatedColor
                handle_hover_color: ValidatedColor

            class BarGraphStyle(BaseModel):
                model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
                bg_color: ValidatedColor
                bar_color: ValidatedColor
                text_color: ValidatedColor
                grid_color: ValidatedColor

            class ImageStyle(BaseStyle):
                accent_color: ValidatedColor

            class CanvasStyle(BaseModel):
                model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)
                bg_color: ValidatedColor
                grid_color: ValidatedColor
                axis_color: ValidatedColor

            class ThemeModel(BaseModel):
                model_config = ConfigDict(
                    extra="forbid",
                    populate_by_name=True,
                    arbitrary_types_allowed=True,
                )

                base: FullBaseStyle = Field(alias="_base")
                Label: BaseStyle
                Button: InteractiveStyle
                TextBox: TextBoxStyle
                SearchBar: BaseStyle
                Sidebar: SidebarStyle
                Bar: BaseStyle
                BarGraph: BarGraphStyle
                StatusHUD: BaseStyle
                FileDrop: InteractiveStyle
                Image: ImageStyle
                Canvas: CanvasStyle
                Tooltip: BaseStyle
            ```

        default theme is defined [here](docs/Widgets/InterWidgets/Theme.md)

    * Validator

        ```python
        is_valid_color(val: object) -> bool

        validate_theme_scheme(scheme: ThemeSpec) -> bool:
        ```