import pathlib, re

def patch_file(path_str, fn):
    p = pathlib.Path(path_str)
    assert p.exists(), f"Missing file: {path_str}"
    orig = p.read_text()
    new = fn(orig)
    assert new != orig, f"Failed to patch {path_str}"
    p.write_text(new)
    print(f"Patched: {path_str}")

def patch_exec(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr, void *argv, void *envp, int *flags);
extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr, void *argv, void *envp, int *flags);
#endif
"""
    txt = txt.replace("static int __do_execve_file(", decl + "\nstatic int __do_execve_file(", 1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (!IS_ERR(filename)) {
\t\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);
\t\tksu_handle_execveat_sucompat(&fd, &filename, &argv, &envp, &flags);
\t}
#endif
"""
    m = re.search(r"static int __do_execve_file\([^)]*\)\s*\{", txt)
    assert m, "__do_execve_file not found"
    body_start = m.end()
    m2 = re.search(r"\n\s*(if\s*\(|retval\s*=|files\s*=|check_unsafe_exec)", txt[body_start:])
    assert m2, "insertion point in __do_execve_file not found"
    ins = body_start + m2.start() + 1
    return txt[:ins] + hook + txt[ins:]

def patch_open(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode, int *flags);
#endif
"""
    txt = re.sub(r"(SYSCALL_DEFINE3\(faccessat,)", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);
#endif
"""
    txt, n = re.subn(r"(SYSCALL_DEFINE3\(faccessat,[^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "faccessat not found"
    return txt

def patch_rw(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_vfs_read_hook __read_mostly;
extern int ksu_handle_vfs_read(struct file **file_ptr, char __user **buf_ptr, size_t *count_ptr, loff_t **pos);
#endif
"""
    txt = re.sub(r"(ssize_t vfs_read\()", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_vfs_read_hook))
\t\tksu_handle_vfs_read(&file, &buf, &count, &pos);
#endif
"""
    txt, n = re.subn(r"(ssize_t vfs_read\([^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "vfs_read not found"
    return txt

def patch_stat(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
extern void ksu_handle_newfstat_ret(unsigned int *fd, struct stat __user **statbuf_ptr);
#endif
"""
    txt = re.sub(r"(int vfs_statx\()", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_stat(&dfd, &filename, &flags);
#endif
"""
    txt, n = re.subn(r"(int vfs_statx\([^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "vfs_statx not found"

    # Rugalmas illesztes barmilyen SYSCALL_DEFINE2(newfstat, ...) alairasra!
    m = re.search(r"SYSCALL_DEFINE2\(newfstat,\s*unsigned int,\s*(\w+),\s*struct stat __user \*,\s*(\w+)\)\s*\{", txt)
    assert m, "SYSCALL_DEFINE2(newfstat) header not found in fs/stat.c"
    fd_var, sb_var = m.group(1), m.group(2)
    body_start = m.end()
    m_ret = re.search(r"\n\s*return\s+(cp_new_stat\([^;]+\));", txt[body_start:])
    assert m_ret, "return cp_new_stat(...) not found in newfstat"
    ret_expr = m_ret.group(1)
    rep = f"""
\tint ret = {ret_expr};
#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (!ret)
\t\tksu_handle_newfstat_ret(&{fd_var}, &{sb_var});
#endif
\treturn ret;"""
    txt = txt[:body_start + m_ret.start()] + rep + txt[body_start + m_ret.end():]
    return txt

def patch_input(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_input_hook __read_mostly;
extern int ksu_handle_input_handle_event(unsigned int *type, unsigned int *code, int *value);
#endif
"""
    txt = re.sub(r"(static void input_handle_event\()", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_input_hook))
\t\tksu_handle_input_handle_event(&type, &code, &value);
#endif
"""
    txt, n = re.subn(r"(static void input_handle_event\([^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "input_handle_event not found"
    return txt

def patch_sys(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_setresuid(uid_t ruid, uid_t euid, uid_t suid);
#endif
"""
    txt = re.sub(r"(SYSCALL_DEFINE3\(setresuid,)", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_setresuid(ruid, euid, suid);
#endif
"""
    txt, n = re.subn(r"(SYSCALL_DEFINE3\(setresuid,[^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "setresuid not found"
    return txt

def patch_reboot(txt):
    decl = """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd, void __user **arg);
#endif
"""
    txt = re.sub(r"(SYSCALL_DEFINE4\(reboot,)", decl + r"\n\1", txt, count=1)
    hook = """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);
#endif
"""
    txt, n = re.subn(r"(SYSCALL_DEFINE4\(reboot,[^{]*\{)", r"\1\n" + hook, txt, count=1)
    assert n == 1, "reboot not found"
    return txt

def patch_namespace(txt):
    if "int path_umount(" in txt:
        return txt
    backport = """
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
"""
    return txt + backport

patch_file("fs/exec.c", patch_exec)
patch_file("fs/open.c", patch_open)
patch_file("fs/read_write.c", patch_rw)
patch_file("fs/stat.c", patch_stat)
patch_file("drivers/input/input.c", patch_input)
patch_file("kernel/sys.c", patch_sys)
patch_file("kernel/reboot.c", patch_reboot)
patch_file("fs/namespace.c", patch_namespace)
print("All manual hooks (including newfstat init.rc size hook) applied cleanly!")
