---
name: python-troubleshoot-playbook
description: Python 报错排查守则（初学者版）。当出现 ModuleNotFoundError、ImportError、AttributeError、TypeError、pip 装不上/装错环境、虚拟环境混乱、中文路径读文件失败、版本 API 变更时报错时使用。提供 60 秒分流判断、环境/版本/代码三类问题的固定排查套路、三层验证流程、常见坑速查表和可直接跑的环境体检脚本。
agent_created: true
---

# Python 报错排查守则

> 目标不是背住某个报错，而是拿到**任何**报错，都能在几分钟内判断该换环境、降版本，还是改代码。
> 本守则由真实排查记录（2026-12）抽象而来，配套 `references/` 有完整对照表和案例，`scripts/env_check.py` 可直接跑体检。

## 三条铁律

| 铁律 | 常见反例 | 正确做法 |
|---|---|---|
| **先分流，再动手** | 看到 `has no attribute` 就去重构代码 | 先判断是环境问题、版本 API 变更，还是代码逻辑；改错类别 = 白改 |
| **装库只用 `目标解释器 -m pip`** | `pip install x`（可能装到系统 Python） | `& <venv 的 python.exe> -m pip install x` |
| **改完必须验证，肉眼不算** | 读完代码觉得"应该没问题" | `py_compile` + 最小复现脚本，两层都过才算修好 |

## 一、60 秒分流：这条报错该谁背

```
看到报错
  │
  ├─ 报错发生在 import / 启动第一行
  │    ├─ ModuleNotFoundError / No module named ──→ 【环境】库没装、装错环境、被同名文件遮蔽
  │    ├─ ImportError: cannot import name ────────→ 【版本】API 改名/移除，或循环导入
  │    ├─ ImportError: DLL load failed ──────────→ 【环境】缺 C++ 运行库 / 位数不匹配
  │    └─ AttributeError: module 'x' has no attribute ──→ 【版本】x 大版本升级删了旧 API
  │
  ├─ 报错在业务逻辑中间（循环、解包、索引）
  │    └─ TypeError / ValueError / IndexError / KeyError ──→ 【代码】数据形状或类型与假设不符
  │         （若涉及 numpy/opencv/pandas，先怀疑【版本】导致的形状变化）
  │
  ├─ 报错在读写文件/图片/摄像头
  │    ├─ 返回 None 而不是报错 ─────────────────→ 【环境】路径含中文/不存在/编码
  │    └─ PermissionError / 设备打不开 ──────────→ 【环境】文件被占用 / 驱动 / 权限
  │
  └─ 命令还没跑起来就报错（pip 报错）
       └─ 属于【环境】问题，先看是包名、源、还是 Python 版本无预编译包
```

**分流的意义**：环境/版本类问题的正解通常是"装对地方 / 降一个版本"，代码类问题的正解才是"改逻辑"。初学者最高频的浪费，是拿代码类手段去治环境类的病。

## 二、【环境】问题：四步定位，一步修复

标准剧本（Windows / PowerShell，Linux 换成 `which` + `/` 路径）：

```powershell
# ① 这个脚本到底跑在哪个解释器上？（最关键的一步，90% 的"装了却导入不到"死在这里）
& D:\Python\.venv\Scripts\python.exe -c "import sys; print(sys.executable); print(sys.version)"

# ② 库装在哪、什么版本
& D:\Python\.venv\Scripts\python.exe -m pip show <库名>      # 看 Location: 那一行

# ③ 能不能真导入（比 pip list 可信）
& D:\Python\.venv\Scripts\python.exe -c "import <库名>; print(<库名>.__version__)"

# ④ 一次体检全部（本 skill 自带脚本）
& D:\Python\.venv\Scripts\python.exe <skill目录>\scripts\env_check.py numpy cv2 mediapipe
```

**修复动作按这个优先级选**（成本从低到高，别一上来就重装）：

1. 库没装 → 用该解释器补装：`& <python.exe> -m pip install <包> -i https://pypi.tuna.tsinghua.edu.cn/simple`
2. 装错环境 → 用①确认路径，对那个路径重装，别动别的环境
3. 全项目要换 Python 版本 → **新建** venv（`py -3.12 -m venv D:\Python\.venv312`），不要原地改老环境
4. 环境彻底乱了 → 删掉 venv 目录重建，再 `pip install -r requirements.txt`

**必须记住的 5 个环境坑**（详见 `references/error-atlas.md`）：

- **裸 `pip` 是万恶之源**：它绑在某个解释器上，根本不知道你脚本用哪个。
- **同名文件遮蔽**：脚本目录（或 cwd）里放了 `random.py`、`types.py`、`queue.py`，会盖掉标准库。报错信息里的文件路径指向你项目目录时，基本就是它。
- **`pip list` 有但 `import` 失败**：通常是被遮蔽，或装进了另一个解释器的 site-packages。
- **venv 不能搬家/重命名**：`pyvenv.cfg` 和 Scripts 里的路径是硬编码的，挪了就废，只能重建。
- **镜像源**：国内默认连 pypi.org 常超时，统一加 `-i https://pypi.tuna.tsinghua.edu.cn/simple`；想一劳永逸就 `-m pip config set global.index-url <源>`。

## 三、【版本】问题：先确认"哪个版本改了 API"，再决定降级还是改代码

适用信号：`has no attribute`、`cannot import name`、参数突然变多/变少、numpy 数组形状和以前不一样。

标准剧本：

1. `pip show <库>` 拿到**当前实际版本**（别凭记忆）。
2. 查该库的 changelog / release notes，找"removed / deprecated"，定位**最后一个可用版本**。
3. 二选一：
   - **降级**（改动最小，优先）：`-m pip install "<库>==<旧版本>"`
   - **改代码适配新版**（长期正确，但要读新 API 文档 + 可能需额外模型/配置文件）
4. 如果降级后 `pip` 说"找不到该版本"：**大概率是该版本没有你当前 Python 的预编译包**（wheel 只发到 cp312 之类）。此时降 Python 版本重建 venv，或用替代实现。

**关键判别**：降级前先看 `pip install` 的报错原文。
- `Could not find a version that satisfies the requirement X==1.2.3` → 版本不存在 / 无对应 wheel
- `No matching distribution found for X` → 同上，或该版本不兼容当前 Python
- 只写了 `install install` 导致 `requirement install` → 是**命令写错**，不是版本问题

**优雅兜底的写法**（不确定环境能否满足时，让程序自己降级而不是崩）：

```python
try:
    import mediapipe as mp
    HAS_MP = hasattr(mp, "solutions")   # 新版 1.x 已移除 solutions
except ImportError:
    HAS_MP = False

if HAS_MP:
    ...  # 用 mediapipe 路径
else:
    ...  # 走 OpenCV 等回退实现，并 print 一行提示
```

> 兜底不是掩盖问题：回退分支必须**打印明确原因**，否则用户会以为功能"正常但不好用"。

## 四、【代码】问题：读 Traceback 的正确姿势

1. **从最后一行往上读**：最后一行才是真正的异常；上面的 `File ... line N` 是调用链。
2. **定位三要素**：出错文件、行号、异常类型 + 消息。
3. **翻译异常消息**，它其实在说人话：
   - `cannot unpack non-iterable int32` → 你在解包一个数字，说明它本该是 4 个元素的序列
   - `list index out of range` → 你以为有 N 个元素
   - `'NoneType' object has no attribute 'shape'` → 上一步返回了 None（读文件/读图失败最常见）
4. **读上下文**：打开出错行前后 15~30 行，理解数据从哪来、假设是什么。
5. **最小复现**：抽出 5~10 行，用"最小数据"跑那一段。复现不了说明问题在数据或前置步骤，不在这一行。

```powershell
# 例：验证"两种数组形状都不能崩"，不要靠眼睛看
& <python.exe> -c "import numpy as np; d=np.array([[[1,2,3,4]]],dtype=np.int32); row=d[0].reshape(-1); print(row.size, row.tolist())"
```

**鲁棒写法优先于精确假设**：当外部库的返回形状不稳定时，用 `.reshape(-1)` + 长度判断，把"假设"变成"检查"。

```python
for i in range(defects.shape[0]):
    row = defects[i].reshape(-1)      # 同时兼容 (N,1,4) 和 (N,4)
    if row.size < 4:
        continue
    s, e, f, d = int(row[0]), int(row[1]), int(row[2]), int(row[3])
```

## 五、三层验证（缺一层就不算修完）

| 层 | 命令 | 通过标准 | 耗时 |
|---|---|---|---|
| 1 语法 | `& <python.exe> -m py_compile <文件>` | 退出码 0，无输出 | 秒级 |
| 2 逻辑 | 最小复现脚本（`-c "..."` 或临时 .py） | 覆盖**出错的那种数据**和老数据都不崩 | 秒级 |
| 3 运行 | `& <python.exe> <脚本>` | 完整跑通 | 分钟级 |

补充规则：
- **GUI / 摄像头 / 交互程序**不要在后代里傻等，把命令交给用户本地执行，并告知预期现象。
- 有 IDE 诊断（Pylance/VSCode）时顺手看一眼，能抓到"跑得起来但类型错"的隐患。
- 修 bug 时**顺手加一条断言或校验**，让同类问题下次更早暴露。

## 六、收尾：别只改一处

修完必须做一次"漏改扫描"，否则同一 bug 会在别的分支复活：

1. `grep`/`Grep` 全局搜同类写法（如 `defects[i, 0]`、`mp.solutions`），逐个确认。
2. 代码路径有多套实现时（mediapipe 路径 + OpenCV 回退路径），**两套都要改**。
3. 屏幕提示 / 文档 / 注释里的说明要同步，行为变了文案没变比报错更误导。
4. 把这次的"现象 → 根因 → 修复"追加进自己的踩坑记录，下次直接查表。

## 七、向别人（或 AI）提问时，一次性给全这 6 项

信息不全的提问只能换来猜测。模板：

```
1. 目标：我想让这个脚本做什么
2. 命令：我执行的完整命令（含解释器路径）
3. 报错：完整 Traceback 原文（不要只给最后一行，不要截图手打）
4. 环境：python 版本 + venv 路径 + 相关库版本（pip show 输出）
5. 代码：出错函数的相关片段（前后 20 行）
6. 已试过：做过哪些操作、结果如何
```

## 八、Windows / PowerShell 专属坑

- 路径含空格或特殊字符 → 用 `& "C:\path\python.exe"` 调用操作符。
- **不要用 `&&`** 连命令（cmd 语法，PowerShell 5.1 不认），用 `;` 或分开执行。
- 参数含 `<` `>` `|`（如 `"pkg>=1,<2"`）→ 整体加引号，否则被当成重定向/管道。
- 中文路径读图 `cv2.imread` 返回 `None` → 换 `cv2.imdecode(np.fromfile(path, dtype=np.uint8), -1)`。
- 控制台中文乱码 → 设 `PYTHONUTF8=1` 或脚本开头 `sys.stdout.reconfigure(encoding="utf-8")`。
- `pip` 输出前面带 `&` 报"不是内部或外部命令" → 用户多半复制了 markdown 的代码围栏，去掉 ` ``` ` 那行。

## 相关文件

- `references/error-atlas.md` — 报错症状 → 根因 → 修复 速查表 + 4 个完整实战案例（mediapipe 1.x、numpy 2.x 形状、pyecharts、pip 源超时）
- `scripts/env_check.py` — 一键环境体检：解释器身份、venv 状态、site-packages、同名文件遮蔽、指定库的导入与版本
