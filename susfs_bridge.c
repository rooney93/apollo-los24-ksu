#ifdef CONFIG_KSU_SUSFS
#include <linux/cred.h>
#include <linux/fs.h>
#include <linux/stat.h>
#include <linux/path.h>
#include <linux/namei.h>
#include <linux/uaccess.h>
#include <linux/susfs.h>
#include <linux/susfs_def.h>
#include "selinux/selinux.h"
#include "policy/allowlist.h"
#include "manager/manager_identity.h"

extern int path_umount(struct path *path, int flags);
extern void susfs_run_try_umount_for_current_mnt_ns(void);

bool susfs_is_current_ksu_domain(void)
{
	return is_ksu_domain();
}

bool susfs_is_current_zygote_domain(void)
{
	return is_zygote(current_cred());
}

void ksu_try_umount(const char *mnt, int flags)
{
	struct path path;
	if (kern_path(mnt, 0, &path))
		return;
	path_umount(&path, flags);
}

void susfs_try_umount_all(uid_t uid)
{
	susfs_try_umount(uid);
}

struct ksu_susfs_ioctl_compat {
	uint64_t arg3;
	uint64_t arg5;
};

int ksu_handle_susfs_ioctl(unsigned int cmd, void __user *argp, long *ret)
{
	struct ksu_susfs_ioctl_compat uargs = {0};
	void __user *a3 = argp;
	void __user *a5 = NULL;
	int err = 0;

	if (current_uid().val != 0 && !is_manager()) {
		*ret = -EPERM;
		return 1;
	}

	if (cmd == CMD_SUSFS_SHOW_VERSION) {
		char ver[16] = SUSFS_VERSION;
		*ret = (argp && copy_to_user(argp, ver, sizeof(ver))) ? -EFAULT : 0;
		return 1;
	}

	if (cmd == CMD_SUSFS_SHOW_ENABLED_FEATURES) {
		char feat[4096] = {0};
		strscpy(feat, "CONFIG_KSU_SUSFS\nCONFIG_KSU_SUSFS_SUS_PATH\nCONFIG_KSU_SUSFS_SUS_MOUNT\nCONFIG_KSU_SUSFS_SUS_KSTAT\nCONFIG_KSU_SUSFS_TRY_UMOUNT\nCONFIG_KSU_SUSFS_SPOOF_UNAME\nCONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG\nCONFIG_KSU_SUSFS_OPEN_REDIRECT\n", sizeof(feat));
		*ret = (argp && copy_to_user(argp, feat, sizeof(feat))) ? -EFAULT : 0;
		return 1;
	}

	if (cmd == CMD_SUSFS_SHOW_VARIANT) {
		char var[16] = SUSFS_VARIANT;
		*ret = (argp && copy_to_user(argp, var, sizeof(var))) ? -EFAULT : 0;
		return 1;
	}

	if (argp && !copy_from_user(&uargs, argp, sizeof(uargs)) && uargs.arg3 > 0x1000) {
		a3 = (void __user *)(uintptr_t)uargs.arg3;
		a5 = (void __user *)(uintptr_t)uargs.arg5;
	}

	if (cmd == CMD_SUSFS_ADD_SUS_PATH)
		err = susfs_add_sus_path((struct st_susfs_sus_path __user *)a3);
	else if (cmd == CMD_SUSFS_ADD_SUS_MOUNT)
		err = susfs_add_sus_mount((struct st_susfs_sus_mount __user *)a3);
	else if (cmd == CMD_SUSFS_ADD_SUS_KSTAT || cmd == CMD_SUSFS_ADD_SUS_KSTAT_STATICALLY)
		err = susfs_add_sus_kstat((struct st_susfs_sus_kstat __user *)a3);
	else if (cmd == CMD_SUSFS_UPDATE_SUS_KSTAT)
		err = susfs_update_sus_kstat((struct st_susfs_sus_kstat __user *)a3);
	else if (cmd == CMD_SUSFS_ADD_TRY_UMOUNT)
		err = susfs_add_try_umount((struct st_susfs_try_umount __user *)a3);
	else if (cmd == CMD_SUSFS_SET_UNAME)
		err = susfs_set_uname((struct st_susfs_uname __user *)a3);
	else if (cmd == CMD_SUSFS_ENABLE_LOG)
		susfs_set_log(true);
	else if (cmd == CMD_SUSFS_SET_CMDLINE_OR_BOOTCONFIG)
		err = susfs_set_cmdline_or_bootconfig((char __user *)a3);
	else if (cmd == CMD_SUSFS_ADD_OPEN_REDIRECT)
		err = susfs_add_open_redirect((struct st_susfs_open_redirect __user *)a3);
	else if (cmd == CMD_SUSFS_RUN_UMOUNT_FOR_CURRENT_MNT_NS)
		susfs_run_try_umount_for_current_mnt_ns();
	else
		return 0;

	if (a5 && copy_to_user(a5, &err, sizeof(err))) {
		*ret = -EFAULT;
		return 1;
	}
	*ret = err;
	return 1;
}

int ksu_handle_susfs_prctl(int option, unsigned long arg2, unsigned long arg3,
			   unsigned long arg4, unsigned long arg5)
{
	struct ksu_susfs_ioctl_compat uargs;
	long ret = 0;

	if (option != 0xdeadbeef)
		return 0;
	if (arg2 < 0x55550 || arg2 > 0x60000)
		return 0;
	if (current_uid().val != 0 && !is_manager())
		return 0;

	if (arg2 == CMD_SUSFS_SHOW_VERSION ||
	    arg2 == CMD_SUSFS_SHOW_ENABLED_FEATURES ||
	    arg2 == CMD_SUSFS_SHOW_VARIANT) {
		ksu_handle_susfs_ioctl((unsigned int)arg2, (void __user *)arg3, &ret);
		if (arg5) {
			int err_i = (int)ret;
			if (copy_to_user((void __user *)arg5, &err_i, sizeof(err_i)))
				pr_warn("susfs prctl: copy_to_user failed\n");
		}
		return 1;
	}

	uargs.arg3 = arg3;
	uargs.arg5 = arg5;
	if (arg2 == CMD_SUSFS_ADD_SUS_PATH)
		ret = susfs_add_sus_path((struct st_susfs_sus_path __user *)arg3);
	else if (arg2 == CMD_SUSFS_ADD_SUS_MOUNT)
		ret = susfs_add_sus_mount((struct st_susfs_sus_mount __user *)arg3);
	else if (arg2 == CMD_SUSFS_ADD_SUS_KSTAT || arg2 == CMD_SUSFS_ADD_SUS_KSTAT_STATICALLY)
		ret = susfs_add_sus_kstat((struct st_susfs_sus_kstat __user *)arg3);
	else if (arg2 == CMD_SUSFS_UPDATE_SUS_KSTAT)
		ret = susfs_update_sus_kstat((struct st_susfs_sus_kstat __user *)arg3);
	else if (arg2 == CMD_SUSFS_ADD_TRY_UMOUNT)
		ret = susfs_add_try_umount((struct st_susfs_try_umount __user *)arg3);
	else if (arg2 == CMD_SUSFS_SET_UNAME)
		ret = susfs_set_uname((struct st_susfs_uname __user *)arg3);
	else if (arg2 == CMD_SUSFS_ENABLE_LOG)
		susfs_set_log(true);
	else if (arg2 == CMD_SUSFS_SET_CMDLINE_OR_BOOTCONFIG)
		ret = susfs_set_cmdline_or_bootconfig((char __user *)arg3);
	else if (arg2 == CMD_SUSFS_ADD_OPEN_REDIRECT)
		ret = susfs_add_open_redirect((struct st_susfs_open_redirect __user *)arg3);
	else if (arg2 == CMD_SUSFS_RUN_UMOUNT_FOR_CURRENT_MNT_NS)
		susfs_run_try_umount_for_current_mnt_ns();
	else
		return 0;

	if (arg5) {
		int err_i = (int)ret;
		if (copy_to_user((void __user *)arg5, &err_i, sizeof(err_i)))
			pr_warn("susfs prctl: copy_to_user failed\n");
	}
	return 1;
}
#endif
