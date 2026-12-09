# 报错速查表 + 实战案例

> 用法：先在速查表里找到"现象"，按"下一步"执行；拿不准就去 SKILL.md 第一节做 60 秒分流。

## 一、速查表（按现象首字母/类型排序）

| 报错现象 | 类别 | 根因 | 下一步 |
|---|---|---|---|
| `ModuleNotFoundError: No module named 'X'` | 环境 | X 没装进当前解释器 / 装到了别的 Python | `& <python.exe> -m pip show X`，Location 为空就补装 |
| 同上，且 X 是标准库名（`random`/`types`/`queue`） | 环境 | 项目目录有同名 `.py` 遮蔽 | 改文件名，删 `__pycache__` |
| `pip list` 里有 X，`import X` 仍失败 | 环境 | 装错解释器，或本地同名文件遮蔽 | 跑 `env_check.py` 看 `X.__file__` 指向 |
| `ImportError: cannot import name 'Y' from 'X'` | 版本 | Y 在新版本被改名/移除；或循环导入 | `pip show X` 查版本，对照 changelog；循环导入看两个模块谁先 import 谁 |
| `AttributeError: module 'X' has no attribute 'Y'` | 版本 | X 大版本升级删了旧 API | 降级到最后一个保留 Y 的版本，或改用新 API |
| `ImportError: DLL load failed` | 环境 | 缺 MSVC 运行库 / 32-64 位不匹配 | 装 VC++ Redistributable；确认 Python 位数与 wheel 一致 |
| `ERROR: Could not find a version that satisfies the requirement P` | 环境 | ①包名拼错 ②命令重复写了 `install` ③该版本无当前 Python 的 wheel | 先读包名和 Python 版本，再看镜像源是否收录 |
| `ERROR: No matching distribution found for P` | 环境 | 网络/镜像源/版本不存在 | 换镜像源重试，或换 Python 版本 |
| `Read timed out` / `WinError 10060` / SSL 报错 | 环境 | 连 pypi.org 超时 | 加 `-i https://pypi.tuna.tsinghua.edu.cn/simple` |
| `TypeError: cannot unpack non-iterable ...` | 代码/版本 | 数据形状变了，解包目标不是 4 元素序列 | 先 `.reshape(-1)` 再判长度，别硬解包 |
| `IndexError: list index out of range` | 代码 | 对元素个数做了错误假设 | 打印 `len()` 确认真实长度 |
| `KeyError: 'k'` | 代码 | dict 缺键 | 用 `.get(k, default)` 或先判 `k in d` |
| `ValueError: could not convert string to float: ''` | 代码 | 空字符串/脏数据 | 清洗 + 异常兜底，别直接 `float()` |
| `AttributeError: 'NoneType' object has no attribute ...` | 代码 | 上一步返回 None（读文件/读图/查库失败） | 检查文件路径存在、编码、权限 |
| `cv2.imread` 返回 `None`（中文路径） | 环境 | OpenCV 不支持中文路径 | `cv2.imdecode(np.fromfile(p, np.uint8), -1)` |
| `UnicodeDecodeError: 'gbk' codec can't decode` | 环境 | Windows 默认 GBK 打开 UTF-8 文件 | `open(p, encoding='utf-8')` |
| `PermissionError: [WinError 32]` | 环境 | 文件被 Excel/编辑器占用 | 关闭占用程序，或换输出路径 |
| `IndentationError` / `TabError` | 代码 | Tab 与空格混用 | 全部统一 4 空格 |
| `SyntaxError: invalid syntax` 指向正常代码行 | 代码 | 上一行括号/引号没闭合 | 往上看 1~3 行 |
| `RecursionError` | 代码 | 递归没出口 | 检查 base case 或改迭代 |
| 摄像头打不开 / `cap.read()` 返回 False | 环境 | 被其他程序占用 / 索引不对 / 权限 | 换 `cv2.VideoCapture(1)`，关闭占用程序 |

## 二、实战案例（真实排查记录，2026-12）

### 案例 1：`ModuleNotFoundError: pyecharts` —— 装到了系统 Python
- **现象**：脚本跑在 `D:\Python\.venv\Scripts\python.exe`，报找不到 pyecharts。
- **根因**：`pip install pyecharts` 用的是系统 Python 的 pip，包装进了另一个 site-packages。
- **修复**：`& D:\Python\.venv\Scripts\python.exe -m pip install pyecharts`
- **提炼**：**任何"装了却导入不到"，先确认两个解释器是不是同一个。** `-m pip` 是唯一可靠写法。

### 案例 2：`ERROR: Could not find a version that satisfies the requirement install`
- **现象**：用户执行 `pip install install pygame numpy opencv-python ...`
- **根因**：`install` 写了两次，第二个被当成包名。
- **修复**：去掉多余的 `install`。
- **提炼**：`Could not find a version` 不一定是版本问题，**先检查包名有没有拼错、有没有多余单词**。这是零成本的 30 秒检查。

### 案例 3：`AttributeError: module 'mediapipe' has no attribute 'solutions'`
- **现象**：手势识别代码 `mp.solutions.hands` 直接崩。
- **根因**：mediapipe 从 0.10.30 起移除了 `mp.solutions` 旧 API，新版只有 Tasks API。
- **修复（推荐，改动最小）**：
  ```powershell
  & <python.exe> -m pip uninstall -y mediapipe
  & <python.exe> -m pip install "mediapipe==0.10.29" -i https://pypi.tuna.tsinghua.edu.cn/simple
  ```
- **坑中坑**：0.10.29 的预编译 wheel 只到 Python 3.12。当前是 3.13 时会再次 `No matching distribution`，正确做法是**新建 3.12 环境**（`py -3.12 -m venv D:\Python\.venv312`），而不是继续在 3.13 上折腾安装参数。
- **修复（不改环境）**：源码里加 `hasattr` 守卫，不兼容时走 OpenCV 回退，并打印提示。
- **提炼**：`has no attribute` 先查版本，确认"最后一个可用版本"，**同时确认该版本有没有你的 Python 版本的 wheel**。这两件事经常连在一起发生。

### 案例 4：`TypeError: cannot unpack non-iterable numpy.int32 object`
- **现象**：`s, e, f, d = defects[i, 0]` 崩。
- **根因**：`cv2.convexityDefects` 返回形状随版本变了。
  - 旧：OpenCV + NumPy 1.x → `(N, 1, 4)`，`defects[i, 0]` 是 4 个数
  - 新：OpenCV + NumPy 2.x → `(N, 4)`，`defects[i, 0]` 只是一个标量
- **修复（兼容两种形状，推荐）**：
  ```python
  row = defects[i].reshape(-1)
  if row.size < 4:
      continue
  s, e, f, d = int(row[0]), int(row[1]), int(row[2]), int(row[3])
  ```
- **验证**：`-c "import numpy as np; ..."` 用两种形状各跑一遍，确认都不崩（别只跑新版形状，老环境会反过来崩）。
- **提炼**：第三方库返回的"结构"是最脆弱的接口。**用 `reshape(-1)` + 长度校验代替硬解包**，一行代码换来跨版本兼容。

## 三、判断"要不要降版本"的 3 个问题

1. 报错是**启动时**就发生，还是跑到某一行才发生？——启动时 → 优先怀疑环境/版本。
2. 这段代码以前跑通过吗？上次跑通时库是什么版本？——跑通过 → 是版本漂移，不是逻辑错。
3. 降版本会连带影响别的功能吗？——`pip show` 看看还有谁依赖它，必要时只降这一个包并锁版本。

## 四、锁版本（防止下次又被升级搞崩）

排查完把可用版本写进 `requirements.txt`：

```
mediapipe==0.10.29
numpy<2
opencv-python==4.9.0.80
```

下次重建环境直接 `-m pip install -r requirements.txt -i <镜像源>`，比重新排查便宜得多。
