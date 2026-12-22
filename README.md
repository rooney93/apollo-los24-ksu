# Xiaomi Mi 10T / Mi 10T Pro / Redmi K30S Ultra (`apollon`) — LineageOS 24 KernelSU Next & SUSFS

Custom **Linux 4.19** kernels with **KernelSU Next** and **SUSFS v1.5.5** support, paired with an all-in-one, **19-language SUSFS WebUI** companion module designed specifically for **LineageOS 24 (Android 17)** on the Qualcomm SM8250 (`apollo` / `apollon`) platform.

---

## Supported Devices

* **Xiaomi Mi 10T** (`M2007J3SY`)
* **Xiaomi Mi 10T Pro** (`M2007J3SG`)
* **Redmi K30S Ultra** (`M2007J3SC`)

---

## Downloads

All prebuilt kernel flashables, KernelSU Next Manager APK, and the latest WebUI companion module are available on the **[GitHub Releases](https://github.com/rooney93/apollo-los24-ksu/releases)** page:

1. **KernelSU Next + SUSFS Kernel (`.zip`)** — *Recommended* if you want full kernel-level root hiding & banking app compatibility (Revolut, etc.).
2. **KernelSU Next Only Kernel (`.zip`)** — Clean KernelSU Next integration without SUSFS patches for users who only need standard root access.
3. **SUSFS WebUI Companion Module (`ksu_module_susfs-4.19-webui.zip`)** — Automated root-hiding & spoofing WebUI module (for the SUSFS kernel variant).

---

## SUSFS WebUI Features

The companion module provides a modern, mobile-friendly WebUI (`19 languages` with automatic language memory) that writes persistent boot scripts to `/data/adb/post-fs-data.d/susfs_custom.sh` and `/data/adb/service.d/susfs_custom.sh`:

* **Dynamic `-dirty` Removal (`set_uname`):** Automatically strips `-dirty` suffixes from the active kernel release string.
* **Mount & Kernel Loop Hiding (`add_sus_mount` / `add_sus_path`):** Masks `/data/adb`, `/debug_ramdisk`, `/system/addon.d`, and `/proc/fs/jbd2/loop*` / `ext4/loop*` traces.
* **One-Tap Custom VBMeta Digest & Public Key Manager:** Automatically reads your specific device/ROM `ro.boot.vbmeta.digest` and `ro.boot.vbmeta.public_key_digest` values (`Fill Current Keys`) and saves them to boot (`Save VBMeta Keys (+boot)`) with zero manual file editing.
* **LineageOS & SEPolicy/VINTF Cleanup:** Safely deletes `ro.lineage.*` and `ro.modversion` properties from memory, hides LineageOS overlays, and filters `lineage` strings from `vendor` and `system_ext` SEPolicy/VINTF files.
* **Bootloader, Xiaomi & Prop Guard:** Spoofs `verifiedbootstate=green`, `flash.locked=1`, `vbmeta.device_state=locked`, `ro.secureboot.lockstate=locked`, `veritymode=enforcing`, `selinux=enforcing`, `warranty_bit=0`, and developer mode properties.
* **Global Module Mount Detector (`PID 1`):** Lists and hides active external module mounts (`add_sus_mount` / `add_sus_path`) directly from the UI.

---

## Quick Setup Guide (Banking Apps & Play Integrity)

1. **Flash the Kernel:** Reboot to recovery and flash the **KernelSU Next + SUSFS** kernel `.zip`.
2. **Install the Manager & WebUI Module:** Install the KernelSU Next Manager APK, open **Modules -> Install from storage**, select `ksu_module_susfs-4.19-webui.zip`, and reboot.
3. **Configure SUSFS WebUI:**
   * Open **KernelSU Next -> Modules -> SUSFS WebUI**.
   * Tap the green quick-protection `(+boot)` buttons (`Remove -dirty`, `Hide Mounts & Loops`, `LineageOS & SEPolicy Fix`, `Boot, Xiaomi & Prop Guard`).
   * *(Recommended)* Under **Custom VBMeta Digest & Public Key**, tap **Fill Current Keys** followed by **Save VBMeta Keys (+boot)**.
   * Reboot once to apply all `post-fs-data` rules.
4. **Play Integrity & Keybox:** Pair with **TrickyStore** (valid keybox) + **Play Integrity Fork** (or **AlwaysStrong**) for full Device/Strong Play Integrity and banking app support.

---

## After a LineageOS OTA Update

1. Re-flash the **KernelSU Next + SUSFS** kernel `.zip` in recovery.
2. Open **SUSFS WebUI**, tap **Delete Boot Script**, re-apply the green `(+boot)` buttons, tap **Fill Current Keys -> Save VBMeta Keys (+boot)** to capture the new build's VBMeta hashes, and reboot.

---

### 🛡️ Recommended Companion Module: RKP & Keybox Monitor
Want to monitor your active `keybox.xml` / RKP expiration date, detect the certificate vendor (Xiaomi, OnePlus, Google, etc.), check Google CRL revocation status, and receive automatic Android notifications before your keybox expires or Play Integrity drops?

👉 **[Check out RKP & Keybox Monitor (`rooney93/RKP-Keybox-Monitor`)](https://github.com/rooney93/RKP_Keybox_Monitor)** — works natively with KernelSU Next, KernelSU, APatch, and Magisk.

---

*Created by **-=Rooney=-***
