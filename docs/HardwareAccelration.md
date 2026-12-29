# HardwareAcceleration 

Basically a decorator for Taichi 


## Functions

* Init

    ```python
    init_HardwareAcceleration(gpu: bool = True) -> None
    ```

* decorator

    ```python
    HardwareAcceleration(fn)
    ```

* getter

    Can only be Called inside a HardwareAccelerated function

    ```python
    get_HardwareAcceleration_func(fn)
    ```

* Example (Bilinear blending)

    ```python
    import HardwareAcceleration, ti
    from typing import TYPE_CHECKING

    # Make Pylance happy
    if TYPE_CHECKING:
        U8Image3D = Any
        U8Image4D = Any
        F32Vec4 = Any
        TiInt = int
        TiFloat = float
    else:
        U8Image3D = ti.types.ndarray(dtype=ti.u8, ndim=3)
        U8Image4D = ti.types.ndarray(dtype=ti.u8, ndim=4)
        F32Vec4 = ti.types.vector(4, ti.f32)
        TiInt = ti.i32
        TiFloat = ti.f32

    @HardwareAcceleration
    def bilinear_gradient_kernel(
        out: U8Image3D,
        c00: F32Vec4,
        c10: F32Vec4,
        c01: F32Vec4,
        c11: F32Vec4,
        w: TiInt,
        h: TiInt,
    ) -> None:
        inv_w = 1.0 / ti.max(1, w - 1)
        inv_h = 1.0 / ti.max(1, h - 1)
        for y, x in ti.ndrange(h, w):
            fx = ti.cast(x, ti.f32) * inv_w
            fy = ti.cast(y, ti.f32) * inv_h
            w00 = (1.0 - fy) * (1.0 - fx)
            w10 = (1.0 - fy) * fx
            w01 = fy * (1.0 - fx)
            w11 = fy * fx
            color = w00 * c00 + w10 * c10 + w01 * c01 + w11 * c11
            for c in ti.static(range(4)):
                out[y, x, c] = ti.cast(ti.min(255.0, ti.max(0.0, color[c])), ti.u8)
    ```