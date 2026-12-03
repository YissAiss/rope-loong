import os
import sys
import subprocess
import traceback

APP_NAME = "Rope-龙"
LOG_NAME = "launcher.log"
RUN_LOG = "run.log"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def write_log(root, message):
    try:
        with open(os.path.join(root, LOG_NAME), "a", encoding="utf-8") as f:
            f.write(message + "\n")
    except Exception:
        pass


def show_error(message):
    try:
        import tkinter.messagebox as mb
        mb.showerror(APP_NAME, message)
    except Exception:
        try:
            print("[%s] %s" % (APP_NAME, message))
        except Exception:
            pass


def find_python(root):
    candidates = [
        os.path.join(root, "env", "pythonw.exe"),
        os.path.join(root, "env", "python.exe"),
        os.path.join(root, "env", "Scripts", "pythonw.exe"),
        os.path.join(root, "env", "Scripts", "python.exe"),
        os.path.join(root, "python.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def main():
    root = app_dir()
    log = lambda m: write_log(root, m)

    log("---- launch @ %s ----" % __import__("time").strftime("%Y-%m-%d %H:%M:%S"))
    log("app_dir: %s" % root)

    python_exe = find_python(root)
    if not python_exe:
        msg = "找不到内置 Python 环境。\n请确认 env\\python.exe 存在，且本启动器与 env 目录放在一起。"
        log(msg)
        show_error(msg)
        return 1

    main_py = os.path.join(root, "Rope.py")
    if not os.path.isfile(main_py):
        msg = "找不到主程序 Rope.py。\n请确认本启动器与 Rope.py 放在同一目录。"
        log(msg)
        show_error(msg)
        return 1

    env_dir = os.path.dirname(python_exe)
    extra_paths = [
        env_dir,
        os.path.join(env_dir, "Library", "bin"),
        os.path.join(env_dir, "Scripts"),
    ]
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = os.pathsep.join(extra_paths + [old_path])
    os.environ["PYTHONNOUSERSITE"] = "1"

    cmd = [python_exe, main_py]
    log("cmd: %s" % (" ".join('"%s"' % c if " " in c else c for c in cmd)))

    out = None
    try:
        out = open(os.path.join(root, RUN_LOG), "w", encoding="utf-8", errors="replace")
        return subprocess.call(cmd, cwd=root, stdout=out, stderr=subprocess.STDOUT,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except KeyboardInterrupt:
        log("用户中断")
        return 130
    except Exception:
        err = traceback.format_exc()
        log(err)
        show_error("启动失败：\n" + err)
        return 1
    finally:
        try:
            if out is not None:
                out.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
