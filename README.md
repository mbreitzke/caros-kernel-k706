# carOS kernel for the ROCO K706 / QF001

Development kernel for the Unisoc UIS7862s (UMS512) head unit. The `k706-4.14` branch starts at Iscle's `W20.13.3` commit `9d88b309b1eaf38f7bdf910f094af530d3178fe7`. The current carOS distribution and its Mali driver are documented in [caros-kernel-sources](https://github.com/mbreitzke/caros-kernel-sources/tree/111edecffd1c2c2cf3652f8370e2f4a91269cbd3).

## Build on Linux x86-64

Use Android Clang r353983c (9.0.3), the `aarch64-linux-` GNU binutils 2.36.1 from the kernel.org GCC 8.5.0 toolchain, host GCC, make, bc, flex and bison. Put the two toolchain bin directories first on PATH. The [carOS toolchain notes](https://github.com/mbreitzke/caros-kernel-sources#building) identify the original distributions. `caros/k706.config` is the published BSP build configuration from the pinned carOS repository. Some factory configuration options are absent from this BSP.

```sh
export PATH="/path/to/clang-r353983c/bin:/path/to/aarch64-linux/bin:$PATH"
./caros/build.sh ../out-k706
```

The output contains the raw ARM64 image at `arch/arm64/boot/Image`, `Module.symvers` and a build manifest in `k706-build.txt`. Kernel release stays at `4.14.133` for the vendor modules. The compile host field in the kernel banner identifies the source commit.

## Check the factory module ABI offline

Use Python 3, kmod and e2fsprogs. Supply a raw ext4 image of the K706 `socko` partition and the carOS r27p0 module. Repeat for each stock image you want to qualify.

```sh
python3 caros/check_modules.py ../out-k706/Module.symvers /path/to/socko.img /path/to/mali_gondul_r27p0.ko
```

The checker compares each module's versioned imports to the built-in kernel exports and the exports of its peers. It checks the replacement GPU module against the kernel separately. The exit status is zero when all recorded CRCs match. Device boot, binding to the board hardware and Android operation need separate testing on a bench unit.
