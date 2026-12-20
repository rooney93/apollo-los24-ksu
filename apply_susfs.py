import pathlib

def patch_mount_h():
    p = pathlib.Path("include/linux/mount.h")
    txt = p.read_text()
    if "susfs_mnt_id_backup" in txt:
        print("include/linux/mount.h already patched by --fuzz=3")
        return
    target = "struct vfsmount {"
    idx = txt.find(target)
    assert idx != -1, "struct vfsmount not found"
    end = txt.find("void *data;", idx)
    assert end != -1, "void *data; in struct vfsmount not found"
    ins = """#ifdef CONFIG_KSU_SUSFS
\tu64 susfs_mnt_id_backup;
#endif
\t"""
    p.write_text(txt[:end] + ins + txt[end:])
    print("Patched: include/linux/mount.h")

def patch_task_mmu():
    p = pathlib.Path("fs/proc/task_mmu.c")
    txt = p.read_text()
    if "susfs_def.h" in txt:
        print("fs/proc/task_mmu.c already patched by --fuzz=3")
        return
    needle = "#include <linux/mm_inline.h>"
    assert needle in txt, "mm_inline.h not found in task_mmu.c"
    rep = needle + """
#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
#include <linux/susfs_def.h>
#endif"""
    p.write_text(txt.replace(needle, rep, 1))
    print("Patched: fs/proc/task_mmu.c")

def patch_namespace():
    p = pathlib.Path("fs/namespace.c")
    txt = p.read_text()

    if "susfs_mnt_id_ida" not in txt:
        h1_needle = '#include "pnode.h"\n#include "internal.h"'
        assert h1_needle in txt, '#include "internal.h" not found in fs/namespace.c'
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

#define CL_ZYGOTE_COPY_MNT_NS BIT(24) /* used by copy_mnt_ns() */
#define CL_COPY_MNT_NS BIT(25) /* used by copy_mnt_ns() */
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

    # Hunk 7: vfs_create_mount -> alloc_vfsmnt(fc->source ?: "none")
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
    assert h7_old in txt, 'alloc_vfsmnt(fc->source ?: "none") not found in fs/namespace.c'
    txt = txt.replace(h7_old, h7_new, 1)

    # Hunk 9: clone_mnt -> alloc_vfsmnt(old->mnt_devname)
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
    assert h9_old in txt, "alloc_vfsmnt(old->mnt_devname) not found in fs/namespace.c"
    txt = txt.replace(h9_old, h9_new, 1)

    if "susfs_last_fake_mnt_id" not in txt:
        h10_old = """\tmnt->mnt.mnt_root = dget(root);
\tmnt->mnt_mountpoint = mnt->mnt.mnt_root;
\tmnt->mnt_parent = mnt;"""
        h10_new = h10_old + """

#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
\tif (likely(is_current_zygote_domain) && !(flag & CL_ZYGOTE_COPY_MNT_NS)) {
\t\tmnt->mnt.susfs_mnt_id_backup = mnt->mnt_id;
\t\tmnt->mnt_id = current->susfs_last_fake_mnt_id++;
\t}
#endif"""
        assert h10_old in txt, "mnt->mnt_parent = mnt not found in fs/namespace.c"
        txt = txt.replace(h10_old, h10_new, 1)

    p.write_text(txt)
    print("Patched: fs/namespace.c cleanly!")

patch_mount_h()
patch_task_mmu()
patch_namespace()
print("All SUSFS 4.19 reject fixes applied cleanly!")

