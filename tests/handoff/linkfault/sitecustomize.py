"""Test fault for handoff-write: put this directory on PYTHONPATH and set HANDOFF_TEST_LINK. The next os.link fails
once: "eacces" refuses it, "exists" first creates the target as another writer would. Child processes are unaffected."""
import os

_mode = os.environ.pop("HANDOFF_TEST_LINK", "")
if _mode:
    _link = os.link

    def _faulty_link(src, dst, *args, **kwargs):
        os.link = _link
        if _mode == "eacces":
            raise PermissionError(13, "Permission denied", dst)
        with open(dst, "w", encoding="utf-8") as f:
            f.write("someone else\n")
        return _link(src, dst, *args, **kwargs)

    os.link = _faulty_link
