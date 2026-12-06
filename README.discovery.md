# Xperia XA2 Ultra (`discovery`) Droidspaces kernel

This branch contains the tested Droidspaces modifications for Sony Xperia XA2 Ultra H4233 / `discovery`.

See [Xperia_XA2_Ultra_Droidspaces_TaskSummary.md](Xperia_XA2_Ultra_Droidspaces_TaskSummary.md) for the detailed build, repacking, container, remote-access, and recovery notes.

## Base and build

- Base: LineageOS `android_kernel_sony_sdm660`, branch `lineage-24.0`
- Base commit: `1cb86c03da01b6a82dd26ffb64b998b23870a374`
- Toolchain: `clang-r416183b`
- Architecture: `ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1`
- Tested ROM/build: `CP2A.260605.016`
- Baseband: `20200722_BY12O_Daily`
- Root: Magisk 30.7
- Droidspaces mode: Daemon

## Build

```bash
export PATH="/root/kernel_build/clang-r416183b/bin:$PATH"
cd /path/to/android_kernel_sony_sdm660
mkdir -p out
cp configs/discovery_4.19.325_droidspaces_v4.config out/.config
make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 Image.gz
```

To merge the configuration fragment instead of using the final config:

```bash
./scripts/kconfig/merge_config.sh -m -O out out/.config configs/droidspaces_v4.fragment
make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 Image.gz
```

The included `repack_v4.py` script expects the exact Sony boot layout and a Magisk-patched boot image as its ramdisk/DTB donor.

## Tested result

- Kernel banner: `4.19.325-cip137-st21-perf-g1cb86c03da01-dirty`
- Booted on Xperia XA2 Ultra H4233 (`discovery`) / slot A
- Debian 13 Trixie XFCE started in Droidspaces **Directory** storage mode
- Sparse/rootfs-image mode failed to mount on this device
- VirGL was configured, but hardware acceleration was not verified

## Installation warning

Unlocking the bootloader and flashing a custom boot image may erase data or brick the device. Back up the current `boot` partition and restore it before modifying Android slots if the image fails to boot.
