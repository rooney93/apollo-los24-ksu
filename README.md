# Xiaomi Mi 10T / Mi 10T Pro / Redmi K30S Ultra (`apollon`) — LineageOS 24 Custom Kernel & SUSFS WebUI

Custom `4.19` Linux kernel with **KernelSU Next** and **SUSFS v1.5.5** integrated directly into the source for **LineageOS 24 (Android 17)**, paired with a custom **19-language SUSFS WebUI companion module** for automated root hiding, system property spoofing, and Custom ROM trace masking.

---

## 📱 Supported Devices
* **Xiaomi Mi 10T** (`M2007J3SY`)
* **Xiaomi Mi 10T Pro** (`M2007J3SG`)
* **Redmi K30S Ultra** (`M2007J3SC`)
* **Codename:** `apollo` / `apollon` (`sm8250`)
* **Target ROM:** LineageOS 24.0 (`4.19` kernel)

---

## ⬇️ Downloads
All pre-built kernel packages, the KernelSU Next Manager APK, and the SUSFS WebUI companion module are available on the **[GitHub Releases](https://github.com/rooney93/apollo-los24-ksu/releases)** page:

* **`apollo-los24-ksu-next-susfs.zip`** *(Recommended)* — KernelSU Next + SUSFS v1.5.5 integrated kernel for full root hiding & banking app compatibility (Revolut, etc.).
* **`apollo-los24-ksu-next-only.zip`** — Clean KernelSU Next kernel without SUSFS patches for users who only need standard root access.
* **`ksu_module_susfs-4.19-webui.zip`** — Custom SUSFS companion module with a 19-language WebUI and automated boot persistence (`post-fs-data.d` & `service.d`).
* **`KernelSU_Next_v3.4.2_33355-release.apk`** — Matching KernelSU Next Manager app.

---

## ✨ Custom SUSFS WebUI Features (`v1.5.5-Rooney`)
Built specifically for `4.19` SUSFS kernels and LineageOS 24, supporting **19 languages** (English, Hungarian, Serbian, Croatian, German, French, Spanish, Portuguese, Italian, Russian, Polish, Turkish, Arabic, Simplified Chinese, Traditional Chinese, Japanese, Korean, Hindi, Indonesian):

* **Dynamic `-dirty` Removal (`+boot`):** Automatically strips `-dirty` suffixes from `uname -r` while preserving your current kernel build date.
* **Mount & Kernel Loop Hiding (`+boot`):** Masks `/data/adb`, `/debug_ramdisk`, `/system/addon.d`, and KernelSU `/proc/fs/jbd2/loop*` / `ext4/loop*` traces.
* **LineageOS & SEPolicy / VINTF Sanitization (`+boot`):**
  * Removes `ro.lineage.*` and `ro.modversion` properties from memory.
  * Hides LineageOS overlay files and `addon.d` scripts.
  * Dynamically filters `lineage` strings out of `vendor_sepolicy.cil`, `vendor_file_contexts`, `system_ext_sepolicy.cil`, and `compatibility_matrix.device.xml` via clean bind-mounts.
* **Boot, Xiaomi & Build Property Guard (`+boot`):**
  * Spoofs bootloader lock state (`verifiedbootstate=green`, `flash.locked=1`, `vbmeta.device_state=locked`, `ro.secureboot.lockstate=locked`).
  * Masks developer options, ADB debuggable flags, recovery bootmode, and `ro.boot.veritymode` / `ro.boot.selinux`.
  * Sanitizes `/proc/cmdline` via `ksu_susfs set_cmdline_or_bootconfig`.
* **Global Module-Mount Scanner (`PID 1`):** Lists and auto-hides external module mounts from `/proc/1/mountinfo` with delayed boot persistence.

---

## 🚀 Quick Installation & Setup (Banking Apps / Play Integrity)

1. **Backup:** Always make a backup of your current `boot.img` before flashing.
2. **Flash Kernel:** Boot into Recovery and flash **`apollo-los24-ksu-next-susfs.zip`**, then reboot to system.
3. **Install Manager & WebUI Module:**
   * Install **`KernelSU_Next_v3.4.2_33355-release.apk`**.
   * Open KernelSU Next -> **Modules** -> **Install from storage** -> select **`ksu_module_susfs-4.19-webui.zip`** and reboot.
4. **Configure SUSFS WebUI:**
   * Open KernelSU Next -> **Modules** -> tap **Open / WebUI** on the SUSFS module.
   * Tap the green **`(+boot)`** buttons (`Remove -dirty`, `Hide Mounts & Loops`, `LineageOS & SEPolicy Fix`, `Boot, Xiaomi & Prop Guard`) to write persistent boot scripts.
   * Reboot once more.
5. **Play Integrity & Banking Apps (Revolut, etc.):**
   * Pair with **TrickyStore** (with a valid keybox) and **Play Integrity Fork**.
   * In KernelSU Next -> **Settings**, keep **Umount modules** enabled (enabled by default for non-root apps).
   * Hide root/manager apps from banking apps using **Hide My Applist** if needed.

---

## 🔄 Updating LineageOS (OTA)
* When you install a LineageOS OTA update, it overwrites the `boot` partition with the stock LineageOS kernel.
* Simply re-flash **`apollo-los24-ksu-next-susfs.zip`** in recovery after the OTA update—your KernelSU Next modules and SUSFS WebUI boot scripts will remain intact.

---

## 🙏 Credits & Disclaimer
* **KernelSU Next** & **simonpunk** for SUSFS (`4.19` kernel patches).
* Custom integration, automation scripts, and 19-language WebUI by **`-=Rooney=-`**.
* *Disclaimer: Use at your own risk. Always keep a backup of your stock `boot.img`.*
