#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Python 环境体检 —— 专门回答"库到底装在哪、为什么 import 不到"。

用法（必须用**报错那个脚本所用的解释器**来跑，否则结论没有意义）：

    & D:\\Python\\.venv\\Scripts\\python.exe env_check.py
    & D:\\Python\\.venv\\Scripts\\python.exe env_check.py numpy cv2 mediapipe pyecharts

输出四块：
    1) 解释器身份    —— 我是谁、什么版本、是不是 venv
    2) 包安装位置    —— site-packages 在哪
    3) pip 与镜像源  —— 会不会因为网络/配置装不上
    4) 逐库体检      —— 能否导入、版本多少、是否被同名文件遮蔽

只依赖标准库，Python 3.7+ 可用。
"""

import importlib
import importlib.util
import os
import platform
import site
import sys
import sysconfig

OK = "[OK]"
WARN = "[!!]"
INFO = "[..]"

# 常见"模块名 != 发行包名"的映射，用于查版本
DIST_ALIAS = {
    "cv2": "opencv-python",
    "PIL": "pillow",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "yaml": "pyyaml",
    "bs4": "beautifulsoup4",
    "dateutil": "python-dateutil",
    "dotenv": "python-dotenv",
    "fitz": "pymupdf",
}

# 初学者最容易在项目目录里误建、从而遮蔽标准库的文件名
SHADOW_RISK = [
    "random", "types", "queue", "json", "csv", "string", "email", "logging",
    "select", "code", "copy", "time", "socket", "statistics", "token", "numbers",
]


def head(title):
    print("")
    print("=" * 62)
    print(title)
    print("=" * 62)


def interpreter_info():
    head("1) 解释器身份")
    print("可执行文件 : %s" % sys.executable)
    print("版本       : %s" % sys.version.replace("\n", " "))
    print("架构       : %s / %s" % (platform.architecture()[0], platform.machine()))
    print("操作系统   : %s" % platform.platform())

    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if in_venv:
        print("%s 运行在虚拟环境 venv 中：%s" % (OK, sys.prefix))
        print("      基础解释器：%s" % getattr(sys, "base_prefix", "?"))
    else:
        print("%s 运行在**非虚拟环境**（系统/全局 Python）中" % WARN)
        print("      如果你以为自己在用 .venv，那说明脚本的解释器选错了。")

    print("工作目录   : %s" % os.getcwd())
    print("脚本路径   : %s" % (os.path.abspath(sys.argv[0]) if sys.argv else "?"))


def package_locations():
    head("2) 包安装位置 site-packages")
    paths = []
    try:
        paths.extend(site.getsitepackages())
    except Exception:
        pass
    try:
        paths.append(site.getusersitepackages())
    except Exception:
        pass
    purelib = sysconfig.get_paths().get("purelib")
    if purelib:
        paths.append(purelib)

    seen = set()
    for p in paths:
        if not p or p in seen:
            continue
        seen.add(p)
        mark = OK if os.path.isdir(p) else WARN
        print("%s %s" % (mark, p))

    print("")
    print("%s 装库时请确认 pip 的输出里有上面这些路径之一；" % INFO)
    print("      如果 pip 提示装到了别的路径，说明你用的不是这个解释器。")


def pip_and_index():
    head("3) pip 与镜像源")
    try:
        import pip  # noqa: F401
        try:
            from importlib.metadata import version as _v
            print("%s pip 版本：%s" % (OK, _v("pip")))
        except Exception:
            print("%s pip 已安装" % OK)
    except Exception:
        print("%s 当前解释器没有 pip。修复：" % WARN)
        print("      %s -m ensurepip --upgrade" % sys.executable)

    env_url = os.environ.get("PIP_INDEX_URL")
    if env_url:
        print("%s 环境变量 PIP_INDEX_URL = %s" % (INFO, env_url))

    cfg_candidates = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        cfg_candidates.append(os.path.join(appdata, "pip", "pip.ini"))
    cfg_candidates.append(os.path.expanduser("~/.config/pip/pip.conf"))
    cfg_candidates.append(os.path.expanduser("~/.pip/pip.conf"))

    found = False
    for cfg in cfg_candidates:
        if os.path.isfile(cfg):
            found = True
            print("%s 配置文件：%s" % (INFO, cfg))
            try:
                with open(cfg, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        s = line.strip()
                        if "index-url" in s or "trusted-host" in s:
                            print("      %s" % s)
            except Exception as e:
                print("      (读取失败: %s)" % e)

    if not found and not env_url:
        print("%s 未发现镜像源配置，国内直连 pypi.org 容易超时。建议执行：" % WARN)
        print('      %s -m pip config set global.index-url '
              'https://pypi.tuna.tsinghua.edu.cn/simple' % sys.executable)


def find_version(mod_name, mod):
    if mod_name.split(".")[0] in getattr(sys, "stdlib_module_names", ()):
        return "(标准库)"
    for attr in ("__version__", "version", "VERSION"):
        v = getattr(mod, attr, None)
        if isinstance(v, str) and v:
            return v
    dist = DIST_ALIAS.get(mod_name, mod_name)
    for cand in (dist, mod_name):
        try:
            from importlib.metadata import version as _v
            return _v(cand)
        except Exception:
            continue
    return "未知"


def check_shadow(mod_name):
    """检查项目目录里是否存在同名 .py / 包目录，导致真实库被遮蔽。"""
    name = mod_name.split(".")[0]
    hits = []
    for base in (os.getcwd(), os.path.dirname(os.path.abspath(sys.argv[0]))):
        if not base:
            continue
        for cand in (name + ".py", name + "/__init__.py"):
            p = os.path.join(base, cand)
            if os.path.isfile(p):
                hits.append(p)
    return sorted(set(hits))


def check_module(mod_name):
    shadow = check_shadow(mod_name)
    if shadow:
        print("%s %-18s 项目目录里存在同名文件，会遮蔽真正的库：" % (WARN, mod_name))
        for p in shadow:
            print("      %s   <-- 改名或移走" % p)
        return

    try:
        spec = importlib.util.find_spec(mod_name)
    except (ImportError, ValueError, AttributeError) as e:
        print("%s %-14s find_spec 异常：%s" % (WARN, mod_name, e))
        return

    if spec is None:
        print("%s %-18s 未安装（或不在当前解释器的搜索路径里）" % (WARN, mod_name))
        print("      修复：%s -m pip install %s -i "
              "https://pypi.tuna.tsinghua.edu.cn/simple" % (sys.executable, mod_name))
        return

    origin = spec.origin or getattr(spec, "submodule_search_locations", None)
    try:
        mod = importlib.import_module(mod_name)
        ver = find_version(mod_name, mod)
        print("%s %-18s %-12s %s" % (OK, mod_name, ver, origin))
    except Exception as e:
        print("%s %-18s 能定位到 %s，但**导入失败**：%s: %s"
              % (WARN, mod_name, origin, type(e).__name__, e))
        print("      常见原因：缺 DLL（装 VC++ 运行库）、依赖包版本冲突、位数不匹配。")


def scan_stdlib_shadow():
    head("4) 标准库遮蔽扫描（常见踩坑）")
    dirty = []
    for name in SHADOW_RISK:
        hits = check_shadow(name)
        if hits:
            dirty.append((name, hits))
    if not dirty:
        print("%s 未发现会遮蔽标准库的同名文件。" % OK)
    else:
        for name, hits in dirty:
            print("%s %s.py 会盖掉标准库 %s，导致离奇的 ImportError：" % (WARN, name, name))
            for p in hits:
                print("      %s" % p)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    targets = [a for a in sys.argv[1:] if not a.startswith("-")]
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return 0

    interpreter_info()
    package_locations()
    pip_and_index()
    scan_stdlib_shadow()

    if targets:
        head("5) 指定库逐个体检")
        for t in targets:
            check_module(t)
    else:
        print("")
        print("%s 想检查具体库，把包名跟在命令后面，例如：env_check.py numpy cv2" % INFO)

    print("")
    print("=" * 62)
    print("体检结束。判断口诀：")
    print("  [!!] 未安装        -> 用上面打印的 python.exe 补装")
    print("  [!!] 导入失败      -> 装对了地方但环境坏了（DLL/冲突/位数）")
    print("  [!!] 同名文件遮蔽  -> 改文件名，删 __pycache__ 再重试")
    print("  [OK] 但脚本仍报错  -> 脚本用的不是这个解释器，回到第 1 块核对")
    print("=" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main())
