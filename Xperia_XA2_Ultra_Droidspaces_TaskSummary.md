# Session Task Summary — Sony Xperia XA2 Ultra (`discovery` / H4233) Droidspaces Kernel Build, Debian 13 XFCE & Remote Headless Automation

**Date:** 2026-12-05 to 2026-12-07  
**Target Device:** Sony Xperia XA2 Ultra (`H4233` / `discovery`, serial redacted, LineageOS 24, Magisk `30.7` / `30700`)  
**Workspace:** `<device build workspace>` | WSL2 `Ubuntu`: `/root/kernel_build`  
**Status:** **KERNEL COMPILED & BOOTED + CONTAINER DEPLOYED + HEADLESS REMOTE GUARD ACTIVE** (`4.19.325-cip137-st21-perf-g1cb86c03da01-dirty #5` on `boot_a`; Debian 13 Trixie XFCE running in `DIRECTORY` mode; Android TeamViewer Host + Magisk `backlight_guard.sh` & `EVIOCGRAB` touch lock deployed)

---

## 1. Critical Execution Rules & Lessons Learned
* **PowerShell Quote Stripping & Escaping Prevention:** PowerShell's `CreateProcess` strips inner double quotes when passing strings to `wsl.exe` or `adb shell`, and converts newlines to CRLF (`\r\n`). Always write multi-line scripts or config fragments to disk using PowerShell here-strings (`@' ... '@`) converted to Unix LF (`-replace "\`r\`n", "\`n"`) via `[System.IO.File]::WriteAllText(..., UTF8NoBOM)`, push via `adb push`, and execute via file path.
* **Strict Toolchain Lock:** Always explicitly prepend `/root/kernel_build/clang-r416183b/bin` to `PATH` and pass `ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1` so Ubuntu's host `clang` is never invoked.
* **Exact Working Config Extraction:** Never build blindly from generic `vendor/sdm660-perf_defconfig` alone when `/proc/config.gz` is disabled (`CONFIG_IKCONFIG_PROC` not set) and device-specific board fragments are omitted. Always extract the exact `.config` from the working `boot.img` using `scripts/extract-ikconfig`.
* **Sony Boot Image Format (`hdr_ver=0`):** The Sony `discovery` bootloader expects an Android boot image with `hdr_ver=0`, `page_size=4096`, `k_addr=0x80008000`, `r_addr=0x81000000`, `t_addr=0x80000100`, and the DTB (`309,759` bytes, magic `0xd00dfeed`) appended directly to the end of `Image.gz` inside the kernel section, followed by the Magisk-patched ramdisk and updated SHA-1 header digest (`out_hdr[576:608]`).
* **Inline Encryption vs. Sparse Loop Images:** Because `/data` (`mmcblk0p76`) uses kernel inline file-based encryption (`CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y`), loop-mounting sparse `.img` files inside `/data/local/Droidspaces/` fails (`Failed to mount sparse image`). Containers on this device must use **Directory** rootfs mode (`use_sparse_image=0`).
* **VirGL Dependency in Termux:** When `enable_virgl=1` is active in Droidspaces, the container sets `GALLIUM_DRIVER=virpipe` and expects `/data/data/com.termux/files/usr/bin/virgl_test_server_android` to exist on the host. If missing, `xfce4-session` aborts (`SIGABRT`) with `lost connection to rendering server`.
* **Linux TeamViewer Container Incompatibility:** Linux ARM64 TeamViewer cannot stream GUI sessions inside Android containers because Android kernels omit `CONFIG_VT` (`/dev/tty0` returns `ENOTTY` / `ioctl error=25`) and container sessions lack `seat0` ownership in `systemd-logind` (`isUsable: 0`). Remote access must run via **Android TeamViewer Host** capturing the host display (`Termux:X11`).
* **Container `tmpfs` Masking & `nsenter` Flags:** Droidspaces mounts an isolated `tmpfs` over `/tmp` inside the container, hiding files placed in `rootfs/tmp`; stage shared files in `rootfs/root` instead. Additionally, this `4.19` kernel lacks IPC namespace support (`/proc/<pid>/ns/ipc`), so `nsenter` must omit `-i` (use `nsenter -t <PID> -m -u -p -- ...`).

---

## 2. Host Backups & Build Artifacts (`<device build workspace>`)
* **Untouched Backups:**
  * `boot.img` (`38,871,040` bytes) — Original stock/LineageOS 24 boot image.
  * `magisk_patched-30700_dypan.img` (`39,231,488` bytes) — Working Magisk `30.7` (`30700`) patched boot image used as the ramdisk and DTB donor.
  * `live_boot_backup.img` — Live partition backup dump.
* **Diagnostic & Build Scripts Created:**
  * `repack_v3.py`, `inspect_boot.py`, `check_diff.py`, `check_img_hdr.py` — Boot header, FDT (`0xd00dfeed`), AVB footer, and uncompressed `Image` inspection utilities.
  * `droidspaces_v4.fragment` — Minimal Droidspaces + `IKCONFIG_PROC` kernel configuration fragment.
  * `repack_v4.py` — Deterministic Python 3 boot image repacker that extracts the exact DTB from `magisk_patched-30700_dypan.img`, appends it to `Image.gz_v4`, preserves the Magisk `30.7` ramdisk and cmdline, and recomputes the Android boot header SHA-1 checksum.
* **Final Working Kernel Outputs:**
  * `Image.gz_v4` — Compiled `4.19.325` kernel binary (`clang-r416183b`).
  * `boot_discovery_droidspaces_magisk30700_v4.img` (`39,444,480` bytes) — Final flashable boot image currently running on `boot_a`.

---

## 3. Kernel Compilation (`編譯內核`), Repacking & Slot Recovery

### A. Attempt `v3` — Boot Rejection, Slot Failover to `b`, and Recovery
1. **Failure Mode:** Building from generic `vendor/sdm660-perf_defconfig` (`v3`) produced a valid boot image structure (`hdr_ver=0`, `309,759`-byte DTB, ARM64 `ARMd` header), but flashing it to `boot_a` caused early boot rejection and Android A/B slot failover to **`b`** (`"Your device is corrupted. It can't be trusted and will not boot."`).
2. **Recovery Executed:**
   * Forced power off (**Power + Volume Up** for ~10–15s) and entered `fastboot` mode (**Volume Up + USB**).
   * Restored `magisk_patched-30700_dypan.img` and switched active slot back to `a`:
     ```powershell
     fastboot getvar current-slot
     fastboot flash boot_a <device build workspace>\magisk_patched-30700_dypan.img
     fastboot --set-active=a
     fastboot reboot
     ```

### B. Attempt `v4` — Exact `extract-ikconfig` Baseline + `clang-r416183b` Build (Success)
1. **Extract Exact Working `.config` from Stock `boot.img` (WSL2 Ubuntu):**
   ```bash
   cd /root/kernel_build/kernel_sony_sdm660
   mkdir -p out
   ./scripts/extract-ikconfig /mnt/c/Users/user/Desktop/ROOT/boot.img > /root/kernel_build/working_boot.config
   cp /root/kernel_build/working_boot.config out/.config
   ```
2. **Prepare `droidspaces_v4.fragment` (Windows PowerShell):**
   ```powershell
   @'
   CONFIG_IKCONFIG=y
   CONFIG_IKCONFIG_PROC=y
   CONFIG_NAMESPACES=y
   CONFIG_UTS_NS=y
   CONFIG_IPC_NS=y
   CONFIG_USER_NS=y
   CONFIG_PID_NS=y
   CONFIG_NET_NS=y
   CONFIG_SYSVIPC=y
   CONFIG_POSIX_MQUEUE=y
   CONFIG_CGROUPS=y
   CONFIG_CGROUP_FREEZER=y
   CONFIG_CGROUP_PIDS=y
   CONFIG_CGROUP_DEVICE=y
   CONFIG_CPUSETS=y
   CONFIG_CGROUP_CPUACCT=y
   CONFIG_MEMCG=y
   CONFIG_CGROUP_SCHED=y
   CONFIG_OVERLAY_FS=y
   CONFIG_VETH=y
   CONFIG_BRIDGE=y
   CONFIG_BRIDGE_NETFILTER=y
   CONFIG_NETFILTER_XT_MATCH_ADDRTYPE=y
   CONFIG_NETFILTER_XT_MATCH_CONNTRACK=y
   CONFIG_NF_NAT=y
   CONFIG_NF_NAT_IPV4=y
   CONFIG_IP_NF_IPTABLES=y
   CONFIG_IP_NF_FILTER=y
   CONFIG_IP_NF_NAT=y
   CONFIG_IP_NF_TARGET_MASQUERADE=y
   CONFIG_DEVPTS_MULTIPLE_INSTANCES=y
   CONFIG_TMPFS_POSIX_ACL=y
   CONFIG_TMPFS_XATTR=y
   '@ | Set-Content -Encoding Ascii <device build workspace>\droidspaces_v4.fragment
   ```
3. **Merge Fragment, Resolve Dependencies & Compile `Image.gz` (WSL2 Ubuntu):**
   ```bash
   export PATH="/root/kernel_build/clang-r416183b/bin:$PATH"
   cd /root/kernel_build/kernel_sony_sdm660

   ./scripts/kconfig/merge_config.sh -m -O out out/.config /mnt/c/Users/user/Desktop/ROOT/droidspaces_v4.fragment
   make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
   make -j$(nproc) O=out ARCH=arm64 SUBARCH=arm64 LLVM=1 LLVM_IAS=1 Image.gz

   cp out/arch/arm64/boot/Image.gz /mnt/c/Users/user/Desktop/ROOT/Image.gz_v4
   ```
4. **Repack with Magisk `30.7` Ramdisk + Appended DTB and Flash `boot_a` (Windows PowerShell):**
   ```powershell
   wsl -d Ubuntu -u root -- python3 /mnt/c/Users/user/Desktop/ROOT/repack_v4.py
   adb reboot bootloader
   fastboot flash boot_a <device build workspace>\boot_discovery_droidspaces_magisk30700_v4.img
   fastboot --set-active=a
   fastboot reboot
   ```
5. **On-Device Kernel & Root Verification:**
   ```bash
   adb shell su -c "uname -a; su -v; zcat /proc/config.gz | grep -E 'CONFIG_(SYSVIPC|POSIX_MQUEUE|MEMCG|CGROUP_PIDS|NAMESPACES|USER_NS|PID_NS|NET_NS|BRIDGE|VETH|OVERLAY_FS)='"
   ```
   * **Kernel Banner:** `Linux localhost 4.19.325-cip137-st21-perf-g1cb86c03da01-dirty #5 SMP PREEMPT Sat Dec 5 21:34:24 CST 2026 aarch64 Toybox`
   * **Magisk Root:** `30.7:MAGISKSU`

---

## 4. Post-Boot Steps Completed (Droidspaces, Termux & Termux:X11)

1. **Installed Android Companion Apps:**
   * Installed **Droidspaces** (`com.droidspaces.app` `v7.2.0`, daemon mode active on `@droidspaces`; host check `requirements_met=1`).
   * Installed **Termux** (`com.termux`, `uid=10158`) and **Termux:X11** (`com.termux.x11`, `uid=10159`).
2. **Resolved Sparse Image Mount Failure (`DIRECTORY` Mode):**
   * Initial container creation using an 8 GB `rootfs.img` failed at `[SPARSE] Mounting sparse image (Minimal loop,rw)... Error: Failed to mount sparse image` due to `CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y` on `/data`.
   * Re-created the container from `/sdcard/Download/Debian-13-GNU-Linux-Trixie-XFCE-Droidspaces-developers-aarch64-20261129-4b180b41.tar.xz` (`608 MB`) using **Directory** storage mode (`use_sparse_image=0`).
3. **Configured Container (`/data/local/Droidspaces/Containers/Debian13_Trixie_XFCE/container.config`):**
   * `rootfs_path=/data/local/Droidspaces/Containers/Debian13_Trixie_XFCE/rootfs`
   * `net_mode=nat` (`static_nat_ip=172.28.48.192`, `dns_servers=1.1.1.1`)
   * `enable_gpu_mode=1` (**GPU 存取** enabled; exposes `/dev/kgsl-3d0` with `root:droidspaces-gpu` permissions inside the container)
   * `enable_x11=1`, `enable_virgl=1`, `enable_pulseaudio=1`, `enable_android_storage=1`
4. **Completed VirGL & XFCE Display DPI Setup:**
   * Installed `virglrenderer-android` in Termux so `virgl_test_server_android` renders `DISPLAY=:5` to Termux:X11.
   * Removed incompatible Linux `teamviewer` package from Debian 13 and scaled XFCE UI for mobile/iPad readability (`DPI=144`, `xfwm4` theme `Default-xhdpi`).

---

## 5. Remote Access & Headless Server Guard Automation (TeamViewer Host + `backlight_guard.sh`)

### A. Purpose (`目的`)
Enable reliable external remote control from an **iPad** (via TeamViewer Remote Control) into the Xperia XA2 Ultra's Debian 13 XFCE desktop without:
1. Pressing the hardware power button (which triggers `goToSleep()`, halting SurfaceFlinger rendering and freezing/blacking out TeamViewer).
2. Leaving the IPS LCD backlight powered on (causing heat, battery drain, and screen wear).
3. Accidental physical touchscreen taps hitting the Android Home button (which forces LineageOS Launcher back to portrait mode and breaks landscape remote viewing).
4. Manual confirmation prompts on screen-cast permission dialogs or losing normal hardware power/camera button functionality when using the phone locally.

### B. Architecture & Working Principles (`原理`)
1. **Android-Level Screen Capture & Unattended Permissions:**
   * Runs **TeamViewer Host** (`com.teamviewer.host.market`) + **TeamViewer Universal Add-On** (`com.teamviewer.quicksupport.addon.universal`) natively on Android to capture `Termux:X11` via `MediaProjection` and inject remote pointer/keyboard events via `AccessibilityService`.
   * Bypassed Android Restricted Settings (`ACCESS_RESTRICTED_SETTINGS allow`), whitelisted both packages from Doze (`cmd deviceidle whitelist`), and permanently pre-authorized screen casting (`PROJECT_MEDIA allow` & `SYSTEM_ALERT_WINDOW allow`).
2. **Zero-Backlight WakeLock (`WakeLock` + Sysfs Backlight Control):**
   * Writing `0` to `/sys/class/leds/lcd-backlight/brightness` cuts power to the IPS LCD backlight completely while keeping SurfaceFlinger actively rendering frames for TeamViewer.
   * Writing `tv_awake` to `/sys/power/wake_lock` prevents CPU and Wi-Fi/cellular deep sleep during headless operation without hijacking the standard hardware Power button (`KEY_POWER`).
3. **Kernel-Level Exclusive Touchscreen Lock (`EVIOCGRAB` via `/data/adb/touch_grab`):**
   * On Xperia XA2 Ultra (`discovery`), hardware buttons map to `/dev/input/event3` (`gpio-keys`, full camera shutter press = `0001 02fe 00000001`, half-press focus = `KEY_CAMERA_FOCUS`) and the touchscreen controller maps to `/dev/input/event4` (`synaptics_dsx`).
   * Because Android's `InputReader` holds an open file descriptor to `/dev/input/event4` from boot, renaming or changing file permissions cannot stop touch events. Instead, a statically compiled ARM64 C binary (`/data/adb/touch_grab`) opens `/dev/input/event4` (`O_RDWR`) and issues `ioctl(fd, EVIOCGRAB, 1)`.
   * `EVIOCGRAB` gives `touch_grab` exclusive kernel-level ownership of `event4`, completely blocking all physical finger touches and bottom Home-bar gestures while leaving TeamViewer's software `AccessibilityService` input injection 100% functional.
4. **Hardware Shutter State Machine & Orientation Watchdog (`/data/adb/service.d/backlight_guard.sh`):**
   * Runs automatically at boot via Magisk `service.d` (`root:root`, `0755`), listening to `/dev/input/event3` via `getevent`.
   * **Camera App Exemption:** Queries `dumpsys window` (`mCurrentFocus` / `mFocusedApp`); if a camera app is in the foreground, all shutter presses pass through untouched for normal photography.
   * **Orientation Watchdog:** A lightweight background loop checks every 2 seconds while `brightness == 0` and enforces `accelerometer_rotation=0` + `user_rotation=1` (landscape) so iPad remote sessions remain full-width landscape.

### C. Core Functions (`功能總覽`)
| Trigger / State | Action Executed by `backlight_guard.sh` | Resulting Behavior |
| :--- | :--- | :--- |
| **Double-press full camera shutter** (`02fe` within 1s, outside Camera app) | Acquires `tv_awake` WakeLock -> Sets landscape (`user_rotation=1`) -> Launches `/data/adb/touch_grab /dev/input/event4 &` -> Sets `brightness=0` | Enters **Headless Remote Mode**: LCD backlight off, physical touch & Home key 100% locked, landscape locked for iPad TeamViewer. |
| **Single-press full camera shutter** (while `brightness == 0`) | Kills `touch_grab` -> Sets `brightness=120` -> Releases `tv_awake` WakeLock -> Sets portrait (`user_rotation=0`) | Exits to **Local Phone Mode**: Screen lights up immediately, physical touch restored, portrait orientation restored. |
| **Single-press full camera shutter** (inside Camera app) | Ignored by script | Normal half-press autofocus and full-press photo capture. |
| **Hardware Power Button (`KEY_POWER`)** | Untouched by script | Retains native Android lock/sleep screen and long-press reboot/power menu. |

### D. Deployed Files & Verification Commands
* **Exclusive Touch Grabber Binary (`/data/adb/touch_grab`):**
  ```c
  #include <stdio.h>
  #include <fcntl.h>
  #include <unistd.h>
  #include <sys/ioctl.h>
  #include <linux/input.h>

  int main(int argc, char **argv) {
      if (argc < 2) return 1;
      int fd = open(argv[1], O_RDWR);
      if (fd < 0) { perror("open_failed"); return 1; }
      if (ioctl(fd, EVIOCGRAB, 1) < 0) { perror("ioctl_failed"); return 1; }
      pause();
      return 0;
  }
  ```
* **Magisk Boot Service Script:** `/data/adb/service.d/backlight_guard.sh` (`chown root:root`, `chmod 755`).
* **Verify Active Guard & Touch Grab Processes (PowerShell):**
  ```powershell
  adb shell "su -c 'ps -ef | grep -E "getevent|touch_grab"'"
  ```
* **Emergency Manual Touch Unlock (PowerShell):**
  ```powershell
  adb shell "su -c 'killall touch_grab; echo 120 > /sys/class/leds/lcd-backlight/brightness'"
  ```

---

## 6. Essential Commands Reference

### A. Verify Adreno 508 VirGL Hardware Acceleration (Run Inside Debian XFCE Terminal)
```bash
ls -l /dev/kgsl-3d0
glxinfo -B | grep -E "OpenGL vendor|OpenGL renderer"
```
Expected renderer: `virgl` (backed by Adreno 508 rather than `llvmpipe`).

### B. Container Shell & XFCE DPI Scaling Commands
* **Enter container shell via ADB:**
  ```bash
  adb shell su -c "/data/local/Droidspaces/bin/droidspaces -n Debian13_Trixie_XFCE enter root"
  ```
* **Adjust XFCE Font DPI & HiDPI Window Theme (Inside Debian Terminal):**
  ```bash
  xfconf-query -c xsettings -p /Xft/DPI -s 144
  xfconf-query -c xfwm4 -p /general/theme -s "Default-xhdpi"
  ```
* **Check `xfce-autostart.service` logs inside container:**
  ```bash
  /data/local/Droidspaces/bin/droidspaces -n Debian13_Trixie_XFCE run "systemctl status xfce-autostart.service --no-pager; journalctl -u xfce-autostart.service -n 25 --no-pager"
  ```

### C. Android TeamViewer Unattended & Permission Commands (PowerShell)
```powershell
adb shell "su -c 'appops set com.teamviewer.quicksupport.addon.universal ACCESS_RESTRICTED_SETTINGS allow'"
adb shell "su -c 'cmd appops set --user 0 com.teamviewer.host.market PROJECT_MEDIA allow'"
adb shell "su -c 'cmd appops set --user 0 com.teamviewer.host.market SYSTEM_ALERT_WINDOW allow'"
adb shell "su -c 'cmd deviceidle whitelist +com.teamviewer.host.market'"
adb shell "su -c 'cmd deviceidle whitelist +com.teamviewer.quicksupport.addon.universal'"
```

### D. Optional Host Cleanup / Archival (Run in Windows PowerShell)
Archive the final `v4` kernel `.config` to your workspace backup folder:
```powershell
wsl -d Ubuntu -u root -- cp /root/kernel_build/kernel_sony_sdm660/out/.config /mnt/c/Users/user/Desktop/ROOT/discovery_4.19.325_droidspaces_v4.config
```

