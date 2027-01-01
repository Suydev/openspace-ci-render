# OpenSpace on GitHub Actions Windows CI

Probe: can `windows-latest` (no GPU) run OpenSpace v0.22.1 precompiled Windows
binary with Mesa llvmpipe software OpenGL 4.6 and render true-scale
Earth -> solar system -> Milky Way frames as artifacts?

Method: download OpenSpace minimal zip + pal1000/mesa-dist-win 26.3.1,
copy `opengl32.dll`/`libgallium_wgl.dll` beside `OpenSpace.exe`,
`GALLIUM_DRIVER=llvmpipe`, bypass launcher (`-b`), upload logs/screenshots.

Public repo = standard runners free/unlimited minutes. Private repo would
burn the $12/mo Free allowance at Windows rate. No spend, no larger/GPU runner.
OpenSpace is MIT; credit OpenSpace/AMNH/NASA in film description.
