# Logger

Very self explanatory

> [!NOTE]
> All `_`-prefixed variables are not recommended to use. They are private/internal and may change without notice.

## Front of Console and File

* Console

    * Inbuilt logs format

        All logs will start with $\color{#28a745}{\texttt{SPG}}$
        
        * INFO

            $\color{#28a745}{\texttt{[INFO]}}$ $\color{8b949e}{\texttt{ [class] (uid if any) Message}}$

            - $\color{#28a745}{\texttt{[INFO]}}$: INFO prefix
            - $\color{8b949e}{\texttt{[class]}}$: Class name who generating the log
            - $\color{8b949e}{\texttt{(uid if any)}}$: UID of who generated the log
            - $\color{8b949e}{\texttt{Message}}$: The message itself

        * DEBUG

            $\color{#ffc107}{\texttt{[DEBUG]}}$ $\color{8b949e}{\texttt{ [class] (uid if any) Message}}$

            - $\color{#ffc107}{\texttt{[DEBUG]}}$: DEBUG prefix
            - $\color{8b949e}{\texttt{[class]}}$: Class name who generating the log
            - $\color{8b949e}{\texttt{(uid if any)}}$: UID of who generated the log
            - $\color{8b949e}{\texttt{Message}}$: The message itself

        * created

            $\color{#ffc107}{\texttt{[Logger]}}$ $\color{8b949e}{\texttt{ Created [class] with properties: {Argument=value}}}$

            - $\color{#ffc107}{\texttt{[Logger]}}$: Logger prefix
            - $\color{8b949e}{\texttt{[class]}}$: Class name who is being created
            - $\color{8b949e}{\texttt{(Arguments=value)}}$: display the Arguments and their value like 'uid="Button"' 

    * User log format

        * INFO

            $\color{#28a745}{\texttt{[INFO]}}$ $\color{8b949e}{\texttt{ Message}}$

            - $\color{#28a745}{\texttt{[INFO]}}$: INFO prefix only if the App.logging arg is set to True
            - $\color{8b949e}{\texttt{Message}}$: The message itself

        * DEBUG

            $\color{#ffc107}{\texttt{[DEBUG]}}$ $\color{8b949e}{\texttt{Message}}$

            - $\color{#28a745}{\texttt{[INFO]}}$: DEBUG prefix
            - $\color{8b949e}{\texttt{Message}}$: The message itself

            it will only show if App.debug and App.logging arg is set to True

        * Created (stayes the same)

            $\color{#ffc107}{\texttt{[Logger]}}$ $\color{8b949e}{\texttt{ Created [class] with properties: {Argument=value}}}$

            - $\color{#ffc107}{\texttt{[Logger]}}$: Logger prefix
            - $\color{8b949e}{\texttt{[class]}}$: Class name who is being created
            - $\color{8b949e}{\texttt{(Arguments=value)}}$: display the Arguments and their value like 'uid="Button"'

* File

    All logs will show with DD-MM-YY HH:MM:SS [Log Level] filename:line_number  Rest of the format from console and will only appear if 
    App.logging is set to True (Aside from Created)

    ```
    026-12-26 16:11:32,049 [INFO] logger.py:92  [Logger]   Created Window with properties: {uid='window', title='Logging', size=(800, 600), bg=(255, 228, 236, 255)}
    2026-12-26 16:11:32,050 [INFO] test_spg.py:9  This an INFO
    2026-12-26 16:11:32,050 [DEBUG] test_spg.py:10  This an DEBUG
    2026-12-26 16:11:32,050 [WARNING] test_spg.py:11  This is a WARNING
    2026-12-26 16:23:46,493 [DEBUG] window.py:83  [Window] (window)    Changed title to 'Logging'
    ```

## Methods

* `set_logging(enabled: bool) -> None`: Sets if logs should show (Used by the App.logging argument)
* `set_debug(enabled: bool) -> None`: Sets if debug messages should show (Used by the App.debug argument)
* `set_warning(enabled: bool) -> None`: Sets if warning messages should show
* `log_created(target: str | type, *args, **kwargs) -> None`: Logs creation of `target: str | type` 

## Attributes 

* `_COLORS: dict[str, str]`: Stores the Log level colors
* `_SAVED_HANDLER_LEVELS: dict[int, int]`: Stores Saved handler levels
* `_DEV_MODE`: Stores the Current environments `SPG_LOG` var which is expected to be either "1", "true", "dev" or "debug"
* `log`: The logger itself and which is used it is an instance of logging.getLogger("spg")