import pathlib

def patch_file(path_str, decl_code, call_anchor, call_code):
    p = pathlib.Path(path_str)
    text = p.read_text()
    if "CONFIG_KSU_MANUAL_HOOK" in text:
        print(f"Already patched: {path_str}")
        return
    lines = text.splitlines(keepends=True)
    inc_indices = [i for i, l in enumerate(lines) if l.startswith("#include")]
    last_inc = inc_indices[-1]
    lines.insert(last_inc + 1, "\n" + decl_code + "\n")
    text = "".join(lines)
    assert call_anchor in text, f"Call anchor not found in {path_str}"
    text = text.replace(call_anchor, call_anchor + "\n" + call_code, 1)
    p.write_text(text)
    print(f"Patched: {path_str}")

patch_file(
    "fs/exec.c",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
struct filename;
extern bool ksu_execveat_hook __read_mostly;
extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr,
\t\t\t       void *argv, void *envp, int *flags);
extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr,
\t\t\t\t\tvoid *argv, void *envp, int *flags);
#endif""",
    "if (IS_ERR(filename))\n\t\treturn PTR_ERR(filename);",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_execveat_hook))
\t\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);
\telse
\t\tksu_handle_execveat_sucompat(&fd, &filename, &argv, &envp, &flags);
#endif"""
)

patch_file(
    "fs/open.c",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user,
\t\t\t\tint *mode, int *flags);
#endif""",
    "SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)\n{",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);
#endif"""
)

patch_file(
    "fs/read_write.c",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
struct file;
extern bool ksu_vfs_read_hook __read_mostly;
extern int ksu_handle_vfs_read(struct file **file_ptr, char __user **buf_ptr,
\t\t\t       size_t *count_ptr, loff_t **pos);
#endif""",
    "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)\n{\n\tssize_t ret;",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_vfs_read_hook))
\t\tksu_handle_vfs_read(&file, &buf, &count, &pos);
#endif"""
)

patch_file(
    "fs/stat.c",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
#endif""",
    "unsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_stat(&dfd, &filename, &flags);
#endif"""
)

patch_file(
    "drivers/input/input.c",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_input_hook __read_mostly;
extern int ksu_handle_input_handle_event(unsigned int *type, unsigned int *code, int *value);
#endif""",
    "if (is_event_supported(type, dev->evbit, EV_MAX)) {",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\t\tif (unlikely(ksu_input_hook))
\t\t\tksu_handle_input_handle_event(&type, &code, &value);
#endif"""
)

p_sys = pathlib.Path("kernel/sys.c")
t_sys = p_sys.read_text()
if "ksu_handle_setresuid" not in t_sys:
    lines = t_sys.splitlines(keepends=True)
    last_inc = [i for i, l in enumerate(lines) if l.startswith("#include")][-1]
    lines.insert(last_inc + 1, "\n#ifdef CONFIG_KSU_MANUAL_HOOK\nextern int ksu_handle_setresuid(uid_t ruid, uid_t euid, uid_t suid);\n#endif\n")
    t_sys = "".join(lines)
    anchor_sys = "return __sys_setresuid(ruid, euid, suid);"
    assert anchor_sys in t_sys, "Anchor not found in kernel/sys.c"
    t_sys = t_sys.replace(anchor_sys, "#ifdef CONFIG_KSU_MANUAL_HOOK\n\t(void)ksu_handle_setresuid(ruid, euid, suid);\n#endif\n\t" + anchor_sys, 1)
    p_sys.write_text(t_sys)
    print("Patched: kernel/sys.c")

p_reb = pathlib.Path("kernel/reboot.c")
t_reb = p_reb.read_text()
if "ksu_handle_sys_reboot" not in t_reb:
    lines = t_reb.splitlines(keepends=True)
    last_inc = [i for i, l in enumerate(lines) if l.startswith("#include")][-1]
    lines.insert(last_inc + 1, "\n#ifdef CONFIG_KSU_MANUAL_HOOK\nextern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd, void __user **arg);\n#endif\n")
    magic_idx = next(i for i, l in enumerate(lines) if "LINUX_REBOOT_MAGIC1" in l)
    lines.insert(magic_idx, "#ifdef CONFIG_KSU_MANUAL_HOOK\n\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);\n#endif\n")
    p_reb.write_text("".join(lines))
    print("Patched: kernel/reboot.c")

p_ns = pathlib.Path("fs/namespace.c")
t_ns = p_ns.read_text()
if "int path_umount(" not in t_ns:
    backport_umount = """
#ifdef CONFIG_KSU
static int can_umount(const struct path *path, int flags)
{
\tstruct mount *mnt = real_mount(path->mnt);

\tif (flags & ~(MNT_FORCE | MNT_DETACH | MNT_EXPIRE | UMOUNT_NOFOLLOW))
\t\treturn -EINVAL;
\tif (!may_mount())
\t\treturn -EPERM;
\tif (path->dentry != path->mnt->mnt_root)
\t\treturn -EINVAL;
\tif (!check_mnt(mnt))
\t\treturn -EINVAL;
\tif (mnt->mnt.mnt_flags & MNT_LOCKED)
\t\treturn -EINVAL;
\tif (flags & MNT_FORCE && !capable(CAP_SYS_ADMIN))
\t\treturn -EPERM;
\treturn 0;
}

int path_umount(struct path *path, int flags)
{
\tstruct mount *mnt = real_mount(path->mnt);
\tint ret;

\tret = can_umount(path, flags);
\tif (!ret)
\t\tret = do_umount(mnt, flags);

\tdput(path->dentry);
\tmntput_no_expire(mnt);
\treturn ret;
}
#endif
"""
    p_ns.write_text(t_ns + backport_umount)
    print("Patched: fs/namespace.c (path_umount backport)")
