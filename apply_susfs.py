import pathlib

def add_kconfig():
    kc = pathlib.Path("drivers/kernelsu/Kconfig")
    txt = kc.read_text()
    susfs_kconfig = """
menu "SUSFS"
config KSU_SUSFS
    bool "KernelSU addon SUSFS"
    depends on KSU
    default y

config KSU_SUSFS_HAS_MAGIC_MOUNT
    bool "Enable to hide magic mount"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_SUS_PATH
    bool "Enable to hide suspicious path"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_SUS_MOUNT
    bool "Enable to hide suspicious mounts"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_AUTO_ADD_SUS_KSU_DEFAULT_MOUNT
    bool "Enable to hide KSU default mounts automatically"
    depends on KSU_SUSFS_SUS_MOUNT
    default y

config KSU_SUSFS_AUTO_ADD_SUS_BIND_MOUNT
    bool "Enable to hide suspicious bind mounts automatically"
    depends on KSU_SUSFS_SUS_MOUNT
    default y

config KSU_SUSFS_SUS_KSTAT
    bool "Enable to spoof suspicious kstat"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_TRY_UMOUNT
    bool "Enable to use ksu try_umount"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_AUTO_ADD_TRY_UMOUNT_FOR_BIND_MOUNT
    bool "Enable to add bind mounts to ksu try_umount automatically"
    depends on KSU_SUSFS_TRY_UMOUNT
    default y

config KSU_SUSFS_SPOOF_UNAME
    bool "Enable to spoof uname"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_ENABLE_LOG
    bool "Enable logging susfs log to kernel"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS
    bool "Enable to automatically hide ksu and susfs symbols from /proc/kallsyms"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
    bool "Enable to spoof /proc/bootconfig or /proc/cmdline"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_OPEN_REDIRECT
    bool "Enable to redirect a path to be opened with another path"
    depends on KSU_SUSFS
    default y

config KSU_SUSFS_SUS_SU
    bool "Enable SUS-SU in runtime"
    depends on KSU_SUSFS && KSU_WITH_KPROBES
    default n
endmenu
"""
    if "config KSU_SUSFS\n" not in txt:
        idx = txt.rfind("endmenu")
        assert idx != -1
        kc.write_text(txt[:idx] + susfs_kconfig + "\n" + txt[idx:])
        print("Patched: drivers/kernelsu/Kconfig")

def patch_mount_h():
    p = pathlib.Path("include/linux/mount.h")
    txt = p.read_text()
    if "susfs_mnt_id_backup" in txt:
        return
    idx = txt.find("struct vfsmount {")
    end = txt.find("void *data;", idx)
    assert idx != -1 and end != -1
    ins = "#ifdef CONFIG_KSU_SUSFS\n\tu64 susfs_mnt_id_backup;\n#endif\n\t"
    p.write_text(txt[:end] + ins + txt[end:])
    print("Patched: include/linux/mount.h")

def patch_task_mmu():
    p = pathlib.Path("fs/proc/task_mmu.c")
    txt = p.read_text()
    if "susfs_def.h" in txt:
        return
    needle = "#include <linux/mm_inline.h>"
    assert needle in txt
    rep = needle + "\n#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n#include <linux/susfs_def.h>\n#endif"
    p.write_text(txt.replace(needle, rep, 1))
    print("Patched: fs/proc/task_mmu.c")

def patch_namespace():
    p = pathlib.Path("fs/namespace.c")
    txt = p.read_text()

    if "susfs_mnt_id_ida" not in txt:
        h1_needle = '#include "pnode.h"\n#include "internal.h"'
        assert h1_needle in txt
        h1_rep = '''#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)
#include <linux/susfs_def.h>
#endif

#include "pnode.h"
#include "internal.h"

#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
extern bool susfs_is_current_ksu_domain(void);
extern bool susfs_is_current_zygote_domain(void);

static DEFINE_IDA(susfs_mnt_id_ida);
static DEFINE_IDA(susfs_mnt_group_ida);

#define CL_ZYGOTE_COPY_MNT_NS BIT(24)
#define CL_COPY_MNT_NS BIT(25)
#endif

#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_KSU_DEFAULT_MOUNT
extern void susfs_auto_add_sus_ksu_default_mount(const char __user *to_pathname);
bool susfs_is_auto_add_sus_ksu_default_mount_enabled = true;
#endif
#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_BIND_MOUNT
extern int susfs_auto_add_sus_bind_mount(const char *pathname, struct path *path_target);
bool susfs_is_auto_add_sus_bind_mount_enabled = true;
#endif
#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_TRY_UMOUNT_FOR_BIND_MOUNT
extern void susfs_auto_add_try_umount_for_bind_mount(struct path *path);
bool susfs_is_auto_add_try_umount_for_bind_mount_enabled = true;
#endif'''
        txt = txt.replace(h1_needle, h1_rep, 1)

    h7_old = '\tmnt = alloc_vfsmnt(fc->source ?: "none");'
    h7_new = """#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
\tif (unlikely(susfs_is_current_ksu_domain())) {
\t\tmnt = alloc_vfsmnt(fc->source ?: "none", true, 0);
\t\tgoto bypass_orig_flow;
\t}
\tmnt = alloc_vfsmnt(fc->source ?: "none", false, 0);
bypass_orig_flow:
#else
\tmnt = alloc_vfsmnt(fc->source ?: "none");
#endif"""
    assert h7_old in txt
    txt = txt.replace(h7_old, h7_new, 1)

    h9_old = "\tmnt = alloc_vfsmnt(old->mnt_devname);"
    h9_new = """#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
\tbool is_current_ksu_domain = susfs_is_current_ksu_domain();
\tbool is_current_zygote_domain = susfs_is_current_zygote_domain();

\tif (unlikely(is_current_ksu_domain)) {
\t\tif (!(flag & CL_COPY_MNT_NS)) {
\t\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, 0);
\t\t\tgoto bypass_orig_flow;
\t\t}
\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, old->mnt_id);
\t\tif (mnt) {
\t\t\tmnt->mnt.susfs_mnt_id_backup = DEFAULT_SUS_MNT_ID_FOR_KSU_PROC_UNSHARE;
\t\t}
\t\tgoto bypass_orig_flow;
\t}
\tif (likely(is_current_zygote_domain) && (old->mnt_id >= DEFAULT_SUS_MNT_ID)) {
\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, 0);
\t\tgoto bypass_orig_flow;
\t}
\tif ((flag & CL_COPY_MNT_NS) && (old->mnt_id >= DEFAULT_SUS_MNT_ID)) {
\t\tmnt = alloc_vfsmnt(old->mnt_devname, true, 0);
\t\tgoto bypass_orig_flow;
\t}
\tmnt = alloc_vfsmnt(old->mnt_devname, false, 0);
bypass_orig_flow:
#else
\tmnt = alloc_vfsmnt(old->mnt_devname);
#endif"""
    assert h9_old in txt
    txt = txt.replace(h9_old, h9_new, 1)

    if "susfs_last_fake_mnt_id" not in txt:
        h10_old = "\tmnt->mnt.mnt_root = dget(root);\n\tmnt->mnt_mountpoint = mnt->mnt.mnt_root;\n\tmnt->mnt_parent = mnt;"
        h10_new = h10_old + "\n\n#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n\tif (likely(is_current_zygote_domain) && !(flag & CL_ZYGOTE_COPY_MNT_NS)) {\n\t\tmnt->mnt.susfs_mnt_id_backup = mnt->mnt_id;\n\t\tmnt->mnt_id = current->susfs_last_fake_mnt_id++;\n\t}\n#endif"
        assert h10_old in txt
        txt = txt.replace(h10_old, h10_new, 1)

    p.write_text(txt)
    print("Patched: fs/namespace.c")

def patch_ksu_bridge():
    init_p = pathlib.Path("drivers/kernelsu/core/init.c")
    init_txt = init_p.read_text()
    if "susfs_init();" not in init_txt:
        init_txt = "#ifdef CONFIG_KSU_SUSFS\n#include <linux/stat.h>\n#include <linux/susfs.h>\n#endif\n" + init_txt
        target = "\tksu_supercalls_init();"
        rep = target + "\n#ifdef CONFIG_KSU_SUSFS\n\tsusfs_init();\n#endif"
        assert target in init_txt
        init_txt = init_txt.replace(target, rep, 1)
        init_p.write_text(init_txt)
        print("Patched: drivers/kernelsu/core/init.c")

    disp_p = pathlib.Path("drivers/kernelsu/supercall/dispatch.c")
    disp_txt = disp_p.read_text()
    if "ksu_handle_susfs_ioctl" not in disp_txt:
        decl = "#ifdef CONFIG_KSU_SUSFS\nextern int ksu_handle_susfs_ioctl(unsigned int cmd, void __user *argp, long *ret);\n#endif\n"
        disp_txt = disp_txt.replace("long ksu_supercall_handle_ioctl(", decl + "\nlong ksu_supercall_handle_ioctl(", 1)
        hook = "#ifdef CONFIG_KSU_SUSFS\n\tif (cmd >= 0x55550 && cmd <= 0x60000) {\n\t\tlong sus_ret = 0;\n\t\tif (ksu_handle_susfs_ioctl(cmd, argp, &sus_ret))\n\t\t\treturn sus_ret;\n\t}\n#endif\n"
        needle = "\tfor (i = 0; ksu_ioctl_handlers[i].handler; i++) {"
        assert needle in disp_txt
        disp_txt = disp_txt.replace(needle, hook + needle, 1)
        disp_p.write_text(disp_txt)
        print("Patched: drivers/kernelsu/supercall/dispatch.c")

    p = pathlib.Path("drivers/kernelsu/extras.c")
    txt = p.read_text()
    bridge = pathlib.Path("../susfs_bridge.c").read_text()
    if "susfs_is_current_ksu_domain" not in txt:
        p.write_text(txt + "\n" + bridge)
        print("Patched: drivers/kernelsu/extras.c")

    sys_p = pathlib.Path("kernel/sys.c")
    sys_txt = sys_p.read_text()
    if "ksu_handle_susfs_prctl" not in sys_txt:
        decl = "#ifdef CONFIG_KSU_SUSFS\nextern int ksu_handle_susfs_prctl(int option, unsigned long arg2, unsigned long arg3, unsigned long arg4, unsigned long arg5);\n#endif\n"
        sys_txt = sys_txt.replace("SYSCALL_DEFINE5(prctl,", decl + "\nSYSCALL_DEFINE5(prctl,", 1)
        hook = "#ifdef CONFIG_KSU_SUSFS\n\tif (ksu_handle_susfs_prctl(option, arg2, arg3, arg4, arg5))\n\t\treturn 0;\n#endif\n"
        sys_txt = sys_txt.replace("SYSCALL_DEFINE5(prctl, int, option, unsigned long, arg2, unsigned long, arg3,\n\t\tunsigned long, arg4, unsigned long, arg5)\n{", "SYSCALL_DEFINE5(prctl, int, option, unsigned long, arg2, unsigned long, arg3,\n\t\tunsigned long, arg4, unsigned long, arg5)\n{\n" + hook, 1)
        assert "ksu_handle_susfs_prctl(option" in sys_txt, "prctl not patched in kernel/sys.c"
        sys_p.write_text(sys_txt)
        print("Patched: kernel/sys.c (wired SUSFS prctl handler)")


add_kconfig()
patch_mount_h()
patch_task_mmu()
patch_namespace()
patch_ksu_bridge()
print("All SUSFS 4.19 patches and KSU bridge functions applied!")
