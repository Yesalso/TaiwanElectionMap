# Python 后端开发学习计划 · 第1编 Python 基础（详细版）

> 配套总计划：`Python后端开发学习计划_重启版.md` 的**第1编**；章 1–4、节 1–48、款 1–384，节号款号日期与总计划完全一致。
> 本文件比总计划详细：每节给「本节目标 → 逐款操作（做什么 / 看到什么算过）→ 易错点」，代码和命令可直接照抄。
> 节奏：一**款** 2–3 分钟只做一件事；一**节** 8 款 ≈ 20–25 分钟；一**天** 2 节 ≈ 45–50 分钟；一共 4 章 / 24 天（+2 缓冲日）/ 48 节 / 384 款（第 1–24 天，节 1–48，款 1–384）。
> 这一编是给「Python 还没系统学过」的自己准备的，从零开始，**不要跳**。

## 开工前一次性准备

**1. 会用的路径与命令**

| 项 | 值 |
|---|---|
| 仓库根 | `D:\Windows\TaiwanElection` |
| 第1编工作目录 | `D:\Windows\TaiwanElection\study\py-basics` |
| 系统 Python | `C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe` |
| 证据目录 | `D:\Windows\TaiwanElection\study\成果\` |
| 笔记与问题表 | `study\py-basics\notes\` |

**2. 每次新开 PowerShell 先设两行**（后面的命令都依赖它们）：

```powershell
$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"
cd D:\Windows\TaiwanElection\study\py-basics
```

**3. 需要准备的外部软件**

| 软件 | 什么时候要 | 说明 |
|---|---|---|
| 编辑器 | 全程 | VS Code / PyCharm / 记事本任选，能高亮 Python 即可；保存时编码选 UTF-8 |
| Git | 第 6、12、18、24 天 | 章末提交一次；`git --version` 能出版本即可，没有也不影响学习 |
| 网络 | 第 17 天（节 33） | `pip install requests` 要联网；装不上就多试几次或先跳过那一款 |

**4. 不需要**：这一编不装 Docker、不装数据库、不装 FastAPI；只用系统 Python 自带的东西。

**5. 最终目录长这样**（做完节 48 时）：

```text
study/py-basics/
├─ hello.py                # 节 1–2
├─ card.py                 # 节 11
├─ tools.py / use_tools.py # 节 30
├─ wordcount.py / use_wordcount.py  # 节 35
├─ todo.py / todos.json    # 节 46–47
├─ note.txt                # 节 37
├─ .venv/                  # 节 33
├─ requirements.txt        # 节 33
└─ notes/
   ├─ 问题表.md
   └─ W1–W4-*.md           # 章末笔记（节 12、24、36、48）
```

## 第1编使用说明（贴着总计划）

- 每节先读「本节目标」一句，再从本节第 1 款逐款做到第 8 款；每款做完就把 `[ ]` 改成 `[x]`。
- 任务里写了「看到…」的，要真的看到才算过；看不到就停在那一款，把现象记进 `notes/问题表.md`，**15 分钟上限**。
- 每天 2 节（节号相邻的两节）；周日休息。落下不补课，顺延到缓冲日（01-21 周四、01-22 周五）。
- 所有示例代码自己敲一遍，**不要复制粘贴**——手敲才会记住语法。
- 证据文件命名：`study\成果\Day{两位天号}_{节号}.txt`，例如第 1 天节 1 → `Day01_1.txt`，第 19 天节 38 → `Day19_38.txt`。
- 本节第几款 = 总款号公式：**款号 = (节号 − 1) × 8 + 第几款**；例如节 1 的第 1 款是款 1，节 13 的第 1 款是款 97。

---

# 第1编 Python 基础总览（12-24 – 01-20，第 1–4 章 / 24 天 / 节 1–48 / 款 1–384）

| 章 | 周 | 日期 | 节的编号（连续） | 款号（连续） | 主题 | 章末产出 |
|---|---|---|---|---|---|---|
| 第1章 | 第 1 周 | 12-24 – 12-30 | 节1–12 | 款1–96 | Python 起步：运行、变量与字符串 | 自我介绍卡 `card.py` |
| 第2章 | 第 2–3 周 | 12-31 – 01-06 | 节13–24 | 款97–192 | 流程控制与数据结构 | 词频统计脚本 |
| 第3章 | 第 3–4 周 | 01-07 – 01-13 | 节25–36 | 款193–288 | 函数、模块与工程工具 | `wordcount.py` 模块 + venv |
| 第4章 | 第 4 周 | 01-14 – 01-20 | 节37–48 | 款289–384 | 文件、异常、类与类型注解 | 命令行待办 `todo.py`（JSON 存储） |

**缓冲日**：01-21（周四）、01-22（周五）。01-25 起接第2编（`Python后端开发学习计划_第2编_详细版.md`）。

---

# 第1章　Python 起步：运行、变量与字符串（第 1 周 · 节 1–12 · 12-24 – 12-30 · 12 节 / 96 款）

## 第 1 天（12-24 周四）让 Python 跑起来、读懂报错

#### 节 1　装好并跑起来：命令行、脚本文件、交互模式（20 分钟）

**本节目标**：能用 `$py` 跑一行代码、跑 `.py` 文件、进出交互模式。

**逐款**

- [ ] **1.** 运行 `New-Item -ItemType Directory D:\Windows\TaiwanElection\study\py-basics -Force`，再运行 `cd D:\Windows\TaiwanElection\study\py-basics`，**看到**提示符路径末尾是 `study\py-basics`
- [ ] **2.** 运行 `$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"`，再运行 `& $py --version`，**看到** `Python 3.13.13`
- [ ] **3.** 运行 `& $py -c "print('hello')"`，**看到**输出 `hello`
- [ ] **4.** 在 `py-basics` 下新建 `hello.py`（`New-Item hello.py` 后用编辑器打开），里面只写一行：`print("你好，Python")`，保存为 UTF-8
- [ ] **5.** 运行 `& $py hello.py`，**看到**输出 `你好，Python`
- [ ] **6.** 运行 `& $py`（不带文件名）进入交互模式，**看到**行首变成 `>>>`；输入 `1 + 2` 回车**看到** `3`；输入 `exit()` 回车退回 PowerShell
- [ ] **7.** 回到 `hello.py`，在第二行加 `print(1 + 2)`，保存后再运行 `& $py hello.py`，**看到**两行输出：`你好，Python`、`3`
- [ ] **8.** 新建 `study\成果\Day01_1.txt`，把版本号 `Python 3.13.13` 和两次运行的输出各抄一行进去

**易错点**

- PowerShell 里运行带空格路径的程序必须加 `&`：`& $py hello.py`；不加会报「无法将…识别为 cmdlet」。
- 交互模式 `>>>` 适合试一行表达式；多行脚本一定要写进 `.py` 文件。
- 运行 `& $py hello.py` 前确认 `cd` 在 `py-basics` 里，否则报 `can't open file ... No such file or directory`。

#### 节 2　print、注释与看懂报错（20 分钟）

**本节目标**：会用 `print` 输出、会写注释、看到 `SyntaxError` 知道去哪里改。

**逐款**

- [ ] **9.** 把 `hello.py` 清空，写三行：`print(1)`、`print("a")`、`print(2 * 3)`，注意字符串 `"a"` 带引号
- [ ] **10.** 运行 `& $py hello.py`，**看到**三行：`1`、`a`、`6`；然后把 `"a"` 的右引号删掉再运行，**看到** `SyntaxError`
- [ ] **11.** 读这条报错：最后一行是 `SyntaxError: ...`（错误类型 + 说明），上面一行有 `File "hello.py", line N` 指出第几行；按行号把引号补回去，再运行确认恢复正常
- [ ] **12.** 在文件最顶部加一行注释 `# 我的第一个 Python 文件`，保存运行，**看到**输出没变（注释不参与执行）
- [ ] **13.** 写 `print("a", "b")` 运行**看到** `a b`；改成 `print("a", "b", sep="-")` 运行**看到** `a-b`
- [ ] **14.** 写 `print("hi", end="")`，紧接着下一行写 `print("there")`，运行**看到**同一行输出 `hithere`
- [ ] **15.** 写一行 `# print("这行不会执行")`，运行确认没有这行输出；再把它前面的 `#` 去掉运行，看到它被执行了（看完再把 `#` 加回）
- [ ] **16.** 把刚才 `SyntaxError` 的最后两行原文抄进 `study\成果\Day01_2.txt`，并在旁边写一句「错在哪一行」

**易错点**

- `SyntaxError` 不一定出在报错指的那一行，但**先看那一行**：多半是上一行缺括号、缺引号、用了中文标点。
- 括号、引号、逗号必须是英文半角；中文 `（）` `“”` `，` 都会报 `SyntaxError`。
- `print` 是函数，后面要带括号：`print("a")` 不是 `print "a"`（那是 Python 2 的写法）。

## 第 2 天（12-25 周五）变量、数字与运算

#### 节 3　变量、赋值与类型（20 分钟）

**本节目标**：会定义变量、交换值、用 `type()` 看类型、记住命名规则。

**逐款**

- [ ] **17.** 新建 `day2.py`，写 `name = "小明"`、`age = 18`、`score = 91.5`，再 `print(name, age, score)`，运行**看到** `小明 18 91.5`
- [ ] **18.** 写 `x = 1`，再 `x = x + 1`，`print(x)`，**看到** `2`（变量可以被重新赋值）
- [ ] **19.** 写 `a, b = 1, 2`，再 `a, b = b, a`，`print(a, b)`，**看到** `2 1`（交换）
- [ ] **20.** 写 `print(type(1), type("1"), type(1.0), type(True))`，**看到**四个类型：`<class 'int'>`、`<class 'str'>`、`<class 'float'>`、`<class 'bool'>`
- [ ] **21.** 故意写 `1abc = 5` 运行，**看到** `SyntaxError`（变量名不能以数字开头）；改成 `abc1 = 5` 运行通过
- [ ] **22.** 写 `x = "hello"`，再写 `print(x + 1)` 运行，**看到** `TypeError`；把 `x` 改成 `10` 再运行，**看到** `11`
- [ ] **23.** 用注释在文件里写下 4 条命名规则：只能字母 / 数字 / 下划线；不能以数字开头；区分大小写（`Age` 和 `age` 是两个变量）；不能用关键字（如 `if`、`for`、`class`）
- [ ] **24.** 运行通过的输出抄进 `study\成果\Day02_3.txt`

**易错点**

- 变量赋值用 `=`，相等比较用 `==`，别混。
- `TypeError` 的意思是「类型不匹配」：字符串和数字不能直接相加，要么都变字符串，要么都变数字。
- 变量名别用 `list`、`str`、`input` 这类内置名字，会把原本的功能盖掉。

#### 节 4　数字与运算（20 分钟）

**本节目标**：分清 `/` `//` `%` `**`，会用 `round`、`+=` 和 `abs/max/min`。

**逐款**

- [ ] **25.** 写 `print(7 + 3, 7 - 3, 7 * 3, 7 / 3)`，**看到** `10 4 21 2.3333333333333335`（`/` 的结果是小数）
- [ ] **26.** 写 `print(7 // 3, 7 % 3, 2 ** 10)`，**看到** `2 1 1024`，用注释标出：`//` 整除、`%` 取余、`**` 幂
- [ ] **27.** 算一题：23 个苹果分给 5 人，每人几个、剩几个——用 `print(23 // 5, 23 % 5)` 算并运行，**看到** `4 3`
- [ ] **28.** 写 `print(0.1 + 0.2)`，**看到** `0.30000000000000004`，在旁边写注释：float 是二进制近似，比较小数别用 `==`
- [ ] **29.** 写 `print(round(3.14159, 2))`，**看到** `3.14`
- [ ] **30.** 写 `n = 10`，再 `n += 5`、`n *= 2`，`print(n)`，**看到** `30`
- [ ] **31.** 各写一行并打印：`print(abs(-5))`、`print(max(3, 9, 4))`、`print(min(3, 9, 4))`，**看到** `5`、`9`、`3`
- [ ] **32.** 把「分苹果」的程序和输出抄进 `study\成果\Day02_4.txt`

**易错点**

- 两个整数用 `/` 结果也是小数（`4 / 2` 是 `2.0`），要整数用 `//` 或 `int()`。
- `%` 是取余不是百分号；`10 % 3` 是 `1`。
- 运算符优先级像数学：`2 + 3 * 4` 是 `14`，不确定就加括号。

## 第 3 天（12-26 周六）字符串

#### 节 5　字符串基础：拼接、f-string、索引（20 分钟）

**本节目标**：会用下标取单个字符、用切片取一段、用 f-string 拼字符串。

**逐款**

- [ ] **33.** 写 `s = "Hello, Python"`，`print(len(s))`，**看到** `13`（逗号后的空格也算一个字符）
- [ ] **34.** 写 `print(s[0], s[-1])` **看到** `H n`；写 `print(s[0:5])` **看到** `Hello`（切片含头不含尾）
- [ ] **35.** 写 `print(s + "!")` **看到** `Hello, Python!`；写 `print("ha" * 3)` **看到** `hahaha`
- [ ] **36.** 写 `name = "小明"`、`age = 18`，`print(f"{name} 今年 {age} 岁")`，**看到** `小明 今年 18 岁`
- [ ] **37.** 在 f-string 里放表达式：`print(f"明年 {age + 1} 岁")`，**看到** `明年 19 岁`
- [ ] **38.** 写 `print(f"{3.14159:.2f}")` **看到** `3.14`；写 `print(f"{'hi':>5}")` **看到** `   hi`（前面补空格右对齐）
- [ ] **39.** 试着写 `s[0] = "h"` 运行，**看到** `TypeError: 'str' object does not support item assignment`（字符串不可改）；把这一行注释掉
- [ ] **40.** 把以上输出抄进 `study\成果\Day03_5.txt`

**易错点**

- 下标从 0 开始：`s[0]` 是第一个字符，`s[-1]` 是最后一个。
- 切片 `s[a:b]` 不含 `b`；`s[0:5]` 是 5 个字符不是 6 个。
- f-string 前面那个 `f` 不能漏，漏了 `{name}` 会原样打印出来。

#### 节 6　字符串方法：strip / split / replace / join / in（20 分钟）

**本节目标**：会处理「首尾空格」「按分隔符拆开」「替换」「拼回」「判断包含」。

**逐款**

- [ ] **41.** 写 `s = "  Hello, Python  "`，`print(repr(s.strip()))`，**看到** `'Hello, Python'`（首尾空格被去掉）
- [ ] **42.** 写 `print("a,b,c".split(","))`，**看到** `['a', 'b', 'c']`（结果是列表）
- [ ] **43.** 写 `print("hello".replace("l", "L"))`，**看到** `heLLo`（所有 l 都被换掉）
- [ ] **44.** 写 `print(" ".join(["a", "b", "c"]))`，**看到** `a b c`（用空格把列表拼成字符串）
- [ ] **45.** 写 `print("python" in "I love Python")` **看到** `False`（大小写敏感）；写 `print("Python".lower() in "i love python")` **看到** `True`
- [ ] **46.** 写 `print("hello".upper(), "HELLO".lower(), "hello".capitalize())`，**看到** `HELLO hello Hello`
- [ ] **47.** 先猜 `print(s.strip().split(","))` 的结果再运行——**看到** `['Hello', 'Python']`？注意逗号后面还带一个空格，实际是 `['Hello', ' Python']`
- [ ] **48.** 综合：写 `print(" 2026-12-24 ".strip().split("-"))`，**看到** `['2026', '12', '24']`，输出存 `study\成果\Day03_6.txt`

**易错点**

- 字符串方法**不改变原字符串**，而是返回一个新字符串；要接住结果：`s = s.strip()`。
- `split(",")` 不会顺手去空格，`"a, b".split(",")` 得到 `['a', ' b']`；要么先替换 `", "` 为 `","`，要么对每项 `.strip()`。
- `in` 区分大小写。

## 第 4 天（12-28 周一）布尔、输入与类型转换

#### 节 7　布尔与比较（20 分钟）

**本节目标**：会写比较和 `and/or/not`，知道哪些值算「假」，分清 `==` 和 `is`。

**逐款**

- [ ] **49.** 写 `print(3 > 2, 3 == 3, 3 != 3, 3 >= 4)`，**看到** `True False False False`
- [ ] **50.** 写 `print(1 == 1.0, 1 == True, "1" == 1)`，**看到** `True True False`；用注释写原因：数值相等就相等；`"1"` 是字符串和数字不相等
- [ ] **51.** 写 `print(3 > 2 and 2 > 5, 3 > 2 or 2 > 5, not True)`，**看到** `False True False`
- [ ] **52.** 写 `age = 20`，`print(age >= 18 and age < 60)`，**看到** `True`
- [ ] **53.** 写 `x = 5`，`print(0 < x < 10)`，**看到** `True`（Python 支持链式比较）
- [ ] **54.** 写 `print(bool(0), bool(1), bool(""), bool("a"), bool([]), bool([1]))`，**看到** `False True False True False True`，注释：空的东西是 False
- [ ] **55.** 写 `a = [1, 2]`、`b = [1, 2]`、`b2 = a`，`print(a == b, a is b, a is b2)`，**看到** `True False True`（`==` 比内容，`is` 比是不是同一个对象）
- [ ] **56.** 把以上输出抄进 `study\成果\Day04_7.txt`

**易错点**

- `=` 是赋值，`==` 是比较，`if age = 18` 会直接 `SyntaxError`。
- `0`、`""`、`[]`、`{}`、`None` 的布尔值都是 `False`；判断「空不空」可以直接 `if not lst:`。
- 别用 `is` 比较数字或字符串（结果不稳定），`is` 只用来判断 `is None`。

#### 节 8　input 与类型转换（20 分钟）

**本节目标**：会用 `input` 读输入，知道 `input` 回来的是字符串，会用 `int/float/str` 转换。

**逐款**

- [ ] **57.** 写 `name = input("请输入名字：")`、`print("你好，" + name)`，运行后输入 `小明`，**看到** `你好，小明`
- [ ] **58.** 写 `n = input("请输入数字：")`、`print(n + "1")`，运行输入 `5`，**看到** `51`（`input` 回来的是字符串）
- [ ] **59.** 改成 `n = int(input("请输入数字："))`、`print(n + 1)`，运行输入 `5`，**看到** `6`
- [ ] **60.** 写 `print(int("42"), float("3.14"), str(42), int(3.9))`，**看到** `42 3.14 42 3`，注释：`int(3.9)` 是直接截断不是四舍五入
- [ ] **61.** 写 `print(int("abc"))` 运行，**看到** `ValueError`；把这一行注释掉
- [ ] **62.** 写 `print(float("1.5") + 1)` **看到** `2.5`；再试 `print(int("1.5"))` **看到** `ValueError`（字符串 `"1.5"` 不能直接 `int`，要先 `float` 再 `int`），注释掉
- [ ] **63.** 写 BMI 小输入：`h = float(input("身高(米)："))`、`w = float(input("体重(kg)："))`、`print(f"BMI={w / h ** 2:.1f}")`，运行输入 `1.70` 和 `60`，**看到** `BMI=20.8`
- [ ] **64.** 把 BMI 程序与输出抄进 `study\成果\Day04_8.txt`

**易错点**

- 在 PowerShell 里运行带 `input()` 的脚本可以直接在终端打字回车；按 `Ctrl+C` 可以中途退出。
- `int("3.14")` 报错；要 `int(float("3.14"))`。
- 忘了转换就用 `+` 拼，会得到字符串拼接（`"5" + "1" = "51"`）或者 `TypeError`（`"5" + 1`）。

## 第 5 天（12-29 周二）None、报错与综合小练习

#### 节 9　None 与真值判断（20 分钟）

**本节目标**：知道 `None` 表示「没有值」，会用 `is None` 判断，分清 `None` 和空值。

**逐款**

- [ ] **65.** 写 `x = None`，`print(x, type(x))`，**看到** `None <class 'NoneType'>`
- [ ] **66.** 写 `print(x is None, x == None)`，**看到** `True True`；注释：判空推荐写 `is None`
- [ ] **67.** 写 `print(bool(None), bool(0), bool(""), bool([]), bool({}))`，**看到**五个 `False`
- [ ] **68.** 写 `if not []: print("空列表是假")`，运行**看到**打印了这句
- [ ] **69.** 写 `d = {"a": 1}`，`print(d.get("b"))` **看到** `None`；再试 `print(d["b"])` **看到** `KeyError: 'b'`（注释掉这行）
- [ ] **70.** 写 `v = d.get("b")`，`print("没有" if v is None else v)`，**看到** `没有`
- [ ] **71.** 用注释写：`None` 不等于 `0`、`""`、`False`（`None == 0` 是 `False`），但它们的布尔值都是 `False`
- [ ] **72.** 把以上输出抄进 `study\成果\Day05_9.txt`

**易错点**

- 函数里忘了 `return` 会返回 `None`；别把 `None` 当成「出错」。
- 字典取值不确定有没有这个键时，用 `d.get("k")` 或 `d.get("k", 默认值)`，别直接 `d["k"]`。
- `if x:` 和 `if x is not None:` 不是一回事：`x = 0` 时前者为假。

#### 节 10　常见报错速认与 print 调试（20 分钟）

**本节目标**：看到 5 类最常见的报错能立刻说出原因，并会用 `print` 查变量当时的值。

**逐款**

- [ ] **73.** 写 `print(undeclared_var)` 运行，**看到** `NameError: name 'undeclared_var' is not defined`；把这一行注释掉
- [ ] **74.** 写 `print("abc" + 1)` 运行，**看到** `TypeError: can only concatenate str (not "int") to str`；注释掉
- [ ] **75.** 写 `print(int("abc"))` 运行，**看到** `ValueError: invalid literal for int() with base 10: 'abc'`；注释掉
- [ ] **76.** 写 `d = {}` 后 `print(d["k"])` 运行，**看到** `KeyError: 'k'`；注释掉
- [ ] **77.** 写 `print(1 / 0)` 运行，**看到** `ZeroDivisionError: division by zero`；注释掉
- [ ] **78.** 把第 76 款的完整 traceback 抄进 `study\成果\Day05_10.txt`，从下往上圈出三样：错误类型 → 文件与行号 → 出错的那行代码
- [ ] **79.** 写 `x = 5`，`print(f"x={x!r}")`，**看到** `x=5`；注释：在可疑行前打印变量的值，是最简单的调试法
- [ ] **80.** 在 `Day05_10.txt` 末尾写 5 行对照表：`NameError`—名字没定义（拼错/没赋值）｜`TypeError`—类型不对｜`ValueError`—值转不过去｜`KeyError`—字典没这个键｜`ZeroDivisionError`—除以 0

**易错点**

- 报错不可怕：**先看最后一行**（类型 + 说明），再看 `line N` 定位，再去那一行找。
- `NameError` 十有八九是变量名拼错，或变量定义在被使用的后面（Python 从上往下执行）。
- `KeyError` 是字典里没有那个键；`IndexError` 是列表下标越界——先分清是哪种。

## 第 6 天（12-30 周三）自我介绍卡与第 1 章验收

#### 节 11　综合：自我介绍卡小程序（20 分钟）

**本节目标**：把第 1 章学的输入、转换、字符串、f-string 串成一个小程序。

**逐款**

- [ ] **81.** 新建 `card.py`，写三行输入：`name = input("姓名：")`、`age = int(input("年龄："))`、`city = input("城市：")`
- [ ] **82.** 用 f-string 输出 3 行：`print(f"姓名：{name}")`、`print(f"约出生于：{2027 - age}")`、`print(f"城市：{city}")`
- [ ] **83.** 加一行 `print(f"名字共 {len(name)} 个字")`，运行**看到**数字等于输入的字数
- [ ] **84.** 把姓名处理成 `name = name.strip()`（放在算 `len` 之前），输入带前后空格的名字（如 `  小明  `），确认输出里 `len` 不算空格
- [ ] **85.** 运行后在年龄处故意输入 `abc`，**看到** `ValueError`；在 `age = ...` 那一行上面加注释 `# 下一章用 try 处理`（现在不用改代码）
- [ ] **86.** 加一行 `print(f"大写：{name.upper()}")`，运行输入英文名 `tom`，**看到** `TOM`
- [ ] **87.** 运行两遍：第一遍输入 `小明`、`18`、`重庆`；第二遍输入 `  tom  `、`20`、`上海`
- [ ] **88.** 两次运行的输出都抄进 `study\成果\Day06_11.txt`

**易错点**

- `input()` 的提示语写在括号里，不要用 `print` 再读一行。
- `int(input(...))` 只能放在能转换成整数的输入上；先跑正常情况，再故意输错看报错。
- 先 `strip()` 再 `len()`，顺序反了空格会被算进去。

#### 节 12　第 1 章验收（20 分钟）

**本节目标**：闭卷检查第 1 章 5 个知识点，提交一次 git，写下第 1 章笔记。

**逐款**

- [ ] **89.** 合上笔记闭卷写 5 题：① `print(3 + 4)` 与 `print(7 / 2)`；② 把 `"  abc "` 去空格并转大写；③ f-string 输出 `张三 20 岁`；④ 判断 15 是否在 10–20 之间（用链式比较）；⑤ 把 `"1"` 转成整数再加 1
- [ ] **90.** 每题自己运行验证，对的打勾，错的用红笔（或 `# 错：` 注释）标出
- [ ] **91.** 不查资料写出 4 类报错名：`NameError`、`TypeError`、`ValueError`、`SyntaxError`，各配一句「什么情况下出现」
- [ ] **92.** 打开问题表 `notes\问题表.md`（没有就新建，表头：节号-款号｜症状｜命令｜报错前 3 行｜试过什么｜状态），把这一章没解决的记进去
- [ ] **93.** 运行 `git -C D:\Windows\TaiwanElection add study/py-basics`（若报 `not a git repository` 先运行 `git -C D:\Windows\TaiwanElection init`），再运行 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第1章"`，**看到**提交成功
- [ ] **94.** 运行 `git -C D:\Windows\TaiwanElection status --short`，看 `study/py-basics` 下没有漏提交的文件
- [ ] **95.** 把 5 题代码与运行结果存 `study\成果\Day06_12.txt`；顺手在 `notes\W1-basics.md` 写 3 行：本章会了什么 / 最容易错的 1 个点 / 还没弄懂的 1 个点
- [ ] **96.** 在问题表顶部写一行 `第1章完成（节1–12）`，这一章的 96 款应该全部 `[x]`

**易错点**

- 验收要**闭卷**：卡住的地方直接标出来，那正是要回看的节。
- `git commit` 如果提示要配置用户名邮箱，按提示运行 `git config --global user.name "..."` 与 `git config --global user.email "..."` 各一次即可。
- 错题不用重做整章，把错的那一款回头再做一遍就行。
---

# 第2章　流程控制与数据结构（第 2–3 周 · 节 13–24 · 12-31 – 01-06 · 12 节 / 96 款）

## 第 7 天（12-31 周四）分支与循环

#### 节 13　if / elif / else（20 分钟）

**本节目标**：会写单分支、多分支、嵌套分支，记住冒号和 4 空格缩进。

**逐款**

- [ ] **97.** 新建 `day7.py`，写 `score = 85`，下面写 `if score >= 90:` → 缩进一行 `print("优")`；`elif score >= 80:` → `print("良")`；`else:` → `print("加油")`，运行**看到** `良`
- [ ] **98.** 把 `score` 改成 `95` 再运行**看到** `优`；改成 `60` 再运行**看到** `加油`
- [ ] **99.** 写 `if score >= 60:` → `print("过")`，`else:` → `print("没过")`，确认冒号写了、两条 `print` 都缩进了 4 个空格
- [ ] **100.** 故意把 `else:` 那一行的缩进删掉（顶格）运行，**看到** `IndentationError`；再故意多缩进 1 个空格，还是 `IndentationError`；改回 0 列缩进
- [ ] **101.** 写嵌套：`age = 15`，外层 `if age >= 18:` 里放 `if age >= 60: print("老年")` / `else: print("成年")`，`else: print("未成年")`，运行**看到** `未成年`
- [ ] **102.** 写 `if not (score < 60): print("及格")`，运行**看到** `及格`
- [ ] **103.** 在文件里用注释写 3 条规则：`elif` 可以有多个；`else` 最多一个；条件从上往下走，命中一个就不再往下判断
- [ ] **104.** 把 `score = 85` 那段完整程序与输出抄进 `study\成果\Day07_13.txt`

**易错点**

- `if` 行末尾的冒号 `:` 最容易漏，漏了就是 `SyntaxError`。
- 同一层代码缩进必须一样（4 个空格，别用 Tab 和空格混着来）。
- `score = 60` 输的是 `输入/赋值`，不是判断；判断写 `==`。

#### 节 14　for 循环与 range（20 分钟）

**本节目标**：会用 `for + range` 重复做 N 次，会累加，会倒序。

**逐款**

- [ ] **105.** 写 `for i in range(5):` → 缩进 `print(i)`，运行**看到** `0 1 2 3 4` 各占一行
- [ ] **106.** 写 `for i in range(1, 6): print(i)`，运行**看到** `1 2 3 4 5`（含头不含尾：到 5 不至于 6）
- [ ] **107.** 写 `for i in range(0, 10, 2): print(i)`，运行**看到** `0 2 4 6 8`（第三个数是步长）
- [ ] **108.** 写 `for i in range(5, 0, -1): print(i)`，运行**看到** `5 4 3 2 1`（步长 −1 倒序）
- [ ] **109.** 写累加：`total = 0`，`for i in range(1, 101): total += i`，`print(total)`，**看到** `5050`
- [ ] **110.** 写 `for c in "abc": print(c)`，运行**看到** `a`、`b`、`c` 各一行（字符串也能遍历）
- [ ] **111.** 写 `for i in range(3): print("第", i, "次")`，运行**看到** 3 行
- [ ] **112.** 把累加求和程序与输出 `5050` 抄进 `study\成果\Day07_14.txt`

**易错点**

- `range(5)` 是 0–4 共 5 个数，**不含 5**；想要 1–100 写 `range(1, 101)`。
- `total = 0` 必须写在循环**外面**；写在里面每次都清零。
- `for` 行末的冒号和下一行的缩进，与 `if` 相同规则。

## 第 8 天（01-01 周五）while 与循环嵌套

#### 节 15　while 与 break / continue（20 分钟）

**本节目标**：会写 `while` 循环、会用它配合 `input`，知道 `break` 和 `continue` 的区别。

**逐款**

- [ ] **113.** 写 `i = 0`，`while i < 5:` → `print(i)`、`i += 1`，运行**看到** `0–4`
- [ ] **114.** 把 `i += 1` 临时注释掉运行，**看到**它一直打 `0`，等 2 秒按 `Ctrl+C` 停掉；注释里写一句「忘了自增会死循环」；把 `i += 1` 恢复
- [ ] **115.** 写 `for i in range(10):` 里 `if i == 3: break`，然后 `print(i)`，运行**看到**只打印 `0 1 2`
- [ ] **116.** 写 `for i in range(5):` 里 `if i % 2 == 0: continue`，然后 `print(i)`，运行**看到**只打印 `1 3`
- [ ] **117.** 写猜数字：`while True:` → `g = int(input("猜："))` → `if g == 7: print("对了"); break` → 否则 `print("再猜")`；运行猜中一次停
- [ ] **118.** 写 while 版累加：`n = int(input("n="))`、`i = 1`、`s = 0`、`while i <= n: s += i; i += 1`、`print(s)`，输入 `10` **看到** `55`
- [ ] **119.** 用注释写：`break` 结束整个循环；`continue` 跳过本次、接着下一轮
- [ ] **120.** 把第 115、116 款的程序与输出抄进 `study\成果\Day08_15.txt`

**易错点**

- `while` 里一定要让条件有变化（比如 `i += 1`），否则死循环；死循环用 `Ctrl+C` 停。
- `break` 和 `continue` 只作用于**最内层**的那一个循环。
- 猜数字那款如果输入的不是数字会 `ValueError`——这一章先不管，第 4 章用 `try` 修。

#### 节 16　循环嵌套与综合（20 分钟）

**本节目标**：理解两层循环谁在外谁在内，会读「下标 + 值」的 `enumerate`。

**逐款**

- [ ] **121.** 两层 for 打 3×3 星号：外层 `for i in range(3):`，内层 `for j in range(3): print("*", end="")`；内层结束后（同在外层里）写 `print()`
- [ ] **122.** 九九乘法表：外层 `for i in range(1, 10):`，内层 `for j in range(1, i + 1): print(f"{j}x{i}={i*j}", end="\t")`，内层结束 `print()`
- [ ] **123.** 写 `for i in range(1, 4):` 里 `for j in range(1, 4): print(i, j)`，运行观察顺序：先 `1 1`、`1 2`、`1 3`，再 `2 1`…（外层一次，内层跑完一圈）
- [ ] **124.** 给 `scores = [90, 55, 78, 62, 85]`，写 `cnt = 0`，`for s in scores:` 里 `if s >= 60: cnt += 1`，`print(cnt)` **看到** `4`
- [ ] **125.** 写 `print(sum(scores), max(scores), min(scores), len(scores))`，**看到** `360 90 55 5`
- [ ] **126.** 写 `for i, s in enumerate(scores):` 里 `if s == max(scores): print(i)`，运行**看到** `0`；把 `scores` 改成 `[60, 90, 70]` 再运行**看到** `1`
- [ ] **127.** 用注释写：`enumerate` 一次给出「下标 + 值」；不写它就只能用 `range(len(...))` 自己取
- [ ] **128.** 把九九乘法表输出抄进 `study\成果\Day08_16.txt`

**易错点**

- 内层 `print` 缩进要在内层 for 里面；内层结束后的 `print()` 缩进与外层 for 对齐、在内层之外。
- 数嵌套循环执行次数：外层 3 次 × 内层 3 次 = 9 次。
- `sum(scores) / len(scores)` 是平均分，别把 `sum` 当 `len`。

## 第 9 天（01-02 周六）列表

#### 节 17　列表基础与切片（20 分钟）

**本节目标**：会建列表、下标访问、切片、增删改，分清「复制」和「别名」。

**逐款**

- [ ] **129.** 新建 `day9.py`，写 `a = [3, 1, 2]`，`print(a[0], a[-1], len(a))`，**看到** `3 2 3`
- [ ] **130.** 写 `a[0] = 99`，`print(a)`，**看到** `[99, 1, 2]`（列表可以改，对比字符串不可改）
- [ ] **131.** 各打印一次：`print(a[0:2], a[:2], a[2:], a[::2], a[::-1])`，看每个结果是多少（`a[::-1]` 是倒序）
- [ ] **132.** 写 `a.append(4)`，再 `a.insert(0, 0)`，`print(a)`，**看到** `0` 在开头、`4` 在末尾
- [ ] **133.** 写 `print(a.pop())` 看返回值并打印 `a`；写 `a.remove(1)` 看 `a`；写 `a.clear()` 看 `a`，**看到** `[]`
- [ ] **134.** 重新写 `a = [1, 2]`，`b = a.copy()`，`b.append(9)`，`print(a, b)`，**看到** `a` 没变（`[1, 2]`、`[1, 2, 9]`）
- [ ] **135.** 写 `b = a`，再 `b.append(9)`，`print(a, b)`，**看到**两个都变了——注释：`copy()` 是复制，`=` 只是给同一个列表起别名
- [ ] **136.** 把第 131 款切片输出抄进 `study\成果\Day09_17.txt`

**易错点**

- 下标越界会 `IndexError: list index out of range`；取最后一个用 `-1`。
- `list.sort()` 和 `list.append()` 都是**原地改**、不返回值；`b = a.sort()` 会把 `b` 变成 `None`。
- 两个变量指向同一个列表时，改一个另一个也变；不想要这样就用 `.copy()` 或 `list(a)`。

#### 节 18　列表方法与排序（20 分钟）

**本节目标**：分清 `sort` 和 `sorted`，会用 `key=len`、`in`、`sum/len`。

**逐款**

- [ ] **137.** 写 `scores = [78, 90, 85, 60]`，`print(scores.sort())`，**看到** `None`（原地排序，不返回值）
- [ ] **138.** 紧接着 `print(scores)`，**看到** `[60, 78, 85, 90]`
- [ ] **139.** 写 `print(sorted(scores, reverse=True))`，**看到** `[90, 85, 78, 60]`；再 `print(scores)` 确认原列表顺序没变
- [ ] **140.** 各写一行并打印：`scores.append(75)`、`scores.extend([55, 88])`、`print(scores.count(90))`、`print(scores.index(85))`，看倒数第二个元素的位置对不对
- [ ] **141.** 写 `words = ["apple", "hi", "banana"]`，`print(sorted(words, key=len))`，**看到** `['hi', 'apple', 'banana']`
- [ ] **142.** 写 `print(90 in scores, "a" in words)`，**看到** `True False`
- [ ] **143.** 写 `print(len(scores), round(sum(scores) / len(scores), 1))`，**看到**个数和平均分
- [ ] **144.** 把第 139、141 款输出抄进 `study\成果\Day09_18.txt`

**易错点**

- `scores.sort()` 不返回值，别写 `s = scores.sort()`；要新列表用 `sorted(scores)`。
- `append` 整个当一项加进去，`extend` 把列表里每个元素逐个加进去。
- `index(x)` 找不到会 `ValueError`；`count(x)` 找不到返回 `0`。

## 第 10 天（01-04 周一）元组、集合、字典

#### 节 19　元组与集合（20 分钟）

**本节目标**：知道元组「不可变」、集合「自动去重、无序」，会解包、会集合运算。

**逐款**

- [ ] **145.** 新建 `day10.py`，写 `t = (1, 2, 3)`，`print(t[0], len(t))` **看到** `1 3`；试 `t[0] = 5` 运行**看到** `TypeError`，注释掉这行
- [ ] **146.** 写 `a, b = (1, 2)`、`print(a, b)`；再写 `x, *rest = [1, 2, 3, 4]`、`print(x, rest)`，**看到** `1 [2, 3, 4]`
- [ ] **147.** 写 `print(type(()), type((5)))`，**看到** `<class 'tuple'> <class 'int'>`——注释：`(5)` 只是加了括号的整数，一个元素的元组要写 `(5,)`
- [ ] **148.** 写 `s = {1, 2, 2, 3}`，`print(s)`，**看到** `{1, 2, 3}`（自动去重）
- [ ] **149.** 写 `s.add(4)`、`s.discard(1)`，各打印一次，**看到** `4` 进去了、`1` 没了
- [ ] **150.** 写 `a = {1, 2, 3}`、`b = {2, 3, 4}`，写 `print(a & b, a | b, a - b)`，**看到** `{2, 3} {1, 2, 3, 4} {1}`
- [ ] **151.** 写 `print(list(set([1, 1, 2, 3])))`，看用集合去重再转回列表
- [ ] **152.** 用注释写一句「元组不可变、集合去重」，并把这节输出抄进 `study\成果\Day10_19.txt`

**易错点**

- 集合是**无序**的，打印出来的顺序可能和你写的不一样，别拿它当列表用。
- `set()` 里面放字符串会拆成单个字符：`set("abc")` 是 `{'a', 'b', 'c'}`。
- 元组的不可变是指里面的元素不能换；如果里面装的是列表，列表本身还能改。

#### 节 20　字典基础（20 分钟）

**本节目标**：会用字典存「键—值」、增删改查、三种遍历方式，知道 `get` 和 `[]` 的区别。

**逐款**

- [ ] **153.** 写 `d = {"name": "小明", "age": 18}`，`print(d["name"])`，**看到** `小明`
- [ ] **154.** 写 `d["city"] = "重庆"`（新增）、`d["age"] = 19`（修改），`print(d)`，**看到**三个键、新的值
- [ ] **155.** 写 `print(d.get("x", "没有"))`，**看到** `没有`；再试 `print(d["x"])` 运行**看到** `KeyError: 'x'`，注释掉这行
- [ ] **156.** 写 `for k in d: print(k)`（打键）；`for v in d.values(): print(v)`（打值）；`for k, v in d.items(): print(k, v)`（成对打）
- [ ] **157.** 写 `print("name" in d, len(d))`，**看到** `True 3`
- [ ] **158.** 写 `d.pop("city")`，再 `print(d.keys(), d.values())`，**看到**键和值的列表视图
- [ ] **159.** 写 `print(list(d.items()))`，**看到** `[('name', '小明'), ('age', 19)]`
- [ ] **160.** 把第 156、159 款输出抄进 `study\成果\Day10_20.txt`

**易错点**

- 字典的键可以是字符串或数字，但 `d.items()` 遍历时拿到的是「元组」，可以直接 `k, v = ...` 拆。
- 键不存在用 `d[k]` 会抛 `KeyError`；不确定有没有就用 `d.get(k, 默认值)`。
- `d.keys()` 返回的不是普通列表，要打印成列表写 `list(d.keys())`。

## 第 11 天（01-05 周二）嵌套数据与推导式

#### 节 21　嵌套数据：列表套字典（JSON 的形状）（20 分钟）

**本节目标**：会读写「列表里装字典」，这是后面 FastAPI 接口返回数据的形状。

**逐款**

- [ ] **161.** 新建 `day11.py`，写 `todos = [{"id": 1, "title": "买菜", "done": False}, {"id": 2, "title": "写代码", "done": True}]`
- [ ] **162.** 写 `print(todos[0]["title"])`，**看到** `买菜`（先取第 0 个字典，再取键）
- [ ] **163.** 写 `for t in todos: print(t["id"], t["title"], t["done"])`，**看到**两行
- [ ] **164.** 用列表推导式取未完成的标题：`print([t["title"] for t in todos if not t["done"]])`，**看到** `['买菜']`
- [ ] **165.** 写 `todos.append({"id": 3, "title": "跑步", "done": False})`，再写一遍第 163 款的 for 循环，**看到**三行
- [ ] **166.** 写 `next_id = max(t["id"] for t in todos) + 1`、`print(next_id)`，**看到** `4`——以后「新增一条」就靠它
- [ ] **167.** 写 `user = {"name": "小明", "addr": {"city": "重庆", "zip": "400000"}}`，`print(user["addr"]["city"])`，**看到** `重庆`
- [ ] **168.** 把这节代码与输出抄进 `study\成果\Day11_21.txt`

**易错点**

- `todos[0]["title"]` 两个方向别写反：先下标再键。
- 字典的键要加引号（`t["title"]`），写成 `t[title]` 会找同名变量、报 `NameError`。
- `max(... for ...)` 是生成器表达式，里面只有一个括号时就是「遍历每个元素取 `id` 再求最大」。

#### 节 22　推导式（20 分钟）

**本节目标**：会用列表推导式一行写出「遍历 + 筛选 + 变换」，认得字典和集合推导式。

**逐款**

- [ ] **169.** 写 `print([x * 2 for x in range(5)])`，**看到** `[0, 2, 4, 6, 8]`
- [ ] **170.** 写 `print([x for x in range(10) if x % 2 == 1])`，**看到** `[1, 3, 5, 7, 9]`
- [ ] **171.** 写 `print([x.upper() for x in ["a", "b"]])`，**看到** `['A', 'B']`
- [ ] **172.** 写字典推导：`print({x: x * x for x in range(4)})`，**看到** `{0: 0, 1: 1, 2: 4, 3: 9}`
- [ ] **173.** 写集合推导：`print({x % 3 for x in range(9)})`，**看到** `{0, 1, 2}`
- [ ] **174.** 把第 169 款用普通 for 循环重写到注释里（`r = []`、`for x in range(5): r.append(x * 2)`），对比两版
- [ ] **175.** 写 `print([len(w) for w in "the quick brown fox".split()])`，**看到** `[3, 5, 5, 3]`
- [ ] **176.** 把这节输出抄进 `study\成果\Day11_22.txt`

**易错点**

- 推导式括号套错就是 `SyntaxError`：列表用 `[... for ... in ... if ...]`，字典用 `{k: v for ...}`，集合用 `{x for ...}`。
- 条件 `if` 写在**后面**，不是 `for` 前面。
- 推导式只适合短逻辑；长了就写普通 for 循环，别硬塞。

## 第 12 天（01-06 周三）词频统计与第 2 章验收

#### 节 23　综合：词频统计（20 分钟）

**本节目标**：用字典 + 循环 + 排序，把一段文本里每个词出现几次数出来。

**逐款**

- [ ] **177.** 新建 `wordfreq.py`，写 `text = "a b c a b a"`、`words = text.split()`，`print(words)`，**看到** 6 个词
- [ ] **178.** 写 `count = {}`，`for w in words: count[w] = count.get(w, 0) + 1`，`print(count)`，**看到** `{'a': 3, 'b': 2, 'c': 1}`
- [ ] **179.** 写 `from collections import Counter`、`print(Counter(words))`，对照结果一致
- [ ] **180.** 写 `top = sorted(count.items(), key=lambda kv: kv[1], reverse=True)`、`print(top)`，**看到**按次数从多到少
- [ ] **181.** 写 `for w, n in top[:3]: print(w, n)`，**看到**前三名
- [ ] **182.** 换成带标点的一句：`text = "Apple, apple. banana!"`，先用 `text.lower().replace(",", "").replace(".", "").replace("!", "").split()` 拆词，再统计，**看到** `apple: 2`、`banana: 1`；用注释写：不先去标点的话，`"apple."` 和 `"apple"` 会算成两个词
- [ ] **183.** 用注释写：为什么用 `count.get(w, 0)` 而不是 `count[w]`——第一次见到的词字典里还没这个键，`count[w]` 会 `KeyError`
- [ ] **184.** 把这节代码与输出抄进 `study\成果\Day12_23.txt`

**易错点**

- `sorted(d.items())` 默认按「键」排；要按次数排必须写 `key=lambda kv: kv[1]`。
- 大小写不统一会拆成两个词，先 `.lower()`。
- `Counter` 是 `collections` 里的工具，不是内置函数，要先 `from collections import Counter`。

#### 节 24　第 2 章验收（20 分钟）

**本节目标**：闭卷检查第 2 章 5 个知识点，提交 git，写第 2 章笔记。

**逐款**

- [ ] **185.** 合上笔记闭卷写 5 题：① 打出 1–100 中能被 3 整除的数；② 把 `[3, 1, 2]` 升序排序并打印；③ 用字典数 `"hi hi bye"` 里每个词出现几次；④ 用列表推导式求 `[1, 2, 3]` 的平方列表；⑤ 读 `[{"name": "a", "score": 80}, {"name": "b", "score": 60}]` 并打印姓名和分数
- [ ] **186.** 每题自己运行验证，错的用 `# 错：` 注释标出
- [ ] **187.** 不查资料写出两句：`list` 和 `tuple` 的区别（能不能改）；`sort` 和 `sorted` 的区别（原地改不返回值 / 返回新列表）
- [ ] **188.** 运行 `git -C D:\Windows\TaiwanElection add study/py-basics`，再 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第2章"`，**看到**提交成功
- [ ] **189.** 打开问题表，把已经能解决的条目改状态为「已解决」
- [ ] **190.** 把第 185 题的代码与运行结果存 `study\成果\Day12_24.txt`
- [ ] **191.** 自查第 1–2 章（款 1–192）所有的 `[ ]`，没打勾的补上
- [ ] **192.** 在问题表顶部写 `第2章完成（节13–24）`，顺手在 `notes\W2-loops-data.md` 写 3 行笔记（会了什么 / 易错点 / 没弄懂的）
---

# 第3章　函数、模块与工程工具（第 3–4 周 · 节 25–36 · 01-07 – 01-13 · 12 节 / 96 款）

## 第 13 天（01-07 周四）函数入门

#### 节 25　def 函数：参数、返回值（20 分钟）

**本节目标**：会定义带参数、带返回值的函数，分清「返回 None」和「返回一个值」。

**逐款**

- [ ] **193.** 新建 `day13.py`，写：

```python
def add(a, b):
    return a + b

print(add(2, 3))
```

运行**看到** `5`

- [ ] **194.** 写 `def hello(name): print("hi", name)`，再 `print(hello("小明"))`，**看到**先打印 `hi 小明`，再打印 `None`（没写 `return` 就返回 `None`）
- [ ] **195.** 写 `def greet(name, greeting): return f"{greeting}，{name}"`，调 `print(greet("小明", "你好"))`，**看到** `你好，小明`
- [ ] **196.** 调 `print(greet("你好", "小明"))`，看它也能跑但语义反了——注释：位置参数按顺序对号
- [ ] **197.** 写 `def is_even(n): return n % 2 == 0`，打印 `is_even(4)`、`is_even(5)`，**看到** `True False`
- [ ] **198.** 写 `def stats(nums): return min(nums), max(nums), sum(nums)`，再 `lo, hi, s = stats([1, 2, 3])`、`print(lo, hi, s)`，**看到** `1 3 6`
- [ ] **199.** 在 `add` 的函数体第一行加 `"""返回两数之和"""`，再 `print(add.__doc__)`，**看到** `返回两数之和`
- [ ] **200.** 把这节代码与输出抄进 `study\成果\Day13_25.txt`

**易错点**

- `def` 行末冒号 + 函数体缩进 4 格；`return` 之后函数立刻结束，后面的代码不执行。
- 函数写了 `print` 没写 `return`，调用处拿到的是 `None`；要拿结果就用 `return`。
- 参数个数要对上：`add(2)` 会报 `TypeError: add() missing 1 required positional argument: 'b'`。

#### 节 26　参数进阶：默认值、关键字、*args、**kwargs（20 分钟）

**本节目标**：会给参数设默认值、用关键字传参、收任意多个位置 / 关键字参数。

**逐款**

- [ ] **201.** 写 `def greet(name="朋友"): return f"你好，{name}"`，`print(greet())` **看到** `你好，朋友`；`print(greet("小明"))` **看到** `你好，小明`
- [ ] **202.** 写 `def f(a, b=10, c=20): return a + b + c`，分别 `print(f(1))`、`print(f(1, 2))`、`print(f(1, c=5))`，**看到** `31`、`33`、`16`
- [ ] **203.** 写关键字打乱顺序：`print(f(c=1, b=2, a=3))`，**看到** `6`
- [ ] **204.** 写 `def total(*nums): return sum(nums)`，`print(total(1, 2, 3))` **看到** `6`；再写 `def show_nums(*nums): print(type(nums))`，调 `show_nums(1, 2)`，**看到** `<class 'tuple'>`
- [ ] **205.** 写 `def show(**kw): print(kw)`，`show(a=1, b=2)`，**看到** `{'a': 1, 'b': 2}`
- [ ] **206.** 写 `def mixed(x, *args, **kwargs): print(x, args, kwargs)`，调 `mixed(1, 2, 3, k=4)`，**看到** `1 (2, 3) {'k': 4}`
- [ ] **207.** 用注释写 3 句：默认参数——调用时可以不传；关键字参数——`b=2` 按名字传、顺序随意；`*args/**kwargs`——收可变数量的位置 / 关键字参数
- [ ] **208.** 把这节输出抄进 `study\成果\Day13_26.txt`

**易错点**

- 默认参数必须放在**没有默认值**的参数后面：`def f(a=1, b)` 是 `SyntaxError`。
- `*args` 收一个元组、`**kwargs` 收一个字典；名字可以换（`*nums`），但星号不能少。
- 关键字传参时，参数名要写对：`grteing="x"` 会报 `TypeError: got an unexpected keyword argument`。

## 第 14 天（01-08 周五）作用域与函数是对象

#### 节 27　作用域与可变默认参数坑（20 分钟）

**本节目标**：知道函数内外的变量互不影响，并亲眼看到「`lst=[]` 当默认值」的坑和改法。

**逐款**

- [ ] **209.** 写 `x = 1`，函数 `def f(): x = 10; print(x)`，调 `f()` 后 `print(x)`，**看到**函数里打印 `10`，函数外还是 `1`
- [ ] **210.** 写 `count = 0`，函数里 `global count` 再 `count += 1`，调两次后 `print(count)` **看到** `2`——注释：少用 `global`，优先用返回值
- [ ] **211.** 写经典坑并调用两次：

```python
def add_item(item, lst=[]):
    lst.append(item)
    return lst

print(add_item(1))
print(add_item(2))
```

**看到**第二次输出 `[1, 2]`（串了）

- [ ] **212.** 改成 `def add_item(item, lst=None): lst = [] if lst is None else lst; lst.append(item); return lst`，再连续调 `print(add_item(1))`、`print(add_item(2))`，**看到**两次都是各自的新列表 `[1]`、`[2]`
- [ ] **213.** 用注释写：默认参数只在**定义时**算一次，所以别用 `[]`、`{}` 当默认值；要的话写 `None`，在函数体里新建
- [ ] **214.** 写 `def pow2(x, n=2): return x ** n`，调 `print(pow2(3))` **看到** `9`；`print(pow2(3, 3))` **看到** `27`
- [ ] **215.** 在 `notes\W3-funcs.md` 写两句：坑是什么（可变默认值被多次调用共用）、修法是什么（默认写 `None`，函数里 `lst = [] if lst is None else lst`）
- [ ] **216.** 把这节输出抄进 `study\成果\Day14_27.txt`

**易错点**

- 函数里**读**外面的变量可以；**改**（重新赋值）会当成新的局部变量——这时用 `global`，但优先改用参数和返回值。
- 判断「有没有传列表」用 `is None`，不要用 `if not lst:`（空列表也会被判成没传）。
- `lst=[]` 这个坑在真实代码里非常常见，见到函数默认值是空的列表 / 字典就要警觉。

#### 节 28　函数是对象：传函数、返回函数（20 分钟）

**本节目标**：理解函数可以像值一样赋值、当参数传、被 return、放进列表——这是装饰器和 `Depends` 的原理。

**逐款**

- [ ] **217.** 写 `def double(x): return x * 2`，`f = double`，`print(f(3))` **看到** `6`（函数可以赋给变量）
- [ ] **218.** 写 `def apply(func, value): return func(value)`，`print(apply(double, 5))` **看到** `10`（函数可以当参数传）
- [ ] **219.** 写 `funcs = [double, abs, str]`，`for fn in funcs: print(fn(-123))`，**看到** `-246`、`123`、`-123`（每个函数各自生效）
- [ ] **220.** 写闭包：`def make_multiplier(n):` 里 `def inner(x): return x * n`，然后 `return inner`；`times3 = make_multiplier(3)`，`print(times3(4))` **看到** `12`
- [ ] **221.** 写 `def compose(f, g): return lambda x: f(g(x))`，`print(compose(double, double)(3))` **看到** `12`（先 `double(3)=6`，再 `double(6)=12`）
- [ ] **222.** 写 `print(sorted([(1, "b"), (2, "a")], key=lambda p: p[1]))`，**看到** `[(2, 'a'), (1, 'b')]`（按元组第二个元素排）
- [ ] **223.** 用注释写：`sorted(key=…)` 收的是一个函数；以后 FastAPI 的 `Depends(…)` 收的也是函数
- [ ] **224.** 把这节输出抄进 `study\成果\Day14_28.txt`

**易错点**

- 函数名后面带括号是「调用它」，不带括号才是「这个函数本身」：`apply(double, 5)` 不是 `apply(double(5))`。
- 返回函数时写 `return inner`，别写成 `return inner()`——加了括号就变成「当场调用并把结果返回」。
- `lambda` 里不能写语句（不能写 `return`），只能写一个表达式。

## 第 15 天（01-09 周六）lambda 与模块

#### 节 29　lambda 与 sorted 的 key（20 分钟）

**本节目标**：会写单行 `lambda`，会用它在 `sorted/max` 里取字典字段排序。

**逐款**

- [ ] **225.** 写 `f = lambda x: x + 1`，`print(f(1))` **看到** `2`；旁边注释：lambda 冒号后面只能写一个表达式
- [ ] **226.** 写 `print((lambda a, b: a * b)(3, 4))`，**看到** `12`（定义完立刻调用）
- [ ] **227.** 写 `people = [{"name": "b", "age": 30}, {"name": "a", "age": 20}]`，`print(sorted(people, key=lambda p: p["age"]))`，**看到** a 在前、b 在后
- [ ] **228.** 按多字段排：`print(sorted(people, key=lambda p: (p["age"], p["name"])))`，结果同上；再把 b 的 age 改成 20 看名字作为第二关键字生效（`'a'` 排前面）
- [ ] **229.** 写 `print(max(people, key=lambda p: p["age"])["name"])`，改回 age 后**看到** `b`
- [ ] **230.** 写 `print(sorted(["banana", "apple", "cherry"], key=lambda w: w[-1]))`，先自己写出预期再运行，**看到** `['banana', 'apple', 'cherry']`（按末字母 a、e、y 排）
- [ ] **231.** 在笔记里写一句：lambda 只是匿名函数的一种写法，只适合单表达式；复杂逻辑用 `def`
- [ ] **232.** 把这节输出抄进 `study\成果\Day15_29.txt`

**易错点**

- `key=lambda p: p["age"]` 返回什么就按什么排；直接写 `key=p["age"]` 会报错（没给 `p` 是什么）。
- `lambda` 后面冒号左边是参数，不能写 `lambda (x):`。
- `max(people, key=...)` 返回的是整条字典，要名字再补 `["name"]`。

#### 节 30　模块与 import（20 分钟）

**本节目标**：会自己写模块并被 import，知道 `if __name__ == "__main__":` 是干什么的。

**逐款**

- [ ] **233.** 新建 `tools.py`：写 `def shout(s): return s.upper() + "!"` 和 `VERSION = "1.0"`
- [ ] **234.** 新建 `use_tools.py`：写 `import tools`，`print(tools.shout("hi"), tools.VERSION)`，运行 `& $py use_tools.py` **看到** `HI! 1.0`
- [ ] **235.** 把第一行改成 `from tools import shout`，把调用改成 `print(shout("hi"))`，再运行**看到** `HI!`
- [ ] **236.** 把第一行改成 `import tools as t`，把调用改成 `print(t.shout("hi"))`，运行**看到** `HI!`
- [ ] **237.** 写 `import math`、`print(math.sqrt(16), math.pi)`，**看到** `4.0 3.141592653589793`
- [ ] **238.** 在 `tools.py` 底部加 `if __name__ == "__main__": print("直接运行 tools.py")`；运行 `& $py tools.py` **看到**这句打印了；再运行 `& $py use_tools.py` **看到**它**没**打印
- [ ] **239.** 用注释写：一个 `.py` 文件就是一个模块；`__main__` 块只在「直接运行这个文件」时执行，被 import 时不执行
- [ ] **240.** 把 `use_tools.py` 的输出抄进 `study\成果\Day15_30.txt`

**易错点**

- `tools.py` 和 `use_tools.py` 必须放在**同一个目录**（`py-basics`）下，否则 `ModuleNotFoundError`。
- 别把自己的文件起名叫 `json.py`、`math.py`——会把自己的文件当成标准库，一 `import` 就出错。
- 改了 `tools.py` 要重新运行 `use_tools.py` 才能看到效果。

## 第 16 天（01-11 周一）标准库

#### 节 31　标准库：os / sys / pathlib（20 分钟）

**本节目标**：会用 `os.getcwd/listdir`、`sys.argv`、`Path` 拼路径和判断文件存在。

**逐款**

- [ ] **241.** 写 `import os`，`print(os.getcwd())`、`print(os.listdir("."))`，**看到**当前目录是 `py-basics`、列表里有自己建的 `.py` 文件
- [ ] **242.** 写 `import sys`，`print(sys.version)`、`print(sys.argv)`；运行 `& $py use_tools.py a b`，**看到** `sys.argv` 是 `['use_tools.py', 'a', 'b']`
- [ ] **243.** 写 `from pathlib import Path`、`p = Path(".")`、`print(p.resolve())`，**看到** `py-basics` 的完整路径
- [ ] **244.** 写 `f = p / "demo.txt"`、`print(f)`、`print(f.exists())`，**看到** 路径拼好、`False`
- [ ] **245.** 写 `print(Path.home(), Path.cwd())`，**看到**用户目录和当前目录
- [ ] **246.** 写 `Path("tmp_test").mkdir(exist_ok=True)`，再 `print(os.listdir("."))`，**看到**多了 `tmp_test`
- [ ] **247.** 写 `print(sys.platform)`，**看到** `win32`
- [ ] **248.** 把这节输出抄进 `study\成果\Day16_31.txt`

**易错点**

- 拼路径用 `Path("a") / "b"`，别用字符串加 `/`：Windows 上字符串拼出来可能混用分隔符。
- `mkdir` 不加 `exist_ok=True`，目录已存在会报 `FileExistsError`。
- `sys.argv[0]` 是脚本名自己，参数从 `sys.argv[1]` 开始。

#### 节 32　标准库：json 与 datetime（20 分钟）

**本节目标**：会把字典 / 列表和 JSON 字符串互转（中文不乱码），会取当前时间和格式化。

**逐款**

- [ ] **249.** 写 `import json`，`data = {"id": 1, "title": "买菜", "done": False}`，`s = json.dumps(data)`，`print(s)`——**看到**中文变成了 `\u4e70\u83dc` 这样的转义（默认 `ensure_ascii=True`）
- [ ] **250.** 写 `print(json.dumps(data, ensure_ascii=False))`，**看到**中文原样输出 `{"id": 1, "title": "买菜", "done": false}`（注意 `False` 变小写 `false`）
- [ ] **251.** 写 `print(json.dumps(data, ensure_ascii=False, indent=2))`，**看到**每行一个字段、有缩进
- [ ] **252.** 写 `d2 = json.loads(s)`，`print(d2["title"], type(d2))`，**看到** `买菜 <class 'dict'>`
- [ ] **253.** 写 `from datetime import datetime, timedelta`，`print(datetime.now())`，`print(datetime.now() + timedelta(days=7))`，**看到**现在时间和 7 天后
- [ ] **254.** 写 `print(datetime.now().strftime("%Y-%m-%d %H:%M"))`，**看到**形如 `2026-12-23 20:15` 的串
- [ ] **255.** 写 `print(json.dumps([1, 2], indent=1))`，**看到**列表也能 dumps
- [ ] **256.** 把这节输出抄进 `study\成果\Day16_32.txt`

**易错点**

- 写 JSON 文件时永远带 `ensure_ascii=False`（否则中文全是 `\uXXXX`）、`encoding="utf-8"`。
- JSON 的 `true/false/null` 在 Python 里是 `True/False/None`；`json.loads` 会自动换成 Python 的值。
- `json.dumps` 之后 `False` 变 `false` 不是错误，是 JSON 的写法。

## 第 17 天（01-12 周二）pip、虚拟环境与读报错

#### 节 33　pip 与虚拟环境 venv（20 分钟）

**本节目标**：会在 `py-basics` 里建 `.venv`、装第三方包、导出 `requirements.txt`、验证隔离。

**逐款**

- [ ] **257.** 在 `study\py-basics` 下运行 `& $py -m venv .venv`，等回到提示符后运行 `Get-ChildItem .venv\Scripts`，**看到**里面有 `python.exe`
- [ ] **258.** 运行 `.\.venv\Scripts\python.exe -m pip --version`，**看到**版本号和路径里带 `.venv`
- [ ] **259.** 激活：先 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`，再 `.\.venv\Scripts\Activate.ps1`，**看到**行首出现 `(.venv)`；再运行 `pip --version`，**看到**路径在 `.venv` 里
- [ ] **260.** 运行 `pip install requests`，等出现 `Successfully installed ...`（若已装过会是 `Requirement already satisfied`）；网络失败就重试两次
- [ ] **261.** 运行 `pip list` 看已装的包；运行 `pip freeze > requirements.txt`；`Get-Content requirements.txt` **看到**里面有 `requests==...`
- [ ] **262.** 验证隔离：运行 `& $py -m venv C:\Temp\vtest`，再 `C:\Temp\vtest\Scripts\python.exe -m pip list`，**看到**列表里**没有** `requests`
- [ ] **263.** 清理：`Remove-Item -Recurse -Force C:\Temp\vtest`，再 `cd D:\Windows\TaiwanElection\study\py-basics`
- [ ] **264.** 把 `pip list` 前几行和 `requirements.txt` 内容抄进 `study\成果\Day17_33.txt`

**易错点**

- 激活不是必须的：不激活时每个命令前面加 `.\.venv\Scripts\python.exe` 就行，别混着用——装包和运行要用同一个解释器。
- `pip freeze > requirements.txt` 里的 `>` 是 PowerShell 重定向，会覆盖旧文件；这是期望的。
- 本机会提示「禁止运行脚本」，所以激活前必须先跑 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`（只对当前窗口有效）。

#### 节 34　读 traceback 与提问模板（20 分钟）

**本节目标**：能从下往上读完整 traceback，并会用固定模板把问题讲清楚。

**逐款**

- [ ] **265.** 写一个故意报错的脚本 `err_demo.py`：只有一行 `open("nofile.txt")`，运行 `& $py err_demo.py`，**看到**完整 traceback，最后一行是 `FileNotFoundError: [Errno 2] No such file or directory: 'nofile.txt'`
- [ ] **266.** 从下往上读：最后一行是「错误类型 + 消息」→ 往上一行是 `File "err_demo.py", line 1` 给出文件和行号 → 再往上是调用栈（多层函数时才有用）
- [ ] **267.** 在 `notes\问题表.md` 里给这条报错填一行：节号-款号写 `34-266`，症状写「运行 err_demo.py 报错」，命令写 `& $py err_demo.py`，报错前 3 行抄 traceback，试过什么写「看了文件确实不存在」，状态写「已明白」
- [ ] **268.** 写 AI 提问模板（4 段）：① 我做了什么；② 期望看到什么；③ 实际看到什么（贴最后 3 行报错）；④ 已经试过什么
- [ ] **269.** 用这个模板问一次 AI「为什么 FileNotFoundError」，对照自己第 266 款的结论是否一致（也可以只看自己笔记验证）
- [ ] **270.** 打开 `https://docs.python.org/zh-cn/3/`，在搜索框搜 `list.append`，看它的签名和例子
- [ ] **271.** 在笔记里写一句：报错先看最后一行；报错是朋友，它在告诉你哪一行、什么问题
- [ ] **272.** 把模板和这段 traceback 抄进 `study\成果\Day17_34.txt`

**易错点**

- 报错很长时只看**最后三行**：类型、消息、行号足够定位八成问题。
- 别把整段报错原封不动粘给 AI 却不写期望——模板里「期望 / 实际」两段不能省。
- traceback 里最上面那几行是「调用栈」，不是错的地方；真正出错的行是**最靠下**那条 `File` 行。

## 第 18 天（01-13 周三）综合与第 3 章验收

#### 节 35　综合：把词频统计改成模块（20 分钟）

**本节目标**：把节 23 的代码拆成可复用的函数放进模块，并写好 `__main__` 入口。

**逐款**

- [ ] **273.** 新建 `wordcount.py`，写 `def clean(text): return text.lower().replace(",", "").replace(".", "").replace("!", "")`（去标点转小写）
- [ ] **274.** 写 `def count_words(text):`：`count = {}`，`for w in clean(text).split(): count[w] = count.get(w, 0) + 1`，`return count`
- [ ] **275.** 写 `def top_n(count, n=3): return sorted(count.items(), key=lambda kv: kv[1], reverse=True)[:n]`
- [ ] **276.** 写 `if __name__ == "__main__":` 块：`text = "Apple, apple. banana!"`，`c = count_words(text)`，`print(c)`，`print(top_n(c, 2))`
- [ ] **277.** 运行 `& $py wordcount.py`，**看到** `{'apple': 2, 'banana': 1}`（或键序略有不同）和 `[('apple', 2), ('banana', 1)]`
- [ ] **278.** 新建 `use_wordcount.py`：`from wordcount import count_words, top_n`，用同一段文本调一遍并打印，**看到**结果与直接运行一致
- [ ] **279.** 用注释写拆模块的 3 个好处：复用（不用重写）、测试（能单独测一个函数）、能被别人 import
- [ ] **280.** 两个文件的输出抄进 `study\成果\Day18_35.txt`

**易错点**

- 函数里用到的 `clean` 必须定义在 `count_words` 之前（或在同一模块里被调用时已存在）；同文件内自上而下。
- `top_n` 的 `[:n]` 是切片，返回列表；`n` 有默认值，`top_n(c)` 就是前三。
- 两个文件放同一目录；`use_wordcount.py` 里 import 之后如果改动了 `wordcount.py`，要重新运行才生效。

#### 节 36　第 3 章验收（20 分钟）

**本节目标**：闭卷检查第 3 章 4 个知识点，提交 git，写第 3 章笔记。

**逐款**

- [ ] **281.** 闭卷写 `def calc(a, b, op="+"):`，支持 `+ - * /` 四种运算并返回结果（就是四个 `if/elif`）
- [ ] **282.** 闭卷写 `def count_key(words):` 返回词频 dict（`words` 是列表，如 `["a", "b", "a"]`）
- [ ] **283.** 闭卷各写一句：`*args` 是什么（收任意多个位置参数，变成元组）、`**kwargs` 是什么（收任意多个关键字参数，变成字典）、`if __name__ == "__main__":` 干什么（只在直接运行本文件时执行）
- [ ] **284.** 写出可变默认参数 `lst=[]` 的坑（多次调用共用同一个列表）与改法（默认写 `None`，函数体里 `if lst is None: lst = []`）
- [ ] **285.** 运行第 281、282 题的代码验证：`calc(6, 3, "*")` 得 `18`；`count_key(["a", "b", "a"])` 得 `{'a': 2, 'b': 1}`；错的标红
- [ ] **286.** 运行 `git -C D:\Windows\TaiwanElection add study/py-basics`，再 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第3章"`，**看到**提交成功
- [ ] **287.** 打开问题表，能解决的清 1 条（改状态为「已解决」）
- [ ] **288.** 把验收代码与结果存 `study\成果\Day18_36.txt`；在问题表顶部写 `第3章完成（节25–36）`，顺手更新 `notes\W3-funcs.md` 的 3 行笔记
---

# 第4章　文件、异常、类与类型注解（第 4 周 · 节 37–48 · 01-14 – 01-20 · 12 节 / 96 款）

## 第 19 天（01-14 周四）文件读写

#### 节 37　读写文件与 with（20 分钟）

**本节目标**：会用 `with open(...)` 写文件、读文件、追加、逐行读，记住 `w` 会覆盖。

**逐款**

- [ ] **289.** 新建 `day19.py`，写 `f = open("note.txt", "w", encoding="utf-8")`、`f.write("第一行\n")`、`f.close()`，运行后 `Get-Content note.txt` **看到** `第一行`
- [ ] **290.** 写 `with open("note.txt", encoding="utf-8") as f: print(f.read())`，运行**看到** `第一行`（`with` 结束自动关文件）
- [ ] **291.** 写 `with open("note.txt", "a", encoding="utf-8") as f: f.write("第二行\n")`，运行后再 `Get-Content note.txt` **看到**两行（`a` 是追加）
- [ ] **292.** 写 `with open("note.txt", encoding="utf-8") as f: content = f.read()`、`print(repr(content))`，**看到** `'第一行\n第二行\n'`
- [ ] **293.** 写逐行读：`with open("note.txt", encoding="utf-8") as f:` → `for line in f: print(line.strip())`，**看到**两行、行尾没多空行
- [ ] **294.** 写 `with open("note.txt", encoding="utf-8") as f: print(f.readlines())`，**看到** `['第一行\n', '第二行\n']`（是列表）
- [ ] **295.** 再用 `"w"` 模式写一次短内容 `f.write("覆盖了")`，`Get-Content note.txt` **看到**原来的两行没了、只剩 `覆盖了`——注释：`w` 会清空原文件
- [ ] **296.** 把这节输出抄进 `study\成果\Day19_37.txt`

**易错点**

- 读写中文一定要写 `encoding="utf-8"`，否则 Windows 默认编码可能乱码或 `UnicodeDecodeError`。
- 手动 `open` 一定要 `close()`；推荐一律用 `with open(...) as f:`。
- `"r"`（读，默认）找不到文件会 `FileNotFoundError`；`"w"` 会自动建新文件，也会**清空**已有内容。

#### 节 38　pathlib 与目录操作（20 分钟）

**本节目标**：会用 `Path` 取文件名 / 后缀 / 父目录、读写文本、建目录、遍历、删除。

**逐款**

- [ ] **297.** 写 `from pathlib import Path`、`p = Path("note.txt")`、`print(p.exists(), p.suffix, p.name, p.stem, p.parent)`，**看到** `True .txt note.txt note .`
- [ ] **298.** 写 `print(p.read_text(encoding="utf-8"))` **看到** `覆盖了`；再写 `Path("note2.txt").write_text("abc", encoding="utf-8")`，`Get-Content note2.txt` **看到** `abc`
- [ ] **299.** 写 `print(p.stat().st_size)`，**看到**字节数（`覆盖了` 三个汉字 = 9 字节）
- [ ] **300.** 写 `d = Path("data")`、`d.mkdir(exist_ok=True)`、`f = d / "a.txt"`、`f.write_text("hi", encoding="utf-8")`，再 `Get-ChildItem data` **看到** `a.txt`
- [ ] **301.** 写 `for x in d.iterdir(): print(x.name)` **看到** `a.txt`；再写 `for x in d.glob("*.txt"): print(x)` **看到** `data\a.txt`
- [ ] **302.** 写 `print(f.absolute())`，**看到**以 `D:\Windows\TaiwanElection\study\py-basics\data\a.txt` 开头的完整路径
- [ ] **303.** 清理：`f.unlink()`、`d.rmdir()`，再 `Test-Path data` **看到** `False`
- [ ] **304.** 把这节输出抄进 `study\成果\Day19_38.txt`

**易错点**

- `p.stem` 是不带后缀的名字、`p.suffix` 是带点的后缀（`.txt`）、`p.parent` 是所在目录。
- 调 `d.rmdir()` 前目录必须为空；不清空就 `d.rmdir()` 会报 `OSError: Directory not empty`。
- `write_text` / `read_text` 也要带 `encoding="utf-8"`。

## 第 20 天（01-15 周五）异常处理

#### 节 39　try / except / else / finally（20 分钟）

**本节目标**：会捕获异常让程序继续走，会分多个 `except`、会看着 `as e` 拿消息。

**逐款**

- [ ] **305.** 新建 `day20.py`，写 `try:` → `n = int("abc")`，`except ValueError:` → `print("不是数字")`，运行**看到** `不是数字`（程序没崩）
- [ ] **306.** 写 `try:` → `print(1 / 0)`，`except ZeroDivisionError as e:` → `print("出错：", e)`，运行**看到** `出错： division by zero`
- [ ] **307.** 写多个 `except`：一个 `ValueError`、一个 `ZeroDivisionError`，分别用 `int("abc")` 和 `1 / 0` 触发一次，**看到**各自命中各自的分支
- [ ] **308.** 写 `except Exception as e: print(type(e).__name__)` 兜底放在最后，运行一个 `[][1]` 触发 `IndexError`，**看到**打印了类型名——注释：具体异常写前面、宽泛的写后面
- [ ] **309.** 写全套：`try: n = int("5")`、`except ValueError: print("错")`、`else: print("没出错", n)`、`finally: print("结束")`，运行**看到** `没出错 5` 和 `结束`
- [ ] **310.** 写 `try: open("nofile.txt")` 配 `except FileNotFoundError: print("文件不存在")`，运行**看到** `文件不存在`
- [ ] **311.** 用注释写：异常不捕获程序就崩、后面的代码不执行；捕获了就继续往下走
- [ ] **312.** 把这节输出抄进 `study\成果\Day20_39.txt`

**易错点**

- `except` 只能接「异常类型」：`except ValueError:` 对，`except "ValueError":` 错。
- 宽泛的 `except Exception` 放最后，否则会把具体分支全拦住。
- `try` 里出错的代码只能用同一层缩进；被 `try` 包住的代码越少越好，只包可能出错那一行。

#### 节 40　raise 与自定义异常（20 分钟）

**本节目标**：会在校验不过时自己 `raise`、会定义自己的异常类、知道以后 FastAPI 的 `HTTPException` 是同一个思路。

**逐款**

- [ ] **313.** 写 `def set_age(n):` → `if n < 0: raise ValueError("年龄不能为负")` → `return n`，再 `print(set_age(18))`，运行**看到** `18`
- [ ] **314.** 调 `set_age(-1)`，运行**看到** Traceback 最后是 `ValueError: 年龄不能为负`
- [ ] **315.** 用 `try: set_age(-1)`、`except ValueError as e: print(e)` 包住，运行**看到**只打印 `年龄不能为负`
- [ ] **316.** 写 `class AgeError(Exception): pass`，再 `raise AgeError("太大了")`，运行**看到** `AgeError: 太大了`
- [ ] **317.** 用 `try: raise AgeError("太大了")`、`except AgeError as e: print("抓到：", e)` 捕获，**看到** `抓到： 太大了`
- [ ] **318.** 写 `def get(d, k): if k not in d: raise KeyError(k); return d[k]`，调 `get({"a": 1}, "b")` 验证报 `KeyError: 'b'`
- [ ] **319.** 用注释写：以后 FastAPI 里 `raise HTTPException(status_code=404, detail="…")` 和这里的 `raise ValueError` 是同一个思路——出错就主动抛
- [ ] **320.** 把这节输出抄进 `study\成果\Day20_40.txt`

**易错点**

- 自定义异常继承 `Exception` 就行，类体写 `pass`；别继承 `BaseException`。
- `raise` 后面要跟一个异常**实例**：`raise ValueError("msg")`，不是 `raise ValueError, "msg"`（那是 Python 2）。
- 自己 `raise` 的异常不捕获就会让程序停在那一行——这正是想让调用方看到的样子。

## 第 21 天（01-16 周六）类与继承

#### 节 41　class 基础：__init__、属性、方法（20 分钟）

**本节目标**：会写带 `__init__` 的类，创建实例、读属性、改属性、调方法，分清实例属性和类属性。

**逐款**

- [ ] **321.** 新建 `day21.py`，写：

```python
class Dog:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def bark(self):
        return f"{self.name}: wang"
```

- [ ] **322.** 写 `d = Dog("旺财", 3)`、`print(d.name, d.age)` **看到** `旺财 3`；`print(d.bark())` **看到** `旺财: wang`
- [ ] **323.** 写 `d.age = 4` 改属性；在类里加 `def birthday(self): self.age += 1`，调 `d.birthday()` 后 `print(d.age)` **看到** `5`
- [ ] **324.** 写 `class Counter:` 带 `self.n = 0` 和 `def inc(self): self.n += 1`；`c = Counter()` 后调 `c.inc()` 三次，`print(c.n)` **看到** `3`
- [ ] **325.** 写 `d2 = Dog("小白", 1)`，`print(d.name, d2.name)` **看到** `旺财 小白`（两个实例互不影响）
- [ ] **326.** 在 `Dog` 类里（方法外面）加一行 `kind = "犬"`，`print(Dog.kind, d.kind)` **看到** `犬 犬`（类属性所有实例共享）
- [ ] **327.** 用注释写：`self` 就是这个实例自己；`__init__` 在创建实例时自动调用，不用手动调
- [ ] **328.** 把这节输出抄进 `study\成果\Day21_41.txt`

**易错点**

- `__init__` 前后各是**两个**下划线；`self.name = name` 里的 `self.` 不能省，否则只是局部变量。
- 定义方法时第一个参数必须写 `self`，调用时不用传（`d.bark()`，不是 `d.bark(d)`）。
- 忘了在 `__init__` 里赋值就访问 `d.name`，会报 `AttributeError: 'Dog' object has no attribute 'name'`。

#### 节 42　继承与 super（20 分钟）

**本节目标**：会写 `class 子类(父类)`，会重写方法、用 `super()` 调父类，认得 `isinstance`。

**逐款**

- [ ] **329.** 写 `class Animal:` → `def __init__(self, name): self.name = name` → `def speak(self): return "..."`，运行 `print(Animal("x").speak())` **看到** `...`
- [ ] **330.** 写 `class Cat(Animal): def speak(self): return "miao"`，`print(Cat("咪咪").speak())` **看到** `miao`（子类重写了方法）
- [ ] **331.** 写 `class Dog(Animal): def __init__(self, name, age): super().__init__(name); self.age = age`，`d = Dog("旺财", 3)`，`print(d.name, d.age)` **看到** `旺财 3`
- [ ] **332.** 给 `Dog` 的 `speak` 里写 `return super().speak() + " wang"`，`print(Dog("a", 1).speak())` **看到** `... wang`
- [ ] **333.** 写 `print(isinstance(Cat("a"), Animal))`，**看到** `True`
- [ ] **334.** 写多态循环：`for a in [Cat("a"), Dog("b", 2)]: print(a.speak())`，**看到**各自打出自己的声音
- [ ] **335.** 用注释写：继承是为了复用父类代码；子类可以重写方法，也可以 `super()` 调回父类的版本
- [ ] **336.** 把这节输出抄进 `study\成果\Day21_42.txt`

**易错点**

- 子类写了 `__init__` 又没调 `super().__init__(...)`，父类属性（`self.name`）就不会被赋值——要用就一定要调。
- `super().__init__()` 里别忘括号和 `self`。
- `Cat("a")` 不需要写 `Cat.__init__(...)`，像普通类一样实例化即可。

## 第 22 天（01-18 周一）特殊方法与类型注解

#### 节 43　__repr__、__str__ 与 dataclass（20 分钟）

**本节目标**：知道 `print(对象)` 打印的是什么，会用 `__repr__/__str__` 改它，会用 `@dataclass` 省掉样板代码。

**逐款**

- [ ] **337.** 在 `day21.py` 里写 `print(Dog("a", 1))`，**看到** `<__main__.Dog object at 0x...>`（难看的内存地址）
- [ ] **338.** 给 `Dog` 加 `def __repr__(self): return f"Dog({self.name!r}, {self.age})"`，再 `print(d)`，**看到** `Dog('旺财', 3)`
- [ ] **339.** 加 `def __str__(self): return f"{self.name}（{self.age}岁）"`，对比 `print(d)`（走 `__str__`）与 `print([d])`（列表里走 `__repr__`）
- [ ] **340.** 新建 `day22.py`，写：

```python
from dataclasses import dataclass

@dataclass
class Todo:
    id: int
    title: str
    done: bool = False
```

- [ ] **341.** 写 `t = Todo(1, "买菜")`、`print(t)`，**看到** `Todo(id=1, title='买菜', done=False)`；再 `t2 = Todo(1, "买菜")`、`print(t == t2)` **看到** `True`
- [ ] **342.** 写 `t.done = True`、`print(t)`，**看到**输出里 `done=True`（dataclass 默认可改）
- [ ] **343.** 用注释写：dataclass 自动生成 `__init__`、`__repr__`、`__eq__`，所以不用手写 (self.id = id ...)
- [ ] **344.** 把这节输出抄进 `study\成果\Day22_43.txt`

**易错点**

- `!r` 是 `repr()` 的简写，字符串会带上引号；不想带引号就用 `{self.name}`。
- `@dataclass` 下面那行 `class Todo:` 里的字段要写类型注解（`id: int`），只写 `id` 不会变成字段。
- dataclass 里带默认值的字段要放在不带默认值的字段**后面**，否则 `TypeError: non-default argument follows default argument`。

#### 节 44　类型注解（20 分钟）

**本节目标**：会给参数、返回值、变量写类型注解，知道注解不拦运行，但 FastAPI 靠它做校验和文档。

**逐款**

- [ ] **345.** 写 `def add(a: int, b: int) -> int: return a + b`，`print(add(2, 3))`，**看到** `5`
- [ ] **346.** 写 `print(add("a", "b"))`，**看到** `ab` 也能跑——注释：注解是给人和工具看的，Python 运行时不会拦错类型
- [ ] **347.** 写变量注解：`x: int = 5`、`names: list[str] = ["a"]`、`d: dict[str, int] = {"a": 1}`，各打印一次
- [ ] **348.** 写 `from typing import Optional`、`def find(name: str) -> Optional[str]: return None`，调 `print(find("x"))` **看到** `None`
- [ ] **349.** 写 `def f(x: int | None = None) -> int: return 1 if x is None else x`，分别 `print(f())`、`print(f(5))`，**看到** `1 5`
- [ ] **350.** 写 `def greet(name: str, times: int = 1) -> str: return (name + " ") * times`，`print(greet("hi", 2))` **看到** `hi hi `
- [ ] **351.** 用注释写：以后 FastAPI 就是靠这些类型注解自动做参数校验 + 生成 `/docs`
- [ ] **352.** 把这节代码与输出抄进 `study\成果\Day22_44.txt`

**易错点**

- `->` 后面写返回类型；没有返回值时写 `-> None`。
- `int | None` 与 `Optional[int]` 是一个意思，3.10 以后两种都行。
- `list[str]` 是「字符串列表」，不是「字符串」；写成 `list[str]` 别写成 `list(str)`。

## 第 23 天（01-19 周二）装饰器与综合项目（上）

#### 节 45　装饰器初识（20 分钟）

**本节目标**：从「函数是对象」推出手写装饰器，看得懂 `@deco` 等价于 `say = deco(say)`，知道 `@app.get` 就是装饰器。

**逐款**

- [ ] **353.** 新建 `day23.py`，写：

```python
def deco(fn):
    def wrapper():
        print("开始")
        fn()
        print("结束")
    return wrapper
```

- [ ] **354.** 写 `def say(): print("hi")`，再 `say2 = deco(say)`、`say2()`，**看到**三行：`开始`、`hi`、`结束`
- [ ] **355.** 把 `say2 = deco(say)` 删掉，在 `def say():` 上一行写 `@deco`，直接 `say()` 调用，**看到**同样三行
- [ ] **356.** 改成支持带参函数：`wrapper(*args, **kw)` 里调 `fn(*args, **kw)`，装饰一个 `def add(a, b): return a + b`，`print(add(1, 2))` **看到**三行加 `3`
- [ ] **357.** 写计时装饰器 `@timer`（内部 `t = time.time()`、`fn()`、`print(time.time() - t)`），装饰 `def slow(): time.sleep(0.2)`，调 `slow()` **看到**约 `0.2` 秒
- [ ] **358.** 用注释写：以后 `@app.get("/")` 本质也是把函数注册给 FastAPI；`@deco` 等于 `say = deco(say)`
- [ ] **359.** 在笔记写一句：装饰器 = 接收函数、返回新函数的高阶函数
- [ ] **360.** 把这节输出抄进 `study\成果\Day23_45.txt`

**易错点**

- `wrapper` 里一定要 `return fn(*args, **kw)` 才能把原函数的返回值传出去。
- 装饰带参数的函数时，`wrapper` 必须写 `*args, **kw`，否则报 `TypeError: wrapper() takes 0 positional arguments but 2 were given`。
- 计时器 `t = time.time()` 要写在 `fn()` **之前**，`time.time() - t` 写在**之后**。

#### 节 46　综合小项目：命令行待办 todo.py（上）（20 分钟）

**本节目标**：用 pathlib + json + sys.argv 写出 `todo.py` 的「读、写、加、列」四件事。

**逐款**

- [ ] **361.** 新建 `todo.py`，写 `from pathlib import Path`、`import json, sys`、`DATA = Path("todos.json")`
- [ ] **362.** 写 `def load():` → `if not DATA.exists(): return []` → `return json.loads(DATA.read_text(encoding="utf-8"))`
- [ ] **363.** 写 `def save(todos):` → `DATA.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")`
- [ ] **364.** 写 `def next_id(todos): return max([t["id"] for t in todos], default=0) + 1`（空列表时 `max(..., default=0)` 返回 0，所以第一件是 1）
- [ ] **365.** 写 `def add(title):` → `todos = load()` → `todos.append({"id": next_id(todos), "title": title, "done": False})` → `save(todos)` → `print("已添加", title)`
- [ ] **366.** 写 `def ls():` → `for t in load():` → `mark = "x" if t["done"] else " "` → `print(f"[{mark}] {t['id']} {t['title']}")`
- [ ] **367.** 写入口：

```python
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "ls"
    if cmd == "add":
        add(sys.argv[2])
    elif cmd == "ls":
        ls()
    else:
        print("用法：todo.py add 买菜 | ls")
```

- [ ] **368.** 运行 `& $py todo.py add 买菜`、`& $py todo.py add 写代码`、`& $py todo.py ls`，**看到**两行待办；`Get-Content todos.json` 看到 JSON 内容；输出抄进 `study\成果\Day23_46.txt`

**易错点**

- `sys.argv[2]` 只在 `todo.py add 买菜` 时存在；只敲 `todo.py add` 会 `IndexError`——这一版先不管，节 47 用 try 修。
- `load()` 读的是 `todos.json` 现在的样子：每次操作都先 `load()` 再改再 `save()`，不要一次加载用到最后。
- `json.loads(文本)` 和 `json.dumps(对象)` 是一对：**s** 是 string，带 s 的跟字符串打交道。

## 第 24 天（01-20 周三）综合项目（下）与第 1 编总验收

#### 节 47　todo.py（下）：完成、删除、异常处理（20 分钟）

**本节目标**：补全 `done / rm / clear` 三个动作，并让整个命令行不因为输错而整个崩掉。

**逐款**

- [ ] **369.** 写 `def done(tid):` → `todos = load()` → `for t in todos: if t["id"] == tid: t["done"] = True` → 找到就 `save(todos)`、`print("已完成", tid)`，没找到 `print("不存在", tid)`
- [ ] **370.** 写 `def rm(tid):` → `todos = load()` → `new = [t for t in todos if t["id"] != tid]` → 打印 `f"删除 {len(todos) - len(new)} 条"` → `save(new)`
- [ ] **371.** 写 `def clear_done():` → `todos = [t for t in load() if not t["done"]]` → `save(todos)` → `print("剩余", len(todos))`
- [ ] **372.** 在 `__main__` 里补全分派：`add` 调 `add(sys.argv[2])`；`done` / `rm` 调 `done(int(sys.argv[2]))`、`rm(int(sys.argv[2]))`；再加 `elif cmd == "clear": clear_done()`
- [ ] **373.** 用 try 抓参数错误：把分派包进 `try:`，`except (IndexError, ValueError): print("用法：todo.py add 买菜 | done 1 | rm 1 | clear")`；测一次只敲 `& $py todo.py add`，**看到**提示而不崩
- [ ] **374.** 跑一整条链：`add 读书` → `ls` → `done 1` → `ls`（第 1 条变 `[x]`）→ `rm 2` → `ls` → `clear` → `ls`，**看到** `todos.json` 同步变化
- [ ] **375.** 用注释写：以后换成 FastAPI，`add / ls / done / rm` 就是四个路由函数，`todos.json` 就是数据库
- [ ] **376.** 把整条链的命令与输出抄进 `study\成果\Day24_47.txt`

**易错点**

- `done(int(sys.argv[2]))`：命令行传来的参数是字符串，和 `t["id"]`（整数）比之前要转 `int`，不转永远找不到。
- 过滤删除时别边遍历边 `remove`（会跳元素）；用列表推导式新建一个再 `save`。
- `except (IndexError, ValueError):` 两种异常写在一个括号里用逗号隔开，外面只包一次。

#### 节 48　第 1 编总验收 + 进入寒假（20 分钟）

**本节目标**：闭卷检验整个第1编的 4 类能力，提交最终一次 git，写结业小结，准备进第2编。

**逐款**

- [ ] **377.** 闭卷写一个 `class Book`：字段 `title`、`author`，方法 `info()` 返回字符串（如 `"《书名》作者"`）
- [ ] **378.** 闭卷写 `def read_json(path):` 读 JSON，文件不存在返回 `[]`（要同时用 `try/except FileNotFoundError` 和 `with open(..., encoding="utf-8")`）
- [ ] **379.** 闭卷用列表推导式取 `data = [{"id": 1, "done": True}, {"id": 2, "done": False}]` 里 `done` 为真的 `id`，**看到** `[1]`
- [ ] **380.** 闭卷各说一句（写进笔记）：`if __name__ == "__main__"`、`*args`、`@decorator` 分别是干什么的
- [ ] **381.** 运行 `& $py todo.py ls` 确认还能跑，把输出抄进 `study\成果\Day24_48.txt`，连同第 377–379 题代码与结果
- [ ] **382.** 确认 `requirements.txt` 存在（没有就 `pip freeze > requirements.txt`）；运行 `git -C D:\Windows\TaiwanElection add study/py-basics`，再 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第1编完成"`，**看到**提交成功
- [ ] **383.** 打开问题表，把第1编还剩下的问题列成 ≤3 条置顶（超过 3 条只留最卡的 3 条），其余标「已解决」或删除
- [ ] **384.** 在问题表顶部写 `第1编完成（节1–48）`；新建 `study\成果\第1编结业.md` 写 3 行：会了什么 / 3 个坑 / 下一步（第2编 节49 免修测试）

**易错点**

- 第 378 题「文件不存在返回 `[]`」：`try` 里只放 `open` 和读取，`except FileNotFoundError` 里 `return []`。
- 第 381 款的 `todo.py ls` 要在 `py-basics` 目录里运行，否则找不到 `todos.json`（它会当成空列表）。
- 提交前不用删 `.venv`——但建议在 `study/py-basics/.gitignore` 写一行 `.venv/`，免得把环境也提交进 git。

### 缓冲日（01-21 周四、01-22 周五）

- [ ] 补第1编没打完勾的款（优先补「综合」节：节 11、23、35、46、47）
- [ ] 把 `study\成果\` 里的证据文件列一遍（应有 `Day01_1.txt` … `Day24_48.txt` 共 48 个），缺的补
- [ ] 看一遍问题表里未解决的条目，挑 1 条问 AI 或自己重试
- [ ] 准备好第2编：`& $py -m pip install fastapi "uvicorn[standard]"` 能成功即可；建好 `D:\Windows\TaiwanElection\backend-plan` 目录（第2编 节49–50 会用到）
- [ ] 若全部做完：提前看第2编 `Python后端开发学习计划_第2编_详细版.md` 的「开工前一次性准备」，或休息

---

# 附录 A　第1编成果清单（节48 结业时逐项对勾）

| 天 | 节 | 应留下的文件（`study\成果\`） | 主代码文件（`study\py-basics\`） |
|---|---|---|---|
| 第 1 天 | 节1–2 | Day01_1.txt、Day01_2.txt | hello.py |
| 第 2 天 | 节3–4 | Day02_3.txt、Day02_4.txt | day2.py |
| 第 3 天 | 节5–6 | Day03_5.txt、Day03_6.txt | — |
| 第 4 天 | 节7–8 | Day04_7.txt、Day04_8.txt | — |
| 第 5 天 | 节9–10 | Day05_9.txt、Day05_10.txt | — |
| 第 6 天 | 节11–12 | Day06_11.txt、Day06_12.txt | card.py |
| 第 7 天 | 节13–14 | Day07_13.txt、Day07_14.txt | day7.py |
| 第 8 天 | 节15–16 | Day08_15.txt、Day08_16.txt | — |
| 第 9 天 | 节17–18 | Day09_17.txt、Day09_18.txt | day9.py |
| 第 10 天 | 节19–20 | Day10_19.txt、Day10_20.txt | day10.py |
| 第 11 天 | 节21–22 | Day11_21.txt、Day11_22.txt | day11.py |
| 第 12 天 | 节23–24 | Day12_23.txt、Day12_24.txt | wordfreq.py |
| 第 13 天 | 节25–26 | Day13_25.txt、Day13_26.txt | day13.py |
| 第 14 天 | 节27–28 | Day14_27.txt、Day14_28.txt | — |
| 第 15 天 | 节29–30 | Day15_29.txt、Day15_30.txt | tools.py、use_tools.py |
| 第 16 天 | 节31–32 | Day16_31.txt、Day16_32.txt | — |
| 第 17 天 | 节33–34 | Day17_33.txt、Day17_34.txt | err_demo.py、.venv/、requirements.txt |
| 第 18 天 | 节35–36 | Day18_35.txt、Day18_36.txt | wordcount.py、use_wordcount.py |
| 第 19 天 | 节37–38 | Day19_37.txt、Day19_38.txt | day19.py、note.txt |
| 第 20 天 | 节39–40 | Day20_39.txt、Day20_40.txt | day20.py |
| 第 21 天 | 节41–42 | Day21_41.txt、Day21_42.txt | day21.py |
| 第 22 天 | 节43–44 | Day22_43.txt、Day22_44.txt | day22.py |
| 第 23 天 | 节45–46 | Day23_45.txt、Day23_46.txt | day23.py、todo.py、todos.json |
| 第 24 天 | 节47–48 | Day24_47.txt、Day24_48.txt、第1编结业.md | todo.py（完成版） |

# 附录 B　第1编常见报错速查

| 报错 | 什么意思 | 先查哪里 |
|---|---|---|
| `SyntaxError` | 语法写错 | 报错指的上一行：引号、括号、冒号、中文标点、缩进 |
| `IndentationError` | 缩进不对 | 同一层缩进要一致（4 空格），`if/for/def` 行末要有 `:` |
| `NameError` | 名字没定义 | 拼写；变量是否在使用之后才赋值 |
| `TypeError` | 类型不匹配 / 参数个数不对 | 字符串和数字是否混加；函数调用参数个数 |
| `ValueError` | 值转不过去 | `int("abc")`、`int("1.5")` 这类 |
| `KeyError` | 字典没这个键 | 改 `d.get(k, 默认值)` |
| `IndexError` | 列表下标越界 | 下标是否从 0 到 `len-1` |
| `AttributeError` | 对象没这个属性 / 方法 | `__init__` 里有没有 `self.x = x` |
| `FileNotFoundError` | 文件不存在 | 路径、当前目录、文件名是否写错 |
| `ModuleNotFoundError` | 导入的模块找不到 | 是否同目录；是否装在当前解释器（`.venv`） |

# 附录 C　和总计划、第2编的关系

| 文件 | 关系 |
|---|---|
| `Python后端开发学习计划_重启版.md` | 总计划（3 编 12 章 224 节 1792 款），节号与款号以它为准 |
| `Python后端开发学习计划_第1编_详细版.md`（本文件） | 第1编（第 1–4 章，节 1–48，款 1–384，第 1–24 天）的逐款展开 |
| `Python后端开发学习计划_第2编_详细版.md` | 第2编（第 5–8 章，节 49–128，款 385–1024，第 25–44 天）的逐款展开；01-25 起使用 |
| `Python後端開發學習總計劃.md` | 旧计划（繁体），已归档，只作历史参考 |

**编号公式**：款号 = (节号 − 1) × 8 + 第几款（本节）；节 49 的第 1 款是款 385。第1编全部完成后，直接进入第2编：节 49 免修测试 → 节 50 建 `backend-plan` 与虚拟环境。
