import pathlib

def patch_file(path_str, decl_anchor, decl_code, call_anchor, call_code):
    p = pathlib.Path(path_str)
    text = p.read_text()
    if "CONFIG_KSU_MANUAL_HOOK" in text:
        print(f"Already patched: {path_str}")
        return
    assert decl_anchor in text, f"Decl anchor not found in {path_str}"
    text = text.replace(decl_anchor, decl_code + "\n" + decl_anchor, 1)
    assert call_anchor in text, f"Call anchor not found in {path_str}"
    text = text.replace(call_anchor, call_anchor + "\n" + call_code, 1)
    p.write_text(text)
    print(f"Patched: {path_str}")

patch_file(
    "fs/exec.c",
    "static int do_execveat_common(int fd, struct filename *filename,",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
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
    "SYSCALL_DEFINE3(faccessat, int, dfd, const char __user *, filename, int, mode)",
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
    "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern bool ksu_vfs_read_hook __read_mostly;
extern int ksu_handle_vfs_read(struct file **file_ptr, char __user **buf_ptr,
\t\t\t       size_t *count_ptr, loff_t **pos);
#endif""",
    "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)\n{",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tif (unlikely(ksu_vfs_read_hook))
\t\tksu_handle_vfs_read(&file, &buf, &count, &pos);
#endif"""
)

patch_file(
    "fs/stat.c",
    "int vfs_statx(int dfd, const char __user *filename, int flags,",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
#endif""",
    "int vfs_statx(int dfd, const char __user *filename, int flags,\n\t      struct kstat *stat, u32 request_mask)\n{",
    """#ifdef CONFIG_KSU_MANUAL_HOOK
\tksu_handle_stat(&dfd, &filename, &flags);
#endif"""
)

patch_file(
    "drivers/input/input.c",
    "void input_event(struct input_dev *dev,",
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
