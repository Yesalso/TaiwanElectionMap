# Python 后端开发学习计划（重启版 · 编章节款连续编号）

> 旧计划 `Python後端開發學習總計劃.md` 已于 2026-12-23 归档：60 天只完成 S1-D01–D05，2027-02-01 结业目标作废。
> 本计划**目标不变、截止 2027-06-30**。因为 Python 还没系统学过，2026-12-24 起先用 4 周补 **Python 基础**（第1编），再进寒假冲刺（第2编）和学期推进（第3编）。
> 结构：**编 → 章 → 节 → 款**，全部用阿拉伯数字、全计划连续编号：**编 3 个（第1–3编）· 章 12 个（第1–12章）· 节 224 个（节1–224）· 款 1792 个（款1–1792）**。每款 = 2–3 分钟只干一件事；每节 = 8 款 ≈ 20–25 分钟。

## 总览

| 编（连续） | 时间 | 章（连续） | 节（连续） | 款（连续） | 阶段产出 |
|---|---|---|---|---|---|
| 第1编　Python 基础 | 2026-12-24 – 2027-01-22，4 周，每周 6 天 × 2 节 | 第1–4章 | 节1–48（48 节） | 款1–384 | 能独立写命令行待办 `todo.py`（JSON 存储），具备学 FastAPI 的 Python 底子 |
| 第2编　寒假冲刺 | 2027-01-25 – 02-19，20 天 × 4 节 | 第5–8章 | 节49–128（80 节） | 款385–1024 | 作品一：待办 API（注册登录 + 待办 + MySQL + Redis + pytest + Docker 一键起 + README） |
| 第3编　学期推进 | 2027-03-01 – 06-30，16 周 × 6 节 | 第9–12章 | 节129–224（96 节） | 款1025–1792 | 手写原理补课 → 项目打磨 → 面试题 → 部署上线 + 口述稿 + 结业 |
| **合计** | | **12 章** | **224 节** | **1792 款** | |

**编号怎么读**：`节49` 的第 1 款是 `款385`；通用公式 **款号 = (节号 − 1) × 8 + 第几款**。`节49` = 寒假第 1 节（原「1-1 免修测试」）。旧编号 → 新编号的换算见文末《旧编号对照表》。

**对照旧计划**：保留 4 件交付物（注册登录、README、部署记录、口述稿）；砍掉手写装饰器交付物、深浅拷贝笔记、第二个项目（书签 API）、101 天逐日表；新增第1编 Python 基础。

## 使用规则（六条）

1. **一次只做一款**：只读眼前这一行，2–3 分钟内做完，立刻把 `[ ]` 改成 `[x]`（或手写打勾）。
2. **一款只干一件事**：不顺手做别的；做不完就停在这一款，下一节接着做。
3. **能验证才算完成**：任务里写了"看到…"的，要真的看到才算过。
4. **一节 8 款全部打勾才算过一节**：第1编（学期中）每天 2 节（≈45–50 分钟）；第2编（寒假）每天 4 节（≈90 分钟）；第3编（开学后）每周固定 3 次（建议周一 / 周三 / 周六），每次 45 分钟 = 连续 2 节。
5. **落下了不补课**：漏款顺延，每周最多补 2 节。第1编的 01-21、01-22 是缓冲日；第2编春节 2027-02-05 除夕、02-06 初一：第 2 周最后几节可挪到 02-22；第 3 编 06-21–06-30 缓冲 10 天。
6. **留下证据**：终端输出 / 截图 / 一句话结果存 `study/成果/`（文件名形如 `Day25_49.txt` = 第 25 天 · 节 49，第1编用 `Day01_1.txt` 这种「第 N 天 · 节 N」）；代码第1编写在 `study\py-basics\`，第2编起在 `D:\Windows\TaiwanElection\backend-plan\`；每章最后 1 款提交一次 git。

**环境**：Python 用 `C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe`；终端 PowerShell。每开一个新窗口先设 `$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"`，之后运行脚本一律 `& $py 文件名.py`。

**一节的标准用法**：看节标题 → 从款 1 做到款 8，每款 2–3 分钟 → 8 款打完 ≈ 20–25 分钟 → 休息 5 分钟做下一节。

**免修**：第1编从零开始，**不要跳**；第2编 节49 是免修测试（已会的内容最多标 8 节免修）。

**问题表**（复制到 `study\py-basics\notes\问题表.md`）：

| 节号-款号 | 症状 | 命令 | 报错前 3 行 | 试过什么 | 状态 |
|---|---|---|---|---|---|
|  |  |  |  |  |  |

---

# 第1编　Python 基础（2026-12-24 – 2027-01-22，4 周 × 12 节 = 48 节 / 384 款）

> 每周 6 天（周一–周六）× 每天 2 节 ≈ 45–50 分钟；01-21、01-22 为缓冲日；01-25 起接第2编。
> **详细版入口**：第1编另有逐款带完整代码、报错示例的展开文件 → `Python后端开发学习计划_第1编_详细版.md`。
> 工作目录：`D:\Windows\TaiwanElection\study\py-basics\`（节1 创建）；证据目录：`study\成果\`。

## 第1章　Python 起步：运行、变量与字符串（第 1 周 · 节 1–12 · 12 节 / 96 款）

### 第 1 天（12-24 周四）让 Python 跑起来、读懂报错

#### 节 1　装好并跑起来：命令行、脚本文件、交互模式（20 分钟）

- [ ] 1. 新建工作目录：`New-Item -ItemType Directory D:\Windows\TaiwanElection\study\py-basics -Force`，然后 `cd D:\Windows\TaiwanElection\study\py-basics`
- [ ] 2. 设 `$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"`，运行 `& $py --version`，**看到** `Python 3.13.x`
- [ ] 3. 运行 `& $py -c "print('hello')"`，**看到** 输出 `hello`
- [ ] 4. 新建 `hello.py`，在里面写一行 `print("你好，Python")`
- [ ] 5. 运行 `& $py hello.py`，**看到** `你好，Python`
- [ ] 6. 运行 `& $py` 进入交互模式：输入 `1 + 2` 回车**看到** `3`，输入 `exit()` 退出
- [ ] 7. 在 `hello.py` 加一行 `print(1 + 2)` 再运行一次，**看到**两行输出
- [ ] 8. 把版本号与两段输出存 `study\成果\Day01_1.txt`

#### 节 2　print、注释与看懂报错（20 分钟）

- [ ] 9. 在 `hello.py` 写三行 `print`：整数 `1`、字符串 `"a"`、表达式 `2 * 3`，注意字符串要带引号
- [ ] 10. 运行看三行输出；故意删掉一个引号再运行，**看到** `SyntaxError`
- [ ] 11. 读报错：最后一行是错误类型 + 说明，上面几行有 `File "...", line N` 给出错行号；把引号补回去
- [ ] 12. 在文件顶部加注释 `# 我的第一个 Python 文件`，运行结果不变
- [ ] 13. 写 `print("a", "b")` **看到** `a b`；再写 `print("a", "b", sep="-")` **看到** `a-b`
- [ ] 14. 写 `print("hi", end="")` 后再写 `print("there")`，**看到**在同一行输出 `hithere`
- [ ] 15. 写 `# print("这行不会执行")`，运行确认它没执行
- [ ] 16. 把 SyntaxError 原文前 2 行抄进 `study\成果\Day01_2.txt`

### 第 2 天（12-25 周五）变量、数字与运算

#### 节 3　变量、赋值与类型（20 分钟）

- [ ] 17. 写 `name = "小明"`、`age = 18`、`score = 91.5`，`print(name, age, score)`
- [ ] 18. 写 `x = 1`，再 `x = x + 1`，`print(x)` **看到** 2
- [ ] 19. 写 `a, b = 1, 2` 再 `a, b = b, a`，`print(a, b)` **看到**交换成 `2 1`
- [ ] 20. 用 `type()` 看四类值：`print(type(1), type("1"), type(1.0), type(True))`
- [ ] 21. 故意写 `1abc = 5` 运行，**看到** `SyntaxError`（变量名不能以数字开头），改回合法名
- [ ] 22. 写 `x = "hello"` 后 `print(x + 1)` **看到** `TypeError`，把 `x` 改成数字再跑
- [ ] 23. 用注释写下 4 条命名规则：只能字母/数字/下划线、不能数字开头、区分大小写、不能用关键字
- [ ] 24. 把输出存 `study\成果\Day02_3.txt`

#### 节 4　数字与运算（20 分钟）

- [ ] 25. 写 `print(7 + 3, 7 - 3, 7 * 3, 7 / 3)`，**看到** `/` 的结果是小数
- [ ] 26. 写 `print(7 // 3, 7 % 3, 2 ** 10)`，用注释标出整除 / 取余 / 幂
- [ ] 27. 算一题：23 个苹果分给 5 人，每人几个、剩几个——用 `//` 和 `%` 算并 `print`
- [ ] 28. 写 `print(0.1 + 0.2)`，**看到** `0.30000000000000004`，注释一句：float 是二进制近似
- [ ] 29. 写 `print(round(3.14159, 2))`，**看到** `3.14`
- [ ] 30. 写 `n = 10`，`n += 5`，`n *= 2`，`print(n)` **看到** `30`
- [ ] 31. 各写一行并打印：`abs(-5)`、`max(3, 9, 4)`、`min(3, 9, 4)`
- [ ] 32. 把「分苹果」程序与输出存 `study\成果\Day02_4.txt`

### 第 3 天（12-26 周六）字符串

#### 节 5　字符串基础：拼接、f-string、索引（20 分钟）

- [ ] 33. 写 `s = "Hello, Python"`，`print(len(s))` **看到** 13
- [ ] 34. 打印 `s[0]`、`s[-1]` **看到** `H`、`n`；打印 `s[0:5]` **看到** `Hello`
- [ ] 35. 写 `print(s + "!")` 看拼接；写 `print("ha" * 3)` **看到** `hahaha`
- [ ] 36. 用 f-string：`name = "小明"`、`age = 18`，`print(f"{name} 今年 {age} 岁")`
- [ ] 37. 在 f-string 里放表达式：`print(f"明年 {age + 1} 岁")`，**看到** 19
- [ ] 38. 写 `print(f"{3.14159:.2f}")` **看到** `3.14`；写 `print(f"{'hi':>5}")` 看右对齐
- [ ] 39. 试 `s[0] = "h"` 运行，**看到** `TypeError`（字符串不可改）
- [ ] 40. 把输出存 `study\成果\Day03_5.txt`

#### 节 6　字符串方法：strip / split / replace / join / in（20 分钟）

- [ ] 41. 写 `s = "  Hello, Python  "`，打印 `repr(s.strip())`，**看到**首尾空格被去掉
- [ ] 42. 写 `print("a,b,c".split(","))`，**看到** `['a', 'b', 'c']`
- [ ] 43. 写 `print("hello".replace("l", "L"))`，**看到** `heLLo`
- [ ] 44. 写 `print(" ".join(["a", "b", "c"]))`，**看到** `a b c`
- [ ] 45. 写 `print("python" in "I love Python")` 和 `print("Python".lower() in "i love python")`，看大小写敏感
- [ ] 46. 写 `print("hello".upper(), "HELLO".lower(), "hello".capitalize())`
- [ ] 47. 写 `print(s.strip().split(","))`，先猜结果再运行
- [ ] 48. 综合：把 `" 2026-12-24 "` 去空格后按 `-` 拆成三个元素并打印，输出存 `study\成果\Day03_6.txt`

### 第 4 天（12-28 周一）布尔、输入与类型转换

#### 节 7　布尔与比较（20 分钟）

- [ ] 49. 写 `print(3 > 2, 3 == 3, 3 != 3, 3 >= 4)`，**看到** `True False False False`
- [ ] 50. 写 `print(1 == 1.0, 1 == True, "1" == 1)`，注释后两个为什么（数值相等即相等；字符串和数字不相等）
- [ ] 51. 写 `print(3 > 2 and 2 > 5, 3 > 2 or 2 > 5, not True)`
- [ ] 52. 写 `age = 20`，`print(age >= 18 and age < 60)`
- [ ] 53. 写 `x = 5`，`print(0 < x < 10)` 看链式比较
- [ ] 54. 写 `print(bool(0), bool(1), bool(""), bool("a"), bool([]), bool([1]))`，注释「空的东西是 False」
- [ ] 55. 写 `a = [1, 2]; b = [1, 2]; b2 = a; print(a == b, a is b, a is b2)`，看 `==` 与 `is` 区别
- [ ] 56. 把输出存 `study\成果\Day04_7.txt`

#### 节 8　input 与类型转换（20 分钟）

- [ ] 57. 写 `name = input("请输入名字：")`，`print("你好，" + name)`，运行输入「小明」看输出
- [ ] 58. 写 `n = input("请输入数字：")`，`print(n + "1")`，输入 `5` **看到** `51`（input 回来是字符串）
- [ ] 59. 改成 `n = int(input("请输入数字："))`，`print(n + 1)`，输入 `5` **看到** `6`
- [ ] 60. 写 `print(int("42"), float("3.14"), str(42), int(3.9))`，注释 `int(3.9)` 是截断
- [ ] 61. 写 `print(int("abc"))`，**看到** `ValueError`
- [ ] 62. 写 `print(float("1.5") + 1)`，再试 `print(int("1.5"))` **看到**报错，对比
- [ ] 63. 写 BMI 小输入：身高、体重两个 input 转 float，输出 `体重 / 身高**2` 保留 1 位小数
- [ ] 64. 把输出存 `study\成果\Day04_8.txt`

### 第 5 天（12-29 周二）None、报错与综合小练习

#### 节 9　None 与真值判断（20 分钟）

- [ ] 65. 写 `x = None`，`print(x, type(x))`，**看到** `None <class 'NoneType'>`
- [ ] 66. 写 `print(x is None, x == None)`，注释：判空推荐 `is None`
- [ ] 67. 写 `print(bool(None), bool(0), bool(""), bool([]), bool({}))`，全为 `False`
- [ ] 68. 写 `if not []: print("空列表是假")`，确认打印
- [ ] 69. 写 `d = {"a": 1}`，`print(d.get("b"))` **看到** `None`；而 `d["b"]` 会 `KeyError`
- [ ] 70. 写 `v = d.get("b"); print("没有" if v is None else v)`，**看到** `没有`
- [ ] 71. 用注释写：`None` 不等于 `0`、`""`、`False`，但它们的布尔值都是 `False`
- [ ] 72. 把输出存 `study\成果\Day05_9.txt`

#### 节 10　常见报错速认与 print 调试（20 分钟）

- [ ] 73. 写 `print(undeclared_var)` 运行，**看到** `NameError: name ... is not defined`
- [ ] 74. 写 `print("abc" + 1)` 运行，**看到** `TypeError`
- [ ] 75. 写 `print(int("abc"))` 运行，**看到** `ValueError`
- [ ] 76. 写 `d = {}; print(d["k"])` 运行，**看到** `KeyError: 'k'`
- [ ] 77. 写 `print(1 / 0)` 运行，**看到** `ZeroDivisionError`
- [ ] 78. 抄一条完整 traceback，从下往上圈出「错误类型 → 文件与行号 → 出错代码」
- [ ] 79. 写 `x = 5; print(f"x={x!r}")`，在出错行前加一条打印变量看它当时的值（print 调试）
- [ ] 80. 存 `study\成果\Day05_10.txt`：5 类错误的「错法 → 类型」列表

#### 节 11　综合：自我介绍卡小程序（20 分钟）

- [ ] 81. 新建 `card.py`：用 3 个 `input` 收姓名、年龄、城市（年龄用 `int()` 转）
- [ ] 82. 用 f-string 输出 3 行：`姓名：…`、`约出生于：2027 − 年龄`、`城市：…`
- [ ] 83. 用 `len(name)` 输出名字字数
- [ ] 84. 把姓名处理成 `name.strip()`，输入带前后空格的名字验证被去掉
- [ ] 85. 输入年龄时故意输入 `abc`，**看到** `ValueError`，先注释「下一章用 try 处理」
- [ ] 86. 加一行输出大写姓名（输入英文名试 `upper()`）
- [ ] 87. 运行两遍：正常输入一遍、带空格 + 英文名一遍
- [ ] 88. 两遍输出都存 `study\成果\Day06_11.txt`

#### 节 12　第 1 章验收（20 分钟）

- [ ] 89. 合上笔记闭卷写 5 题 ①`print(3 + 4)` 与 `print(7 / 2)`；②把 `"  abc "` 去空格并转大写；③f-string 输出 `张三 20 岁`；④判断 15 是否在 10–20 之间；⑤把 `"1"` 转成整数再加 1
- [ ] 90. 每题自己运行验证，对的打勾，错的用红笔标出
- [ ] 91. 不查资料写出 4 类报错名：`NameError`、`TypeError`、`ValueError`、`SyntaxError`
- [ ] 92. 在仓库根运行 `git -C D:\Windows\TaiwanElection add study/py-basics` 和 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第1章"`（若无 git 仓库：`git init` 后再做）
- [ ] 93. 运行 `git -C D:\Windows\TaiwanElection status --short` 看有没有漏
- [ ] 94. 把 5 题代码与结果存 `study\成果\Day06_12.txt`
- [ ] 95. 打开问题表，若能解决 1 条就解决 1 条
- [ ] 96. 在问题表顶部写 `第1章完成（节1–12）`

## 第2章　流程控制与数据结构（第 2–3 周 · 节 13–24 · 12 节 / 96 款）

### 第 7 天（12-31 周四）分支与循环

#### 节 13　if / elif / else（20 分钟）

- [ ] 97. 写 `score = 85`，`if score >= 90: print("优")` / `elif score >= 80: print("良")` / `else: print("加油")`，**看到** `良`
- [ ] 98. 把 `score` 改成 95 再跑；改成 60 再跑
- [ ] 99. 写 `if score >= 60: print("过")` 和 `else: print("没过")`，注意冒号与 4 空格缩进
- [ ] 100. 故意把 `else:` 那一行的缩进改错，**看到** `IndentationError`，改回
- [ ] 101. 写嵌套 if：`age = 15`，外层 `if age >= 18:` 里再放一层 `if age >= 60:`
- [ ] 102. 写 `if not (score < 60): print("及格")`
- [ ] 103. 写注释：`elif` 可多个、`else` 最多一个、条件从上往下短路
- [ ] 104. 存 `study\成果\Day07_13.txt`

#### 节 14　for 循环与 range（20 分钟）

- [ ] 105. 写 `for i in range(5): print(i)`，**看到** 0 1 2 3 4
- [ ] 106. 写 `for i in range(1, 6): print(i)`，**看到** 1–5
- [ ] 107. 写 `for i in range(0, 10, 2): print(i)`，**看到** 0 2 4 6 8
- [ ] 108. 写 `for i in range(5, 0, -1): print(i)`，**看到**倒序
- [ ] 109. 写 `total = 0`，`for i in range(1, 101): total += i`，`print(total)` **看到** `5050`
- [ ] 110. 写 `for c in "abc": print(c)`，看遍历字符串
- [ ] 111. 写 `for i in range(3): print("第", i, "次")`
- [ ] 112. 把 1–100 的和与输出存 `study\成果\Day07_14.txt`

### 第 8 天（01-01 周五）while 与循环嵌套

#### 节 15　while 与 break / continue（20 分钟）

- [ ] 113. 写 `i = 0`；`while i < 5: print(i); i += 1`，**看到** 0–4
- [ ] 114. 注释掉 `i += 1` 跑 2 秒看死循环，`Ctrl+C` 停掉；注释：忘了自增会死循环
- [ ] 115. 写 `for i in range(10): if i == 3: break; print(i)`，**看到**只打印 0 1 2
- [ ] 116. 写 `for i in range(5): if i % 2 == 0: continue; print(i)`，**看到**只打印 1 3
- [ ] 117. 写 `while True:` + `input` 猜数字（目标 7），猜中 `break`
- [ ] 118. 写 while 循环从 `input` 读 n 算 1+2+…+n
- [ ] 119. 注释：`break` 结束整个循环，`continue` 跳过本次
- [ ] 120. 存 `study\成果\Day08_15.txt`

#### 节 16　循环嵌套与综合（20 分钟）

- [ ] 121. 两层 for 打印 3×3 星号方块（内层 `print("*", end="")`，外层结束 `print()`）
- [ ] 122. 打印九九乘法表：外层 `range(1, 10)`，内层 `range(1, i + 1)`，`print(f"{j}x{i}={i*j}", end="\t")`
- [ ] 123. 写 `for i in range(1, 4): for j in range(1, 4): print(i, j)`，观察执行顺序
- [ ] 124. 给 `scores = [90, 55, 78, 62, 85]`，用 for 统计 ≥60 的人数
- [ ] 125. 写 `print(sum(scores), max(scores), min(scores), len(scores))`
- [ ] 126. 用 `for i, s in enumerate(scores)` 找最高分的下标，先猜再跑
- [ ] 127. 注释：`enumerate` 同时给下标和值
- [ ] 128. 存 `study\成果\Day08_16.txt`

### 第 9 天（01-02 周六）列表

#### 节 17　列表基础与切片（20 分钟）

- [ ] 129. 写 `a = [3, 1, 2]`，打印 `a[0]`、`a[-1]`、`len(a)`
- [ ] 130. 写 `a[0] = 99`，看列表可改（对比字符串不可改）
- [ ] 131. 各打印一次：`a[0:2]`、`a[:2]`、`a[2:]`、`a[::2]`、`a[::-1]`
- [ ] 132. 写 `a.append(4)`，再 `a.insert(0, 0)`，打印 `a`
- [ ] 133. 写 `print(a.pop())`、`a.remove(1)`、`a.clear()`，每步打印看变化
- [ ] 134. 写 `b = a.copy()` 后改 `b`，确认 `a` 不变
- [ ] 135. 写 `b = a` 后改 `b`，确认 `a` 也变了——注释：一个是复制，一个是别名
- [ ] 136. 存 `study\成果\Day09_17.txt`

#### 节 18　列表方法与排序（20 分钟）

- [ ] 137. 写 `scores = [78, 90, 85, 60]`，`print(scores.sort())` **看到** `None`（原地排序，不返回值）
- [ ] 138. 再 `print(scores)` **看到**升序排列的结果
- [ ] 139. 写 `print(sorted(scores, reverse=True))`，确认原列表没变
- [ ] 140. 各写一行并打印：`scores.append(75)`、`scores.extend([55, 88])`、`scores.count(90)`、`scores.index(85)`
- [ ] 141. 写 `words = ["apple", "hi", "banana"]`，`print(sorted(words, key=len))`
- [ ] 142. 写 `print(90 in scores, "a" in words)` 看成员运算符
- [ ] 143. 写 `print(len(scores), sum(scores) / len(scores))` 看个数与平均分
- [ ] 144. 存 `study\成果\Day09_18.txt`

### 第 10 天（01-04 周一）元组、集合、字典

#### 节 19　元组与集合（20 分钟）

- [ ] 145. 写 `t = (1, 2, 3)`，打印 `t[0]`、`len(t)`；试 `t[0] = 5` **看到** `TypeError`
- [ ] 146. 写 `a, b = (1, 2)` 和 `x, *rest = [1, 2, 3, 4]`，看解包
- [ ] 147. 写 `print(type(()), type((5)))`，注释 `(5)` 是整数不是元组
- [ ] 148. 写 `s = {1, 2, 2, 3}`，`print(s)` **看到**自动去重
- [ ] 149. 写 `s.add(4)`、`s.discard(1)`，各打印
- [ ] 150. 写 `a = {1, 2, 3}`、`b = {2, 3, 4}`，打印 `a & b`、`a | b`、`a - b`
- [ ] 151. 写 `print(list(set([1, 1, 2, 3])))` 看用集合去重
- [ ] 152. 注释：元组不可变、集合去重；存 `study\成果\Day10_19.txt`

#### 节 20　字典基础（20 分钟）

- [ ] 153. 写 `d = {"name": "小明", "age": 18}`，`print(d["name"])`
- [ ] 154. 写 `d["city"] = "重庆"` 新增、`d["age"] = 19` 修改，打印 `d`
- [ ] 155. 写 `print(d.get("x", "没有"))`，再试 `d["x"]` **看到** `KeyError`
- [ ] 156. 写 `for k in d: print(k)`、`for v in d.values(): print(v)`、`for k, v in d.items(): print(k, v)`
- [ ] 157. 写 `print("name" in d, len(d))`
- [ ] 158. 写 `d.pop("city")` 后打印 `d.keys()`、`d.values()`
- [ ] 159. 写 `print(list(d.items()))`
- [ ] 160. 存 `study\成果\Day10_20.txt`

### 第 11 天（01-05 周二）嵌套数据与推导式

#### 节 21　嵌套数据：列表套字典（JSON 的形状）（20 分钟）

- [ ] 161. 写 `todos = [{"id": 1, "title": "买菜", "done": False}, {"id": 2, "title": "写代码", "done": True}]`
- [ ] 162. 写 `print(todos[0]["title"])`，**看到** `买菜`
- [ ] 163. 写 `for t in todos: print(t["id"], t["title"], t["done"])`
- [ ] 164. 用列表推导式取未完成的：`print([t["title"] for t in todos if not t["done"]])`
- [ ] 165. 写 `todos.append({"id": 3, "title": "跑步", "done": False})`，再遍历
- [ ] 166. 写 `next_id = max(t["id"] for t in todos) + 1`，打印看 4
- [ ] 167. 写 `user = {"name": "小明", "addr": {"city": "重庆", "zip": "400000"}}`，打印 `user["addr"]["city"]`
- [ ] 168. 存 `study\成果\Day11_21.txt`

#### 节 22　推导式（20 分钟）

- [ ] 169. 写 `print([x * 2 for x in range(5)])`，**看到** `[0, 2, 4, 6, 8]`
- [ ] 170. 写 `print([x for x in range(10) if x % 2 == 1])`
- [ ] 171. 写 `print([x.upper() for x in ["a", "b"]])`
- [ ] 172. 写字典推导：`print({x: x * x for x in range(4)})`
- [ ] 173. 写集合推导：`print({x % 3 for x in range(9)})`
- [ ] 174. 把第 1 条改写成一模一样的 for 循环版，放注释里对比
- [ ] 175. 写 `print([len(w) for w in "the quick brown fox".split()])`
- [ ] 176. 存 `study\成果\Day11_22.txt`

### 第 12 天（01-06 周三）词频统计与第 2 章验收

#### 节 23　综合：词频统计（20 分钟）

- [ ] 177. 写 `text = "a b c a b a"`、`words = text.split()`，打印 `words`
- [ ] 178. 写 `count = {}`；`for w in words: count[w] = count.get(w, 0) + 1`；打印 count **看到** a:3 b:2 c:1
- [ ] 179. 写 `from collections import Counter; print(Counter(words))`，对照结果
- [ ] 180. 写 `top = sorted(count.items(), key=lambda kv: kv[1], reverse=True)`，打印
- [ ] 181. 写 `for w, n in top[:3]: print(w, n)`
- [ ] 182. 换成带标点的一句文本：先 `.replace(",", "").replace(".", "").lower()` 再统计
- [ ] 183. 注释：为什么用 `count.get(w, 0)` 而不是 `count[w]`（不报 KeyError）
- [ ] 184. 存 `study\成果\Day12_23.txt`

#### 节 24　第 2 章验收（20 分钟）

- [ ] 185. 闭卷 5 题：①打出 1–100 中能被 3 整除的数；②`[3, 1, 2]` 升序排序并打印；③用字典数 `"hi hi bye"` 词频；④用推导式求 `[1, 2, 3]` 的平方列表；⑤读 `[{"name": "a", "score": 80}, {"name": "b", "score": 60}]` 打印两人姓名和分数
- [ ] 186. 每题运行验证，错的用红笔标出
- [ ] 187. 不查资料说出：list 与 tuple 的区别、`sort` 与 `sorted` 的区别
- [ ] 188. `git -C D:\Windows\TaiwanElection add study/py-basics` 并 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第2章"`
- [ ] 189. 打开问题表，关掉已解决的条目
- [ ] 190. 把 5 题代码与结果存 `study\成果\Day12_24.txt`
- [ ] 191. 自查第 1–2 章所有 `[ ]`，没打勾的补上
- [ ] 192. 在问题表顶部写 `第2章完成（节13–24）`

## 第3章　函数、模块与工程工具（第 3–4 周 · 节 25–36 · 12 节 / 96 款）

### 第 13 天（01-07 周四）函数入门

#### 节 25　def 函数：参数、返回值（20 分钟）

- [ ] 193. 定义 `def add(a, b): return a + b`，`print(add(2, 3))` **看到** 5
- [ ] 194. 定义 `def hello(name): print("hi", name)`，`print(hello("小明"))`，**看到**先打印 `hi 小明` 再打印 `None`
- [ ] 195. 写 `def greet(name, greeting): return f"{greeting}，{name}"`，调用 `greet("小明", "你好")`
- [ ] 196. 调 `greet("你好", "小明")`，看它也能跑但语义反了——注释：位置参数按顺序对号
- [ ] 197. 写 `def is_even(n): return n % 2 == 0`，打印 `is_even(4)`、`is_even(5)`
- [ ] 198. 写 `def stats(nums): return min(nums), max(nums), sum(nums)`，用 `lo, hi, s = stats([1, 2, 3])` 解包
- [ ] 199. 在 `add` 函数体第一行加 `"""返回两数之和"""`，`print(add.__doc__)` 能看到
- [ ] 200. 存 `study\成果\Day13_25.txt`

#### 节 26　参数进阶：默认值、关键字、*args、**kwargs（20 分钟）

- [ ] 201. 写 `def greet(name="朋友"): return f"你好，{name}"`，`greet()` 与 `greet("小明")` 各调一次
- [ ] 202. 写 `def f(a, b=10, c=20): return a + b + c`，分别 `f(1)`、`f(1, 2)`、`f(1, c=5)` 打印
- [ ] 203. 写关键字打乱顺序：`print(f(c=1, b=2, a=3))`
- [ ] 204. 写 `def total(*nums): return sum(nums)`，`print(total(1, 2, 3))`；`print(type(nums))` **看到** tuple
- [ ] 205. 写 `def show(**kw): print(kw)`，`show(a=1, b=2)` **看到** `{'a': 1, 'b': 2}`
- [ ] 206. 写 `def mixed(x, *args, **kwargs): print(x, args, kwargs)`，调 `mixed(1, 2, 3, k=4)`
- [ ] 207. 注释：默认参数、关键字参数、可变参数的用途各一句
- [ ] 208. 存 `study\成果\Day13_26.txt`

### 第 14 天（01-08 周五）作用域与函数是对象

#### 节 27　作用域与可变默认参数坑（20 分钟）

- [ ] 209. 写函数内 `x = 10`、函数外 `x = 1`，调用后 `print(x)` **看到**还是 1
- [ ] 210. 写 `count = 0`，在函数里用 `global count` 再 `count += 1`，调两次看结果——注释：少用 global
- [ ] 211. 写经典坑：`def add_item(item, lst=[]): lst.append(item); return lst`；调 `add_item(1)`、`add_item(2)`，**看到**第二次结果串了
- [ ] 212. 改成 `def add_item(item, lst=None): lst = [] if lst is None else lst; ...`，再调两次确认互不影响
- [ ] 213. 注释：默认参数只在定义时算一次，所以别用 `[]`、`{}` 当默认值
- [ ] 214. 写 `def pow2(x, n=2): return x ** n`，调 `pow2(3)` 看 9
- [ ] 215. 把「坑」与「修法」各写一句进笔记
- [ ] 216. 存 `study\成果\Day14_27.txt`

#### 节 28　函数是对象：传函数、返回函数（20 分钟）

- [ ] 217. 写 `def double(x): return x * 2`，`f = double; print(f(3))`，看函数可以赋给变量
- [ ] 218. 写 `def apply(func, value): return func(value)`，`print(apply(double, 5))` **看到** 10
- [ ] 219. 写 `funcs = [double, abs, str]`，`for fn in funcs: print(fn(-123))` 看每个函数各自生效
- [ ] 220. 写 `def make_multiplier(n): def inner(x): return x * n; return inner`，`times3 = make_multiplier(3); print(times3(4))` **看到** 12
- [ ] 221. 写 `def compose(f, g): return lambda x: f(g(x))`，`print(compose(double, double)(3))` **看到** 12
- [ ] 222. 写 `print(sorted([(1, "b"), (2, "a")], key=lambda p: p[1]))`
- [ ] 223. 注释：`sorted(key=…)`、`Depends(…)` 收的都是函数对象
- [ ] 224. 存 `study\成果\Day14_28.txt`

### 第 15 天（01-09 周六）lambda 与模块

#### 节 29　lambda 与 sorted 的 key（20 分钟）

- [ ] 225. 写 `f = lambda x: x + 1`，`print(f(1))` **看到** 2；注释：lambda 只能写一个表达式
- [ ] 226. 写 `print((lambda a, b: a * b)(3, 4))` **看到** 12
- [ ] 227. 写 `people = [{"name": "b", "age": 30}, {"name": "a", "age": 20}]`，`sorted(people, key=lambda p: p["age"])`
- [ ] 228. 按多字段排：`sorted(people, key=lambda p: (p["age"], p["name"]))`
- [ ] 229. 写 `max(people, key=lambda p: p["age"])` 找年龄最大者
- [ ] 230. 写 `sorted(["banana", "apple", "cherry"], key=lambda w: w[-1])` 按末字母排
- [ ] 231. 笔记写一句：lambda 只是匿名函数写法，`def` 能做的它只适合单表达式
- [ ] 232. 存 `study\成果\Day15_29.txt`

#### 节 30　模块与 import（20 分钟）

- [ ] 233. 新建 `tools.py`：写 `def shout(s): return s.upper() + "!"` 和 `VERSION = "1.0"`
- [ ] 234. 新建 `use_tools.py`：`import tools`，`print(tools.shout("hi"), tools.VERSION)`
- [ ] 235. 改成 `from tools import shout`，再调 `shout("hi")`
- [ ] 236. 写 `import tools as t`，调 `t.shout("hi")`
- [ ] 237. 写 `import math`，`print(math.sqrt(16), math.pi)`
- [ ] 238. 在 `tools.py` 底部加 `if __name__ == "__main__": print("直接运行 tools.py")`：直接运行 `tools.py` 会打印，运行 `use_tools.py` 不打印
- [ ] 239. 注释：一个 `.py` 就是一个模块；`__main__` 块只在直接运行时执行
- [ ] 240. 存 `study\成果\Day15_30.txt`

### 第 16 天（01-11 周一）标准库

#### 节 31　标准库：os / sys / pathlib（20 分钟）

- [ ] 241. 写 `import os`，`print(os.getcwd())`、`print(os.listdir("."))`
- [ ] 242. 写 `import sys`，`print(sys.version)`、`print(sys.argv)`；运行 `& $py use_tools.py a b` 看 `sys.argv` 里有什么
- [ ] 243. 写 `from pathlib import Path`，`p = Path(".")`，`print(p.resolve())`
- [ ] 244. 写 `f = p / "demo.txt"`，`print(f)`，`print(f.exists())`
- [ ] 245. 写 `print(Path.home(), Path.cwd())`
- [ ] 246. 写 `Path("tmp_test").mkdir(exist_ok=True)`，再 `os.listdir(".")` 看到它
- [ ] 247. 写 `print(sys.platform)` **看到** `win32`
- [ ] 248. 存 `study\成果\Day16_31.txt`

#### 节 32　标准库：json 与 datetime（20 分钟）

- [ ] 249. 写 `import json`；`data = {"id": 1, "title": "买菜", "done": False}`；`s = json.dumps(data)`；打印 `s`
- [ ] 250. 写 `print(json.dumps(data, ensure_ascii=False))` 看中文原样输出
- [ ] 251. 写 `print(json.dumps(data, ensure_ascii=False, indent=2))` 看缩进
- [ ] 252. 写 `d2 = json.loads(s); print(d2["title"], type(d2))`
- [ ] 253. 写 `from datetime import datetime, timedelta`；`print(datetime.now())`；`print(datetime.now() + timedelta(days=7))`
- [ ] 254. 写 `print(datetime.now().strftime("%Y-%m-%d %H:%M"))`
- [ ] 255. 写 `print(json.dumps([1, 2], indent=1))` 看列表也能 dumps
- [ ] 256. 存 `study\成果\Day16_32.txt`

### 第 17 天（01-12 周二）pip、虚拟环境与读报错

#### 节 33　pip 与虚拟环境 venv（20 分钟）

- [ ] 257. 在 `study\py-basics` 下运行 `& $py -m venv .venv`，`Get-ChildItem .venv\Scripts` 看到 `python.exe`
- [ ] 258. 运行 `.venv\Scripts\python.exe -m pip --version`，看到版本号
- [ ] 259. 激活：`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 后 `.\.venv\Scripts\Activate.ps1`，再 `pip --version` 看路径在 `.venv` 里
- [ ] 260. 运行 `pip install requests`，**看到** `Successfully installed ...`
- [ ] 261. 运行 `pip list` 看包；`pip freeze > requirements.txt`；`Get-Content requirements.txt` 看内容
- [ ] 262. 验证隔离：`& $py -m venv C:\Temp\vtest`，`C:\Temp\vtest\Scripts\python.exe -m pip list` 里没有 requests
- [ ] 263. `Remove-Item -Recurse -Force C:\Temp\vtest`，再 `cd` 回 `study\py-basics`
- [ ] 264. 存 `study\成果\Day17_33.txt`（pip list 前几行 + requirements.txt）

#### 节 34　读 traceback 与提问模板（20 分钟）

- [ ] 265. 写一个故意报错的脚本：`open("nofile.txt")`，运行看完整 traceback
- [ ] 266. 从下往上读：最后一行（错误类型 + 消息）→ 上面一行（文件与行号）→ 再往上（函数调用栈）
- [ ] 267. 给问题表填一行：症状 / 命令 / 报错前 3 行 / 试过什么
- [ ] 268. 写 AI 提问模板：我做了什么 → 期望 → 实际（贴最后 3 行报错）→ 已试过什么
- [ ] 269. 用这个模板问一次「为什么 FileNotFoundError」，对照自己排查的结论
- [ ] 270. 打开 `https://docs.python.org/zh-cn/3/`，搜 `list.append`，看它的签名与例子
- [ ] 271. 笔记写：报错先看最后一行；报错是朋友
- [ ] 272. 把模板存 `study\成果\Day17_34.txt`

### 第 18 天（01-13 周三）综合与第 3 章验收

#### 节 35　综合：把词频统计改成模块（20 分钟）

- [ ] 273. 新建 `wordcount.py`，写 `def count_words(text): ...` 返回 dict（用节 23 的方法）
- [ ] 274. 写 `def top_n(count, n=3): ...` 返回前 n 项（`sorted(..., key=lambda kv: kv[1], reverse=True)`）
- [ ] 275. 写 `def clean(text): ...` 去标点转小写
- [ ] 276. 写 `if __name__ == "__main__":` 块，用一段固定文本调用并打印
- [ ] 277. 新建 `use_wordcount.py`：`from wordcount import count_words, top_n, clean`，再跑一遍
- [ ] 278. 分别运行两个文件，确认结果一致
- [ ] 279. 注释：拆模块的 3 个好处——复用、测试、能被别人 import
- [ ] 280. 存 `study\成果\Day18_35.txt`

#### 节 36　第 3 章验收（20 分钟）

- [ ] 281. 闭卷写 `def calc(a, b, op="+"):` 支持 `+ - * /` 并返回结果
- [ ] 282. 闭卷写 `def count_key(words):` 返回词频 dict
- [ ] 283. 闭卷各写一句：`*args` 是什么、`**kwargs` 是什么、`if __name__ == "__main__"` 干什么
- [ ] 284. 写出可变默认参数 `lst=[]` 的坑与改法
- [ ] 285. 运行前两题验证，错的标红
- [ ] 286. `git -C D:\Windows\TaiwanElection add study/py-basics` 并 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第3章"`
- [ ] 287. 更新问题表，清 1 条
- [ ] 288. 存 `study\成果\Day18_36.txt`，问题表顶部写 `第3章完成（节25–36）`

## 第4章　文件、异常、类与类型注解（第 4 周 · 节 37–48 · 12 节 / 96 款）

### 第 19 天（01-14 周四）文件读写

#### 节 37　读写文件与 with（20 分钟）

- [ ] 289. 写 `f = open("note.txt", "w", encoding="utf-8")`；`f.write("第一行\n")`；`f.close()`
- [ ] 290. 用 `with open("note.txt", encoding="utf-8") as f: print(f.read())` 读回第一行
- [ ] 291. 用 `with open("note.txt", "a", encoding="utf-8") as f: f.write("第二行\n")` 追加
- [ ] 292. 用 with 读全：`with open(...) as f: content = f.read()`，打印 content
- [ ] 293. 逐行读：`with open(...) as f: for line in f: print(line.strip())`
- [ ] 294. 写 `readlines()` 看返回的是列表
- [ ] 295. 用 `"w"` 模式再写一次短内容，确认原文件被清空只剩新的；注释 `w` 会覆盖
- [ ] 296. 存 `study\成果\Day19_37.txt`

#### 节 38　pathlib 与目录操作（20 分钟）

- [ ] 297. `from pathlib import Path`；`p = Path("note.txt")`；`print(p.exists(), p.suffix, p.name, p.stem, p.parent)`
- [ ] 298. `print(p.read_text(encoding="utf-8"))`；用 `p.write_text("abc", encoding="utf-8")` 写
- [ ] 299. 写 `print(p.stat().st_size)` 看字节数
- [ ] 300. `d = Path("data"); d.mkdir(exist_ok=True)`；`f = d / "a.txt"; f.write_text("hi", encoding="utf-8")`
- [ ] 301. 写 `for x in d.iterdir(): print(x.name)`，再写 `for x in d.glob("*.txt"): print(x)`
- [ ] 302. 写 `print(f.absolute())`
- [ ] 303. 清理：`f.unlink()`、`d.rmdir()`（或 `import shutil; shutil.rmtree("data")`）
- [ ] 304. 存 `study\成果\Day19_38.txt`

### 第 20 天（01-15 周五）异常处理

#### 节 39　try / except / else / finally（20 分钟）

- [ ] 305. 写 `try: n = int("abc")` 配 `except ValueError: print("不是数字")`
- [ ] 306. 写 `try: print(1 / 0)` 配 `except ZeroDivisionError as e: print("出错：", e)`
- [ ] 307. 写多个 except：一个接 `ValueError`、一个接 `ZeroDivisionError`，分别触发一次
- [ ] 308. 写 `except Exception as e:` 兜底并打印 `type(e).__name__`（注释：先具体后宽泛）
- [ ] 309. 写 try/except/else/finally 全套：成功走 `else` 打印「没出错」，最后 `finally` 打印「结束」
- [ ] 310. 写 `try: open("nofile.txt")` 配 `except FileNotFoundError: print("文件不存在")`
- [ ] 311. 注释：异常不捕获程序就崩；捕获了就继续往下走
- [ ] 312. 存 `study\成果\Day20_39.txt`

#### 节 40　raise 与自定义异常（20 分钟）

- [ ] 313. 写 `def set_age(n):` 若 `n < 0` 就 `raise ValueError("年龄不能为负")`，否则 `return n`
- [ ] 314. 调用 `set_age(-1)`，**看到** Traceback 里 `ValueError: 年龄不能为负`
- [ ] 315. 用 `try/except ValueError as e: print(e)` 包住调用，看只打印一行消息
- [ ] 316. 写 `class AgeError(Exception): pass`，写 `raise AgeError("太大了")`
- [ ] 317. 写 `try: ... except AgeError as e: print("抓到：", e)`
- [ ] 318. 写 `def get(d, k): if k not in d: raise KeyError(k); return d[k]`
- [ ] 319. 注释：`HTTPException(404, "…")` 和这里的 raise 是同一个思路
- [ ] 320. 存 `study\成果\Day20_40.txt`

### 第 21 天（01-16 周六）类与继承

#### 节 41　class 基础：__init__、属性、方法（20 分钟）

- [ ] 321. 写：

```python
class Dog:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def bark(self):
        return f"{self.name}: wang"
```

- [ ] 322. 写 `d = Dog("旺财", 3)`；`print(d.name, d.age)`；`print(d.bark())`
- [ ] 323. 写 `d.age = 4` 改属性；再加方法 `def birthday(self): self.age += 1`，调用后看 age
- [ ] 324. 写 `class Counter:` 带 `self.n = 0` 和 `def inc(self): self.n += 1`，调 3 次看 `n`
- [ ] 325. 写 `d2 = Dog("小白", 1)`，确认两个实例互不影响
- [ ] 326. 写类属性：类里加 `kind = "犬"`，`print(Dog.kind, d.kind)`
- [ ] 327. 注释：`self` 就是这个实例自己；`__init__` 在创建实例时自动调用
- [ ] 328. 存 `study\成果\Day21_41.txt`

#### 节 42　继承与 super（20 分钟）

- [ ] 329. 写 `class Animal:` 带 `__init__(self, name)` 和 `def speak(self): return "..."`（多行注意缩进）
- [ ] 330. 写 `class Cat(Animal): def speak(self): return "miao"`，`print(Cat("咪咪").speak())`
- [ ] 331. 写 `class Dog(Animal): def __init__(self, name, age): super().__init__(name); self.age = age`
- [ ] 332. 在子类方法里调 `super().speak()`
- [ ] 333. 写 `print(isinstance(Cat("a"), Animal))` 看 `True`
- [ ] 334. 写多态循环：`for a in [Cat("a"), Dog("b", 2)]: print(a.speak())`
- [ ] 335. 注释：继承复用父类代码；子类可重写方法
- [ ] 336. 存 `study\成果\Day21_42.txt`

### 第 22 天（01-18 周一）特殊方法与类型注解

#### 节 43　__repr__、__str__ 与 dataclass（20 分钟）

- [ ] 337. 不加方法时 `print(Dog("a", 1))`，**看到** `<__main__.Dog object at 0x...>`
- [ ] 338. 给 `Dog` 加 `def __repr__(self): return f"Dog({self.name!r}, {self.age})"`，再 print
- [ ] 339. 加 `def __str__(self): return f"{self.name}（{self.age}岁）"`，对比 `print(d)` 与 `print([d])`
- [ ] 340. 写 `from dataclasses import dataclass` 和一个 dataclass：

```python
@dataclass
class Todo:
    id: int
    title: str
    done: bool = False
```

- [ ] 341. 写 `t = Todo(1, "买菜")`；print t；`t2 = Todo(1, "买菜")`，`print(t == t2)` 看 `True`
- [ ] 342. 写 `t.done = True`，print
- [ ] 343. 注释：dataclass 自动生成 `__init__`、`__repr__`、`__eq__`
- [ ] 344. 存 `study\成果\Day22_43.txt`

#### 节 44　类型注解（20 分钟）

- [ ] 345. 写 `def add(a: int, b: int) -> int: return a + b`，print 结果
- [ ] 346. 写 `print(add("a", "b"))` 也能跑——注释：注解是给人和工具看的，运行时不会拦
- [ ] 347. 写 `x: int = 5`、`names: list[str] = ["a"]`、`d: dict[str, int] = {"a": 1}`
- [ ] 348. 写 `from typing import Optional`，`def find(name: str) -> Optional[str]: ...` 返回 str 或 None
- [ ] 349. 写 `def f(x: int | None = None) -> int: return 1 if x is None else x`
- [ ] 350. 写 `def greet(name: str, times: int = 1) -> str: return (name + " ") * times` 并调用
- [ ] 351. 注释：FastAPI 靠这些注解自动校验 + 生成 `/docs`
- [ ] 352. 存 `study\成果\Day22_44.txt`

### 第 23 天（01-19 周二）装饰器与综合项目（上）

#### 节 45　装饰器初识（20 分钟）

- [ ] 353. 写 `def deco(fn):` 里面 `def wrapper(): print("开始"); fn(); print("结束"); return wrapper`
- [ ] 354. 写 `def say(): print("hi")`，`say2 = deco(say)`，`say2()` **看到**三行
- [ ] 355. 用 `@deco` 写在 `def say():` 上一行，直接 `say()` 看同样三行
- [ ] 356. 改成支持带参函数：`def wrapper(*args, **kw): ... fn(*args, **kw) ...`
- [ ] 357. 写计时装饰器 `@timer`（内部 `t = time.time(); fn(); print(time.time() - t)`），装饰一个 `def slow(): time.sleep(0.2)`，**看到**约 0.2 秒
- [ ] 358. 注释：`@app.get("/")` 本质也是把函数注册给 FastAPI；`@` 等于 `say = deco(say)`
- [ ] 359. 笔记写一句：装饰器 = 接收函数、返回新函数的高阶函数
- [ ] 360. 存 `study\成果\Day23_45.txt`

#### 节 46　综合小项目：命令行待办 todo.py（上）（20 分钟）

- [ ] 361. 新建 `todo.py`：`from pathlib import Path`、`import json, sys`，定义 `DATA = Path("todos.json")`
- [ ] 362. 写 `def load():` 读 JSON 文件（不存在就返回 `[]`）
- [ ] 363. 写 `def save(todos):` 用 `json.dumps(todos, ensure_ascii=False, indent=2)` 写回
- [ ] 364. 写 `def next_id(todos): return max([t["id"] for t in todos], default=0) + 1`
- [ ] 365. 写 `def add(title):` 造 `{"id": next_id(todos), "title": title, "done": False}`，append 后 save
- [ ] 366. 写 `def ls():` 遍历打印 `[x] 1 买菜` / `[ ] 2 写代码`（done 打 x）
- [ ] 367. 在 `if __name__ == "__main__":` 里用 `sys.argv` 分派：`todo.py add 买菜`、`todo.py ls`
- [ ] 368. 运行 `& $py todo.py add 买菜`、`& $py todo.py ls`，`Get-Content todos.json` 看文件内容，存 `study\成果\Day23_46.txt`

### 第 24 天（01-20 周三）综合项目（下）与第 1 编总验收

#### 节 47　todo.py（下）：完成、删除、异常处理（20 分钟）

- [ ] 369. 写 `def done(tid):` 找到 id 设 `done = True` 后 save；找不到打印「不存在」
- [ ] 370. 写 `def rm(tid):` 用 `[t for t in todos if t["id"] != tid]` 过滤，看数量有没有变
- [ ] 371. 写 `def clear_done():` 删掉所有已完成的
- [ ] 372. 在 `__main__` 里补全分派：`add / ls / done / rm / clear`
- [ ] 373. 抓异常：`try: ... except ValueError: print("用法：todo.py add 买菜")`
- [ ] 374. 跑一整条链：`add` 两件 → `ls` → `done 1` → `ls` → `rm 2` → `ls`，确认 todos.json 同步变化
- [ ] 375. 注释：以后换成 FastAPI，`add / ls / done / rm` 就是四个路由函数
- [ ] 376. 存 `study\成果\Day24_47.txt`

#### 节 48　第 1 编总验收 + 进入寒假（20 分钟）

- [ ] 377. 闭卷写一个 `class Book`（`title`、`author`，方法 `info()` 返回字符串）
- [ ] 378. 闭卷写 `def read_json(path):` 读 JSON，文件不存在返回 `[]`（try/except + with）
- [ ] 379. 闭卷用列表推导式取 `[{"id": 1, "done": True}, {"id": 2, "done": False}]` 里 `done` 为真的 id
- [ ] 380. 闭卷各说一句：`if __name__ == "__main__"`、`*args`、`@decorator`
- [ ] 381. 运行 `& $py todo.py ls` 确认能跑，把输出存 `study\成果\Day24_48.txt`
- [ ] 382. 确认 `requirements.txt` 存在；`git -C D:\Windows\TaiwanElection add study/py-basics` 并 `git -C D:\Windows\TaiwanElection commit -m "python基础: 第1编完成"`
- [ ] 383. 把第1编未解决的问题列成 ≤3 条写进问题表
- [ ] 384. 在问题表顶部写 `第1编完成（节1–48）`；在 `study\成果\` 建 `第1编结业.md` 写 3 行：会了什么 / 3 个坑 / 下一步

### 缓冲日（01-21 周四、01-22 周五）

- [ ] 补第1编没打完勾的款（优先补「综合」节：节 11、23、35、46、47）
- [ ] 把 `study\成果\` 里的证据文件列一遍，缺的补
- [ ] 看一遍问题表里未解决的条目，挑 1 条问 AI 或自己重试
- [ ] 准备好第2编：`pip install fastapi uvicorn` 能成功即可；建 `backend-plan` 目录（第2编 节49 会用到）
- [ ] 若全部做完：提前做第2编 节50（装 FastAPI 第一个程序），或休息

# 第2编　寒假冲刺（2027-01-25 – 02-19，20 天 × 4 节 = 80 节 / 640 款｜章 5–8｜节 49–128｜款 385–1024）

> 第 5 周 01-25（一）– 01-29（五）· 第 6 周 02-01 – 02-05 · 第 7 周 02-08 – 02-12 · 第 8 周 02-15 – 02-19 · 02-22 为缓冲日
>
> **详细版入口**：第2编（第 5–8 章，节 49–128，款 385–1024）另有逐款带命令、代码、验收判据的展开文件 → `Python后端开发学习计划_第2编_详细版.md`（节号、款号与本文件一一对应）。
> 前置：第1编（节 1–48）已学完 Python 基础；本编从 节49（免修测试）开始。
## 第5章　环境与 FastAPI 起步（第 5 周 · 节 49–68 · 20 节 / 160 款）

### 第 25 天（01-25）免修测试、环境、第一个接口

#### 节 49　免修测试（20–25 分钟）

- [ ] 385. 新建 `notes/问题表.md`，第一行写「免修测试 2027-01-25」
- [ ] 386. 闭卷写第 1 小题：读文件并处理「文件不存在」异常的 Python 代码（try/except）
- [ ] 387. 自查第 1 小题，在题旁标「会」或「不会」
- [ ] 388. 闭卷写第 2 小题：一个类（2 个属性 + 1 个方法）
- [ ] 389. 自查第 2 小题，标「会」或「不会」
- [ ] 390. 闭卷写第 3 小题：一条 `CREATE TABLE` + 一条 `SELECT`
- [ ] 391. 自查第 3 小题，标「会」或「不会」
- [ ] 392. 把三题结果（会/不会）存进 `study/成果/Day25_49.txt`

#### 节 50　建目录与虚拟环境（25 分钟）

- [ ] 393. 打开 PowerShell，运行 `cd D:\Windows\TaiwanElection`
- [ ] 394. 运行 `New-Item -ItemType Directory backend-plan`，再 `cd backend-plan`
- [ ] 395. 设 `$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"`，运行 `& $py --version`
- [ ] 396. 运行 `& $py -m venv .venv` 建虚拟环境，等提示符回来
- [ ] 397. 运行 `.\.venv\Scripts\Activate.ps1`，看到行首出现 `(.venv)`
- [ ] 398. 运行 `python -m pip install fastapi` 等安装完成
- [ ] 399. 运行 `python -m pip install "uvicorn[standard]"` 等安装完成
- [ ] 400. 运行 `python -m pip freeze > requirements.txt`，打开文件确认有 fastapi 和 uvicorn 两行

#### 节 51　最小 FastAPI 应用（25 分钟）

- [ ] 401. 在 `backend-plan` 下运行 `New-Item -ItemType Directory app`
- [ ] 402. 运行 `New-Item app\__init__.py`（空文件）
- [ ] 403. 新建 `app\main.py`，第一行写 `from fastapi import FastAPI`
- [ ] 404. 第二行写 `app = FastAPI()`，空一行
- [ ] 405. 加路由：`@app.get("/")` 的 `def root(): return {"message": "hello"}`
- [ ] 406. 运行 `uvicorn app.main:app --reload`，看到 `Application startup complete`
- [ ] 407. 浏览器打开 `http://127.0.0.1:8000/`，看到 `{"message":"hello"}`
- [ ] 408. 浏览器打开 `http://127.0.0.1:8000/docs`，看到自动接口文档页面

#### 节 52　用命令行调接口、看日志（20 分钟）

- [ ] 409. 保留 uvicorn 窗口不关，另外再开一个 PowerShell 窗口
- [ ] 410. 运行 `Invoke-RestMethod http://127.0.0.1:8000/`，看到返回内容
- [ ] 411. 回到 uvicorn 窗口，找到一行请求日志 `GET / HTTP/1.1" 200`
- [ ] 412. 在 `/docs` 页面点开 `GET /`，点 `Try it out` 再点 `Execute`
- [ ] 413. 看 Responses 栏的 Code 是 200，Response body 是 hello
- [ ] 414. 把 uvicorn 日志那几行复制到 `study/成果/Day25_52.txt`
- [ ] 415. 回到 uvicorn 窗口按 `Ctrl+C` 停止服务（以后每次改完看日志同理）
- [ ] 416. 回看 节49–52 已做完的款，把没打勾的补上

### 第 26 天（01-26）路径参数、查询参数、请求体

#### 节 53　路径参数（20 分钟）

- [ ] 417. 打开 `app\main.py`，在末尾加装饰器 `@app.get("/todos/{todo_id}")`
- [ ] 418. 写函数 `def get_todo(todo_id: int): return {"todo_id": todo_id}`
- [ ] 419. 启动 uvicorn，浏览器访问 `/todos/1`，看到 `{"todo_id":1}`
- [ ] 420. 浏览器访问 `/todos/abc`，看到 422 校验错误页面
- [ ] 421. 打开 `/docs`，找到 `/todos/{todo_id}` 接口，看 `todo_id` 标成 integer
- [ ] 422. 把 422 返回的 JSON 贴进笔记，指出哪一句说明「不是整数」
- [ ] 423. 对比 `/todos/1` 与 `/todos/abc` 的响应，在笔记里写下 1 句差别
- [ ] 424. 保存文件，确认 `--reload` 窗口自动重载没有报错

#### 节 54　查询参数（20 分钟）

- [ ] 425. 在 `app\main.py` 加 `@app.get("/todos")`
- [ ] 426. 写 `def list_todos(skip: int = 0, limit: int = 10): return {"skip": skip, "limit": limit}`
- [ ] 427. 浏览器访问 `/todos`，看到默认值 `skip=0, limit=10`
- [ ] 428. 浏览器访问 `/todos?skip=2&limit=5`，看到 `{"skip":2,"limit":5}`
- [ ] 429. 给函数加第三个可选参数 `q: str = ""`，返回值里带上 q
- [ ] 430. 改成 `q: Optional[str] = None`（先 `from typing import Optional`），不传 q 时访问 `/todos` 看返回为 null
- [ ] 431. 访问 `/todos?q=买菜`，看中文参数能正常回显
- [ ] 432. 打开 `/docs`，确认 `/todos` 下列出 skip、limit、q 三个参数

#### 节 55　Pydantic 请求体（20–25 分钟）

- [ ] 433. 在 `app\main.py` 顶部加 `from pydantic import BaseModel`
- [ ] 434. 定义 `class TodoCreate(BaseModel):` 下写 `title: str` 和 `done: bool = False`
- [ ] 435. 加 `@app.post("/todos")`，函数签名写 `def create_todo(payload: TodoCreate):`
- [ ] 436. 函数体先 `return payload`，保存看自动重载无报错
- [ ] 437. 打开 `/docs`，点开 `POST /todos`，点 `Try it out`
- [ ] 438. 在 Request body 填 `{"title": "买菜"}`，点 Execute，看返回 200 和回显
- [ ] 439. 故意把 title 改成数字 `123`，看返回 422
- [ ] 440. 把正常 200 返回的 body 贴进 `study/成果/Day26_55.txt`

#### 节 56　状态码与 HTTPException（20–25 分钟）

- [ ] 441. 在 `app\main.py` 顶部加 `from fastapi import FastAPI, HTTPException`
- [ ] 442. 给 `@app.post("/todos")` 改写成 `@app.post("/todos", status_code=201)`
- [ ] 443. 保存文件，看 uvicorn 窗口 `--reload` 自动重载且没有报错
- [ ] 444. 在 `get_todo` 里：若 `todo_id != 1` 就 `raise HTTPException(status_code=404, detail="待办不存在")`
- [ ] 445. 访问 `/todos/1` 仍返回 200；访问 `/todos/2` 看到 `{"detail":"待办不存在"}`
- [ ] 446. 用 `/docs` 发一次 POST，看响应 Code 变成 201
- [ ] 447. 打开浏览器开发者工具 Network 或看 uvicorn 日志，确认日志里是 404/201
- [ ] 448. 在笔记里写 1 句：「404 表示资源不存在，422 表示参数格式不对」

### 第 27 天（01-27）内存版 CRUD 与路由拆分

#### 节 57　内存存储与 create（20–25 分钟）

- [ ] 449. 在 `app\main.py` 顶部 import 下面加 `_TODOS: dict[int, dict] = {}` 和 `_NEXT_ID = 1`
- [ ] 450. 写辅助函数 `def _new_id():` 四行：`global _NEXT_ID`；`n = _NEXT_ID`；`_NEXT_ID += 1`；`return n`
- [ ] 451. 把 `create_todo` 改成：生成 id、把 `payload.model_dump()` 存进 `_TODOS[id]`、返回 `{ "id": id, **item }`
- [ ] 452. 保存重载后，用 `/docs` 发两次 POST：title 分别是「买菜」「写代码」
- [ ] 453. 确认两次返回的 id 分别是 1 和 2
- [ ] 454. 在 `create_todo` 里打印 `_TODOS`，看终端输出两条记录
- [ ] 455. 把两次 POST 的返回记到 `study/成果/Day27_57.txt`
- [ ] 456. 不关服务，继续下一节

#### 节 58　list 与 get（20 分钟）

- [ ] 457. 改 `list_todos`：`return list(_TODOS.values())`（先不管 skip/limit）
- [ ] 458. 改 `get_todo`：先查 `_TODOS.get(todo_id)`，为 None 抛 404
- [ ] 459. 正常时把 `{"id": todo_id, **item}` 返回
- [ ] 460. 浏览器访问 `/todos`，看到两条待办列表
- [ ] 461. 访问 `/todos/1` 看到第一条；访问 `/todos/999` 看到 404
- [ ] 462. 再加回 `skip` / `limit` 切片：`items[skip: skip + limit]` 返回
- [ ] 463. 访问 `/todos?skip=1&limit=1`，确认只返回第二条
- [ ] 464. 把 `/todos` 的返回截图或 JSON 存进 `study/成果/Day27_58.txt`

#### 节 59　update 与 delete（20–25 分钟）

- [ ] 465. 定义 `class TodoUpdate(BaseModel): title: Optional[str] = None; done: Optional[bool] = None`
- [ ] 466. 加 `@app.patch("/todos/{todo_id}")`，函数取 `payload: TodoUpdate`
- [ ] 467. 在函数里调 `payload.model_dump(exclude_unset=True)`，看返回的 dict 只含改了的字段
- [ ] 468. 把非 None 字段合进 `_TODOS[todo_id]`，返回合并后的对象
- [ ] 469. 用 `/docs` 发 PATCH `/todos/1`，body 只写 `{"done": true}`，确认 title 没丢
- [ ] 470. 加 `@app.delete("/todos/{todo_id}", status_code=204)`，删除并返回空
- [ ] 471. DELETE `/todos/2`，再 GET `/todos` 确认只剩 1 条；再 DELETE 它返回 404
- [ ] 472. 把 `notes/问题表.md` 里 节59 相关报错（若有）更新状态

#### 节 60　用 APIRouter 拆分（20–25 分钟）

- [ ] 473. 新建 `app\routers\todos.py`
- [ ] 474. 在文件里写 `from fastapi import APIRouter`；`router = APIRouter(prefix="/todos", tags=["todos"])`
- [ ] 475. 把主文件里所有 `/todos` 相关的装饰器路径去掉 `/todos` 前缀，挪到 `todos.py` 的 `@router.get(...)`、`@router.post(...)`
- [ ] 476. 把 `_TODOS`、`_NEXT_ID` 和 Pydantic 模型也一起挪到 `todos.py`
- [ ] 477. 在 `app\main.py` 里写 `from app.routers import todos` 与 `app.include_router(todos.router)`
- [ ] 478. 重启 uvicorn，访问 `/docs`，确认接口分组显示在 todos 标签下
- [ ] 479. 依次测 GET `/todos`、POST `/todos`、GET `/todos/1`，确认和拆之前一样
- [ ] 480. 在笔记写 1 句：「拆分后路径前缀写在 prefix，主文件只负责组装」

### 第 28 天（01-28）项目骨架与配置

#### 节 61　项目骨架目录（20 分钟）

- [ ] 481. 在 `app` 下新建目录 `core`
- [ ] 482. 新建目录 `models`、`schemas`、`services`
- [ ] 483. 在 app 及每个子目录里各建一个空的 `__init__.py`（共 5 个）
- [ ] 484. 新建 `app\core\config.py`（先空着）
- [ ] 485. 用 `tree /F` 或 `Get-ChildItem -Recurse` 打印目录结构，确认层级对
- [ ] 486. 把目录树贴进 `notes/W1-fastapi.md` 的「概念要点」栏
- [ ] 487. 重启 uvicorn，确认 `app.main:app` 仍能启动
- [ ] 488. 刷新 `/docs`，接口仍在

#### 节 62　配置管理 .env（25 分钟）

- [ ] 489. 运行 `python -m pip install pydantic-settings`
- [ ] 490. 在 `app\core\config.py` 写 `from pydantic_settings import BaseSettings`
- [ ] 491. 写 `class Settings(BaseSettings): app_name: str = "backend-plan"; database_url: str = "sqlite:///./dev.db"`
- [ ] 492. 写 `settings = Settings()`（先不加读取文件）
- [ ] 493. 在 `backend-plan` 根目录新建 `.env`，写 `APP_NAME=待办API` 和 `DATABASE_URL=sqlite:///./dev.db`
- [ ] 494. 把 Settings 改成 `model_config = SettingsConfigDict(env_file=".env")`，重新导入
- [ ] 495. 在 `app\main.py` 的 `/` 返回里加上 `"app_name": settings.app_name`
- [ ] 496. 重启后访问 `/`，看到中文「待办API」；再复制 `.env` 为 `.env.example`

#### 节 63　日志（20 分钟）

- [ ] 497. 打开 `app\routers\todos.py`，在文件顶部写 `import logging`
- [ ] 498. 在 `todos.py` 顶部写 `logger = logging.getLogger(__name__)`
- [ ] 499. 在 `create_todo` 里加 `logger.info("create todo title=%s", payload.title)`
- [ ] 500. 重启 uvicorn，用 `/docs` 发一条 POST
- [ ] 501. 看终端是否出现 `INFO` 行（如果没有，检查日志级别）
- [ ] 502. 若没出现：在 `app\main.py` 开头写 `import logging; logging.basicConfig(level=logging.INFO)`
- [ ] 503. 再发一次 POST，确认终端能看到那一行
- [ ] 504. 把日志行贴进 `study/成果/Day28_63.txt`

#### 节 64　.gitignore 与首次提交（20 分钟）

- [ ] 505. 在 `backend-plan` 根目录新建 `.gitignore`，写 `.venv/`、`__pycache__/`、`.env`
- [ ] 506. 运行 `New-Item README.md`，写一行标题 `# 待办 API`
- [ ] 507. 运行 `git status`，确认 `.venv`、`.env` 不在待提交列表里
- [ ] 508. 回到仓库根 `D:\Windows\TaiwanElection`，运行 `git add backend-plan`
- [ ] 509. 运行 `git status` 核对要提交的文件清单
- [ ] 510. 运行 `git commit -m "backend: 第5章 FastAPI 内存 CRUD 与项目骨架"`
- [ ] 511. 运行 `git log --oneline -1` 看到本次提交
- [ ] 512. 把 commit 号抄进 `notes/W1-fastapi.md`

### 第 29 天（01-29）闭卷重写 + 笔记 + 第 5 章验收

#### 节 65　闭卷重写 CRUD（25 分钟）

- [ ] 513. 新建 `app\rewrite_main.py`，只写 `from fastapi import FastAPI` 起头（不许复制）
- [ ] 514. 写出 4 个端点骨架：GET 列表、POST 新建、PATCH 修改、DELETE 删除
- [ ] 515. 把内存存储和 Pydantic 模型凭记忆写出来
- [ ] 516. 跑 `uvicorn app.rewrite_main:app --port 8001` 启动独立端口
- [ ] 517. 打开 `/docs` 看 4 个端点是否都在
- [ ] 518. 想不起来的地方，用另一种方式注释标「？」，不要立刻翻旧代码
- [ ] 519. 用 `/docs` 走一遍 建→查→改→删
- [ ] 520. 把没想起来的地方逐条写进 `notes/问题表.md`

#### 节 66　清问题表（20 分钟）

- [ ] 521. 打开 `notes/问题表.md`，按时间列出未解决的条目
- [ ] 522. 挑最早的一条，重现它（再跑一次出错命令）
- [ ] 523. 看报错最后一行和上一行，写下 1 句猜测原因
- [ ] 524. 针对原因查：`/docs`、报错文字、官方文档任一处
- [ ] 525. 改 1 处代码/命令后重跑
- [ ] 526. 若解决：把状态改成「已解决」，并写一句原因
- [ ] 527. 若没解决：写第 2 种猜测并试一次（仍然 15 分钟上限）
- [ ] 528. 确认问题表里没有未处理且今天无法解释的条目

#### 节 67　写第 5 章笔记（20–25 分钟）

- [ ] 529. 新建 `notes/W1-fastapi.md`，先写标题和最上面一行日期
- [ ] 530. 栏一「概念要点」：写 3–5 条（用自己的话，不整段抄）
- [ ] 531. 栏二「可执行片段」：贴一段今天真跑过的代码（如 APIRouter 拆分）
- [ ] 532. 栏三「错误与修正」：写 1 个今天实际遇到的错和修法
- [ ] 533. 栏四「待搞清的问题」：写至少 1 条
- [ ] 534. 把 `study` 的目录路径写到笔记头部（方便以后找证据）
- [ ] 535. 把今天最后一款的勾补齐；节65–68 的勾复查一遍
- [ ] 536. 把文件保存

#### 节 68　第 5 章验收（20 分钟）

- [ ] 537. 合上所有文件，空白页写出「请求到响应的 5 步」
- [ ] 538. 第 1 步：浏览器 / 客户端发出 HTTP 请求到 8000 端口
- [ ] 539. 第 2 步：uvicorn 把请求交给 FastAPI 的路由匹配
- [ ] 540. 第 3 步：Pydantic 校验路径/查询/请求体参数
- [ ] 541. 第 4 步：调用路由函数（可能带 Depends 依赖）
- [ ] 542. 第 5 步：把返回值序列化成 JSON 响应
- [ ] 543. 对照自己的 5 句，在每句后面标一个对应文件名
- [ ] 544. 把 5 句话存进 `study/成果/Day29_68.txt`，第 5 章结束

## 第6章　MySQL 与 SQLAlchemy（第 6 周 · 节 69–88 · 20 节 / 160 款）

### 第 30 天（02-01）SQL 基础（先用 SQLite 练手）

#### 节 69　SQLite 建表（20 分钟）

- [ ] 545. 新建 `sql\01_init.sqlite.sql`（先当练手文件），写注释头 `-- 建 todos 表`
- [ ] 546. 写 `CREATE TABLE todos (id INTEGER PRIMARY KEY, title TEXT NOT NULL, done INTEGER DEFAULT 0, created_at TEXT);`
- [ ] 547. 新建 `sql\run_sqlite.py`，写 `import sqlite3` 与 `conn = sqlite3.connect("dev.db")`
- [ ] 548. 读入 `01_init.sqlite.sql` 并 `conn.executescript(...)`，最后 `conn.commit()`
- [ ] 549. 运行脚本，无报错返回命令行
- [ ] 550. 再写一段查 `SELECT name FROM sqlite_master WHERE type='table';` 打印出来
- [ ] 551. 确认输出里有 todos
- [ ] 552. 把输出存进 `study/成果/Day30_69.txt`

#### 节 70　INSERT 与 SELECT（20 分钟）

- [ ] 553. 在 `sql\run_sqlite.py` 末尾加 INSERT 三条：买菜 / 写代码 / 跑步
- [ ] 554. 加 `SELECT * FROM todos;` 并逐行打印
- [ ] 555. 运行脚本确认 3 行都在（用 `cursor.fetchall()` 打印）
- [ ] 556. 加 `SELECT * FROM todos WHERE done = 0;`
- [ ] 557. 加 `SELECT * FROM todos ORDER BY id DESC LIMIT 2;`
- [ ] 558. 运行并看：排序后先出 id 大的；LIMIT 只出 2 行
- [ ] 559. 把每条 SQL 和输出对应写进注释
- [ ] 560. 保存脚本

#### 节 71　UPDATE、DELETE、COUNT（20 分钟）

- [ ] 561. 加 `UPDATE todos SET done = 1 WHERE id = 1;`
- [ ] 562. 加 `SELECT id, done FROM todos WHERE id = 1;` 确认变成 1
- [ ] 563. 加 `DELETE FROM todos WHERE id = 3;`
- [ ] 564. 加 `SELECT COUNT(*) FROM todos;` 打印结果
- [ ] 565. 运行并确认 COUNT 从 3 变成 2
- [ ] 566. 不加 WHERE 的 UPDATE 先注释掉、只留一句注释警告「会改全表」
- [ ] 567. 把 COUNT 输出记进 `study/成果/Day30_71.txt`
- [ ] 568. 保存脚本

#### 节 72　参数化查询（20 分钟）

- [ ] 569. 写 `cur.execute("INSERT INTO todos (title) VALUES (?)", ("参数化1",))`
- [ ] 570. 再插一条「参数化2」
- [ ] 571. 用 `cur.execute("SELECT * FROM todos WHERE title LIKE ?", ("参数化%",))` 查出两条
- [ ] 572. 运行并核对返回 2 行
- [ ] 573. 在脚本末尾加注释：拼接 f-string 写 SQL 会被 `' OR 1=1 --` 注入
- [ ] 574. 写下 1 句结论：「用户输入永远走占位符 ?，不进 SQL 字符串」
- [ ] 575. `conn.commit()` 后关连接 `conn.close()`
- [ ] 576. 把 1 句结论贴进 `notes/W2-sqlalchemy.md` 草稿

### 第 31 天（02-02）MySQL 容器与表操作

#### 节 73　起 MySQL 容器（20–25 分钟）

- [ ] 577. 打开 Docker Desktop（没有就先装；装不上就在问题表记「Docker 不可用」，本章暂用 SQLite 代替）
- [ ] 578. 等 Docker Desktop 左下角显示 Running
- [ ] 579. 运行 `docker --version` 能看到版本号
- [ ] 580. 运行 `docker run --name pg-mysql -e MYSQL_ROOT_PASSWORD=rootpass -e MYSQL_DATABASE=appdb -p 3306:3306 -d mysql:8`
- [ ] 581. 等拉镜像（首次 2–5 分钟，可先做下一款的同时看进度）
- [ ] 582. 运行 `docker ps` 看到 pg-mysql 状态 Up
- [ ] 583. 运行 `docker logs pg-mysql --tail 5` 看到 ready for connections
- [ ] 584. 在 `notes/问题表.md` 记录端口 3306 和 root 密码（只在本地笔记，不写进代码）

#### 节 74　进 MySQL 客户端（20 分钟）

- [ ] 585. 运行 `docker exec -it pg-mysql mysql -uroot -prootpass appdb`
- [ ] 586. 提示符变成 `mysql>` 后运行 `SHOW DATABASES;`
- [ ] 587. 看到列表里有 `appdb`
- [ ] 588. 运行 `USE appdb;` 看到提示符带库名
- [ ] 589. 运行 `SHOW TABLES;` 看到空表列表（正常）
- [ ] 590. 运行 `SELECT VERSION();` 记下 MySQL 版本
- [ ] 591. 输入 `exit` 退出客户端
- [ ] 592. 把版本号和库名贴进 `study/成果/Day31_74.txt`

#### 节 75　MySQL 建表与插入（20–25 分钟）

- [ ] 593. 新建 `sql\02_mysql.sql`，写 `USE appdb;`
- [ ] 594. 写 `CREATE TABLE todos (id INT AUTO_INCREMENT PRIMARY KEY, title VARCHAR(100) NOT NULL, done TINYINT DEFAULT 0);`
- [ ] 595. 写三条 `INSERT INTO todos (title) VALUES ('买菜'),('写代码'),('跑步');`
- [ ] 596. 用重定向把文件喂给容器：`docker exec -i pg-mysql mysql -uroot -prootpass appdb < sql\02_mysql.sql`
- [ ] 597. 若 PowerShell 不支持 `<`，改用 `Get-Content sql\02_mysql.sql -Raw | docker exec -i pg-mysql mysql -uroot -prootpass appdb`
- [ ] 598. 进客户端运行 `SELECT * FROM todos;` 看到 3 行带自增 id
- [ ] 599. 对比 SQLite 版：写下 2 处语法不同（AUTO_INCREMENT、TINYINT/VARCHAR）
- [ ] 600. 把 SELECT 输出存 `study/成果/Day31_75.txt`

#### 节 76　索引 EXPLAIN 实验（20 分钟）

- [ ] 601. 进 MySQL 客户端运行 `EXPLAIN SELECT * FROM todos WHERE done=0;`
- [ ] 602. 看结果里 type 列（此时多为 ALL）和 key 列（NULL）
- [ ] 603. 运行 `CREATE INDEX idx_todos_done ON todos(done);`
- [ ] 604. 再运行同一条 EXPLAIN
- [ ] 605. 对比 type 是否变 ref、key 是否变成 idx_todos_done（数据少可能仍 ALL，写下「数据太少不走索引」）
- [ ] 606. 运行 `SHOW INDEX FROM todos;` 看到 idx_todos_done 在列表里
- [ ] 607. 在笔记写 1 句：「索引换来更快查询，代价是写入更慢/占空间」
- [ ] 608. 把前后两次 EXPLAIN 贴进 `notes/W2-sqlalchemy.md`

### 第 32 天（02-03）SQLAlchemy 接上 FastAPI

#### 节 77　SQLAlchemy 模型（20–25 分钟）

- [ ] 609. 运行 `python -m pip install sqlalchemy pymysql`
- [ ] 610. 新建 `app\db.py`（先放 engine 和 Base，后面再补）
- [ ] 611. 在 `app\db.py` 写 `from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column`
- [ ] 612. 写 `class Base(DeclarativeBase): pass`
- [ ] 613. 新建 `app\models\todo.py`，写 `class Todo(Base)`，`__tablename__ = "todos"`
- [ ] 614. 写三个字段：`id: Mapped[int] = mapped_column(primary_key=True)`、`title: Mapped[str]`、`done: Mapped[bool] = mapped_column(default=False)`
- [ ] 615. 在 `app\db.py` 写 `create_engine("mysql+pymysql://root:rootpass@127.0.0.1:3306/appdb")`
- [ ] 616. 写临时脚本 `sql\create_tables.py`：导入 `Base`、`engine` 与 `Todo`，调 `Base.metadata.create_all(engine)`；运行后进 MySQL 运行 `SHOW TABLES;` 确认 `todos` 表在

#### 节 78　Session 与 get_db 依赖（20 分钟）

- [ ] 617. 在 `app\db.py` 写 `from sqlalchemy.orm import sessionmaker`
- [ ] 618. 写 `SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)`
- [ ] 619. 写生成器 `def get_db(): db = SessionLocal(); try: yield db; finally: db.close()`
- [ ] 620. 在 `app\routers\todos.py` 导入 `from fastapi import Depends` 与 `from app.db import get_db`
- [ ] 621. 给一个测试路由加参数 `db=Depends(get_db)`
- [ ] 622. 在路由里运行 `db.execute(text("SELECT 1"))` 并返回结果（先 `from sqlalchemy import text`）
- [ ] 623. 重启 uvicorn 访问该路由，返回 1 即通
- [ ] 624. 如果报数据库连接失败，把报错贴进问题表

#### 节 79　service 层四个函数（20–25 分钟）

- [ ] 625. 新建 `app\services\todo_service.py`，写 `from sqlalchemy import select`
- [ ] 626. 写 `def list_todos(db): return db.scalars(select(Todo)).all()`
- [ ] 627. 写 `def get_todo(db, todo_id): return db.get(Todo, todo_id)`
- [ ] 628. 写 `def create_todo(db, payload): obj = Todo(title=payload.title); db.add(obj); db.commit(); db.refresh(obj); return obj`
- [ ] 629. 写 `def delete_todo(db, todo_id)`：查到则 `db.delete(obj); db.commit()`
- [ ] 630. 写一个临时脚本调用第四个函数：插一条、再 list 得到它
- [ ] 631. 运行脚本看输出正确
- [ ] 632. 把脚本输出存 `study/成果/Day32_79.txt`

#### 节 80　路由切换成数据库版（20–25 分钟）

- [ ] 633. 打开 `app\routers\todos.py`，删掉（或注释掉）`_TODOS` 与 `_NEXT_ID`
- [ ] 634. 给 `list_todos` 路由加 `db=Depends(get_db)`，调用 service 的 `list_todos`
- [ ] 635. 给 `create_todo` 路由改：调用 service 的 `create_todo(db, payload)`，返回 201 和字段
- [ ] 636. 给 `get_todo`、`update_todo`、`delete_todo` 同样改成走 db；查不到抛 404
- [ ] 637. 重启 uvicorn，确认启动无报错
- [ ] 638. 用 `/docs` POST 一条新待办，返回 id
- [ ] 639. 按 `Ctrl+C` 停止再启动 uvicorn，访问 GET `/todos`，那条数据还在
- [ ] 640. 把重启前后的证据截图存 `study/成果/Day32_80.txt`

### 第 33 天（02-04）关联、事务、N+1

#### 节 81　users 表与外键（20–25 分钟）

- [ ] 641. 新建 `app\models\user.py`，写 `class User(Base)`，`__tablename__ = "users"`
- [ ] 642. 写字段：`id`、`username: Mapped[str] = mapped_column(unique=True)`、`password_hash: Mapped[str]`
- [ ] 643. 在 `Todo` 里加 `user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))`
- [ ] 644. 在两个模型里各加 `relationship(...)`（`User.todos` 与 `Todo.user`）
- [ ] 645. 在 `app\models\__init__.py` 里 import 两个模型，保证建表时都能被发现
- [ ] 646. 运行建表（alter 或 drop 后重建；本次可接受 `Base.metadata.drop_all` 再 `create_all`，因为数据是练手）
- [ ] 647. 进 MySQL 运行 `SHOW CREATE TABLE todos;` 确认有 FOREIGN KEY
- [ ] 648. 把建表输出存 `study/成果/Day33_81.txt`

#### 节 82　关联查询与 SQL 日志（20 分钟）

- [ ] 649. 在 `app\db.py` 的 `create_engine` 加参数 `echo=True`
- [ ] 650. 重启 uvicorn，访问 GET `/todos`，观察终端打印出的 SELECT 语句
- [ ] 651. 在临时脚本里先插一个 User（username=alice），再插两条 Todo 绑定 user_id
- [ ] 652. 写一条按用户查待办：`select(Todo).where(Todo.user_id == 1)`
- [ ] 653. 运行脚本，看 echo 打印的 SQL 带 `WHERE todos.user_id = ?`
- [ ] 654. 改成用关系：`user = db.get(User, 1); user.todos`
- [ ] 655. 观察关系访问时 SQL 用了 JOIN 还是第二条 SELECT
- [ ] 656. 在笔记写 1 句观察结果

#### 节 83　事务回滚实验（20 分钟）

- [ ] 657. 写脚本 `db = SessionLocal()`；先 `from sqlalchemy import func, select`；`before = db.scalar(select(func.count()).select_from(Todo))` 并打印起始条数
- [ ] 658. 插一条 Todo，再插第二条，然后故意 `raise RuntimeError("boom")`
- [ ] 659. 用 try/except 包住，`except` 里 `db.rollback()`
- [ ] 660. 再查一次 count，确认与 before 相同（两条都没进库）
- [ ] 661. 再写一份对照：两次 `db.add` 后 `db.commit()`
- [ ] 662. 运行后查 count，确认多了两条
- [ ] 663. 在笔记写：「要么全 commit，要么 rollback，不留半条」
- [ ] 664. 保存脚本到 `sql\tx_demo.py`

#### 节 84　N+1 观察与 selectinload（20–25 分钟）

- [ ] 665. 在 `app\db.py` 把 `echo=True` 临时保留，开一个循环：`for u in db.scalars(select(User)).all(): print(len(u.todos))`
- [ ] 666. 数终端打印了几条 SELECT（应为 1 + 用户数）
- [ ] 667. 改写成 `select(User).options(selectinload(User.todos))`（先 `from sqlalchemy.orm import selectinload`）
- [ ] 668. 再数一次 SELECT 条数（应为 2）
- [ ] 669. 把两次数字写到笔记：「N+1 → 2 条」
- [ ] 670. 把 `app\db.py` 里 `echo=True` 改回 False（或改成从 `settings` 读）
- [ ] 671. 写 1 句结论：「列表接口查关联数据用 selectinload」
- [ ] 672. 把结论贴进 `notes/W2-sqlalchemy.md`

### 第 34 天（02-05）第 6 章验收（除夕，可提前一天做）

#### 节 85　闭卷写 CREATE TABLE（20 分钟）

- [ ] 673. 合上文件，空白处写 `todos` 表的 `CREATE TABLE`
- [ ] 674. 写主键 `id INT AUTO_INCREMENT PRIMARY KEY`
- [ ] 675. 写 `title VARCHAR(100) NOT NULL`
- [ ] 676. 写 `done TINYINT DEFAULT 0`
- [ ] 677. 写 `user_id INT` 与 `FOREIGN KEY (user_id) REFERENCES users(id)`
- [ ] 678. 对照 `SHOW CREATE TABLE todos;` 结果核对
- [ ] 679. 把差异用红笔/注释标出（最多允许错 1 处）
- [ ] 680. 把答案存进 `study/成果/Day34_85.txt`

#### 节 86　清问题表与第 6 章笔记（20–25 分钟）

- [ ] 681. 打开 `notes/问题表.md`，过一遍第 6 章的条目
- [ ] 682. 至少解决或解释 1 条（重现→猜原因→改一次→重跑）
- [ ] 683. 打开 `notes/W2-sqlalchemy.md`
- [ ] 684. 写「概念要点」3–5 条（表/主键/外键/索引/事务/N+1 任选）
- [ ] 685. 写「可执行片段」：贴 1 段 service 函数
- [ ] 686. 写「错误与修正」：贴 1 个今天真实报错
- [ ] 687. 写「待搞清的问题」至少 1 条
- [ ] 688. 保存笔记

#### 节 87　第 6 章验收（20 分钟）

- [ ] 689. 启动 uvicorn，用 `/docs` POST 一条待办
- [ ] 690. 记下返回的 id 和 title
- [ ] 691. 按 Ctrl+C 停止 uvicorn，再启动
- [ ] 692. 访问 GET `/todos`，确认刚才那条还在
- [ ] 693. 进 MySQL 客户端运行 `SELECT * FROM todos;` 复核同一行
- [ ] 694. 把浏览器/终端截图存进 `study/成果/Day34_87.png`（或 .txt）
- [ ] 695. 在问题表顶部给 节85–88 打勾
- [ ] 696. 关闭 MySQL 客户端（exit）

#### 节 88　提交并发给打卡（20 分钟）

- [ ] 697. 在 `D:\Windows\TaiwanElection` 运行 `git status` 看改动清单
- [ ] 698. 确认 `.env`、`.venv`、`__pycache__` 没被列入
- [ ] 699. 运行 `git add backend-plan notes`（路径按实际）
- [ ] 700. 运行 `git commit -m "backend: 第6章 MySQL与SQLAlchemy"`
- [ ] 701. 运行 `git log --oneline -3` 确认提交
- [ ] 702. 把 commit 号补进 `notes/W2-sqlalchemy.md`
- [ ] 703. 在 `notes/问题表.md` 顶部更新第 6 章完成日期
- [ ] 704. 若今天除夕没完成：把这 8 款移到 02-22 缓冲日，其余顺延

## 第7章　注册登录、JWT 与 Redis（第 7 周 · 节 89–108 · 20 节 / 160 款）

### 第 35 天（02-08）用户与密码

#### 节 89　用户注册接口（20–25 分钟）

- [ ] 705. 新建 `app\schemas\user.py`，写 `from pydantic import BaseModel`
- [ ] 706. 写 `class UserCreate(BaseModel): username: str; password: str`
- [ ] 707. 写 `class UserOut(BaseModel): id: int; username: str`（不放 password）
- [ ] 708. 新建 `app\routers\users.py`，写 `router = APIRouter(prefix="/users", tags=["users"])`
- [ ] 709. 加 `@router.post("", response_model=UserOut, status_code=201)`，参数 `payload: UserCreate, db=Depends(get_db)`
- [ ] 710. 函数体先建 `User(username=payload.username, password_hash="TODO")`，`db.add/commit/refresh`
- [ ] 711. 在 `app\main.py` 里 `include_router(users.router)`
- [ ] 712. 用 `/docs` 发 POST `/users`，确认返回里只有 id 和 username，没有 password

#### 节 90　密码哈希函数（20–25 分钟）

- [ ] 713. 新建 `app\core\security.py`，写 `import hashlib, secrets`
- [ ] 714. 写 `def hash_password(pw: str) -> str:`，`salt = secrets.token_hex(16)`
- [ ] 715. 写 `digest = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()`
- [ ] 716. 返回 `f"{salt}${digest}"`
- [ ] 717. 在 节89 的注册路由里把 `password_hash="TODO"` 换成 `hash_password(payload.password)`
- [ ] 718. 用 `/docs` 注册一个用户 `alice` / `123456`
- [ ] 719. 进 MySQL 运行 `SELECT username, password_hash FROM users;`，确认不是明文
- [ ] 720. 把哈希串贴进 `study/成果/Day35_90.txt`

#### 节 91　校验密码函数（20 分钟）

- [ ] 721. 在 `app\core\security.py` 加 `def verify_password(pw: str, stored: str) -> bool:`
- [ ] 722. 写 `salt, digest = stored.split("$", 1)`
- [ ] 723. 用同样的 `pbkdf2_hmac` 算 `cand`，与 digest 比较（用 `secrets.compare_digest`）
- [ ] 724. 新建 `sql\test_pw.py`，`from app.core.security import hash_password, verify_password`
- [ ] 725. `h = hash_password("123456")`，打印 `verify_password("123456", h)` 与 `verify_password("wrong", h)`
- [ ] 726. 运行脚本，看到 True 和 False
- [ ] 727. 再跑一次 `hash_password("123456")`，看两次结果不同（盐不同）
- [ ] 728. 把输出存 `study/成果/Day35_91.txt`

#### 节 92　登录接口（20–25 分钟）

- [ ] 729. 新建 `app\routers\auth.py`，`router = APIRouter(prefix="/auth", tags=["auth"])`
- [ ] 730. 写 `@router.post("/login")`，参数 `payload: UserCreate`（或复用 UserCreate）与 `db=Depends(get_db)`
- [ ] 731. 按 username 查 User：`db.scalar(select(User).where(User.username == payload.username))`
- [ ] 732. 查不到或 `verify_password` 为 False，抛 `HTTPException(401, "用户名或密码错误")`
- [ ] 733. 成功则先返回占位 `{"access_token": "TODO", "token_type": "bearer"}`
- [ ] 734. 在 `app\main.py` include `auth.router`
- [ ] 735. 用 `/docs` 测：错密码 401，对密码 200
- [ ] 736. 把两个响应码记进 `study/成果/Day35_92.txt`

### 第 36 天（02-09）JWT 与登录保护

#### 节 93　生成 JWT（20–25 分钟）

- [ ] 737. 运行 `python -m pip install pyjwt`
- [ ] 738. 在 `.env` 加一行 `SECRET_KEY=` 后接一串随机串（可先乱打 32 位）；`.env.example` 写 `SECRET_KEY=change-me`
- [ ] 739. 在 `app\core\config.py` 的 Settings 加 `secret_key: str = "dev-secret"` 与 `access_token_minutes: int = 60`
- [ ] 740. 在 `security.py` 写 `import jwt, datetime` 和 `def create_access_token(sub: str, minutes: int | None = None) -> str:`
- [ ] 741. 写 payload：`{"sub": sub, "exp": 过期时间UTC}`（`datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(...)`）
- [ ] 742. 写 `return jwt.encode(payload, settings.secret_key, algorithm="HS256")`
- [ ] 743. 在 `sql\test_pw.py` 里调一次并打印 token，再用 `jwt.decode` 解回 payload
- [ ] 744. 把解出的 sub 和 exp 贴进 `study/成果/Day36_93.txt`

#### 节 94　验证 JWT（20 分钟）

- [ ] 745. 在 `security.py` 写 `def decode_token(token: str) -> dict:`
- [ ] 746. 写 `return jwt.decode(token, settings.secret_key, algorithms=["HS256"])`
- [ ] 747. 在 `auth.py` 的 `/login` 里换成 `create_access_token(user.username)`
- [ ] 748. 用 `/docs` 登录拿到真 token
- [ ] 749. 用小脚本测：原 token 能解；把任意 1 个字符改掉后再解会抛 `InvalidSignatureError`
- [ ] 750. 写 1 句注释：过期会抛 `ExpiredSignatureError`
- [ ] 751. 把两种异常名写进 `notes/W3-auth-redis.md` 草稿
- [ ] 752. 保存脚本

#### 节 95　get_current_user 依赖（25 分钟）

- [ ] 753. 新建 `app\core\deps.py`，写 `from fastapi import Depends, HTTPException, Header`
- [ ] 754. 写 `def get_current_user(authorization: str | None = Header(None), db=Depends(get_db)):`
- [ ] 755. 若无 authorization 或不是 `Bearer ` 开头，抛 401
- [ ] 756. `token = authorization.split(" ", 1)[1]`，try 里调 `decode_token(token)`，失败抛 401
- [ ] 757. 取 `username = payload["sub"]`，查 `User`，查不到抛 401
- [ ] 758. 返回 user 对象
- [ ] 759. 在 `app\main.py` 或一个测试路由用 `Depends(get_current_user)` 试一下（先用 `/auth/me` 更好）
- [ ] 760. 若报依赖循环 import，把 `deps.py` 里 import `db`、`security`、`models` 按层理顺并记进笔记

#### 节 96　`/auth/me` 与接口保护（20–25 分钟）

- [ ] 761. 在 `app\routers\auth.py` 加 `@router.get("/me", response_model=UserOut)`
- [ ] 762. 函数签名带 `user: User = Depends(get_current_user)`，返回 `user`
- [ ] 763. 在 `app\routers\todos.py` 的每个路由加 `user: User = Depends(get_current_user)`
- [ ] 764. 把 `list_todos` 改成只查 `Todo.user_id == user.id`
- [ ] 765. `create_todo` 时写入 `user_id=user.id`
- [ ] 766. `/docs` 登录后点 Authorize 填 token（或直接带 header），调 `/auth/me` 看到自己
- [ ] 767. 另注册 `bob` 登录，确认 bob 看不到 alice 的待办
- [ ] 768. 无 token 调 `/todos` 确认返回 401

### 第 37 天（02-10）Redis 与缓存

#### 节 97　起 Redis 容器（20 分钟）

- [ ] 769. 运行 `docker run --name pg-redis -p 6379:6379 -d redis:7`
- [ ] 770. 运行 `docker ps` 看到 pg-redis Up
- [ ] 771. 运行 `docker exec -it pg-redis redis-cli ping`
- [ ] 772. 看到 `PONG`
- [ ] 773. 运行 `docker exec -it pg-redis redis-cli set testkey hello`
- [ ] 774. 运行 `get testkey` 看到 hello，再 `del testkey`
- [ ] 775. 在 `.env` 与 `.env.example` 各加 `REDIS_URL=redis://127.0.0.1:6379/0`
- [ ] 776. 把 PONG 输出存 `study/成果/Day37_97.txt`

#### 节 98　Python 连 Redis（20–25 分钟）

- [ ] 777. 运行 `python -m pip install redis`
- [ ] 778. 新建 `app\core\cache.py`，写 `import redis`（先 `r = redis.Redis.from_url("redis://127.0.0.1:6379/0", decode_responses=True)`）
- [ ] 779. 改写成从 `settings.redis_url` 读
- [ ] 780. 写测试脚本：`r.set("k", "v", ex=60)`
- [ ] 781. 打印 `r.get("k")` 与 `r.ttl("k")`
- [ ] 782. 运行看输出 v 和一个 ≤60 的数字
- [ ] 783. 运行 `r.delete("k")` 后再 get 得 None
- [ ] 784. 把输出存 `study/成果/Day37_98.txt`

#### 节 99　给单条查询加缓存（20–25 分钟）

- [ ] 785. 在 `todos.py` 的 `get_todo` 路由里先 `cached = r.get(f"todo:{todo_id}")`
- [ ] 786. 若 cached 非空：直接返回 `json.loads(cached)`（顶部 `import json`）
- [ ] 787. 未命中：查库（带 `user_id == user.id` 条件），查不到 404
- [ ] 788. 查到后 `r.set(f"todo:{todo_id}", json.dumps({...}), ex=60)`
- [ ] 789. 返回对象
- [ ] 790. 重启服务，连续 GET `/todos/1` 两次，第二次看终端 SQL 日志（应无 SELECT）
- [ ] 791. 在终端 `docker exec -it pg-redis redis-cli keys "todo:*"` 看到缓存键
- [ ] 792. 把第二次无 SQL 的日志贴进 `study/成果/Day37_99.txt`

#### 节 100　写操作让缓存失效（20 分钟）

- [ ] 793. 在 `update_todo` 路由（或改完 commit 后）加 `r.delete(f"todo:{todo_id}")`
- [ ] 794. 在 `delete_todo` 路由里同样加 `r.delete(f"todo:{todo_id}")`
- [ ] 795. 重启服务，先 GET 一次让缓存种上
- [ ] 796. 用 PATCH 改 title 为「新标题」
- [ ] 797. 立刻 GET 同一条，应看到「新标题」而不是旧缓存
- [ ] 798. 运行 `keys "todo:*"` 确认该键已删（或被新值回填）
- [ ] 799. 在笔记写 1 句：「写操作后必须删缓存，否则读到脏数据」
- [ ] 800. 把结果存 `study/成果/Day37_100.txt`

### 第 38 天（02-11）登出黑名单与限流

#### 节 101　登出黑名单（25 分钟）

- [ ] 801. 在 `create_access_token` 的 payload 里加 `"jti": secrets.token_hex(8)`（返回 jti 或让 decode 能取到）
- [ ] 802. 在 `app\routers\auth.py` 加 `@router.post("/logout")`，接收 `user=Depends(get_current_user)` 与原始 token
- [ ] 803. 获取当前 token 的写法：在 `get_current_user` 里返回 user，另在 logout 里重新读 Header 拿 token
- [ ] 804. logout 里 `payload = decode_token(token)`，算剩余秒数 `exp - now`
- [ ] 805. 运行 `r.set(f"blacklist:{payload['jti']}", "1", ex=剩余秒数)`
- [ ] 806. 在 `get_current_user` 里 decode 后加一句：若 `r.get(f"blacklist:{payload['jti']}")` 则抛 401
- [ ] 807. 实测：登录 → `/auth/me` 200 → `/auth/logout` → 再 `/auth/me` 401
- [ ] 808. 把结果存 `study/成果/Day38_101.txt`

#### 节 102　登录限流（20–25 分钟）

- [ ] 809. 在 `/auth/login` 开头写 `key = f"login:fail:{payload.username}"`
- [ ] 810. 先 `if int(r.get(key) or 0) >= 5: raise HTTPException(429, "尝试太频繁，请稍后再试")`
- [ ] 811. 登录失败（用户不存在或密码错）时：`r.incr(key)`，若是第一次则 `r.expire(key, 60)`
- [ ] 812. 登录成功后 `r.delete(key)`
- [ ] 813. 写测试脚本：连续发 6 次错密码登录
- [ ] 814. 运行，前 5 次 401，第 6 次 429
- [ ] 815. 等 60 秒或用 `redis-cli del` 清 key，确认能再试
- [ ] 816. 把 6 次响应码存 `study/成果/Day38_102.txt`

#### 节 103　Redis 降级（20 分钟）

- [ ] 817. 在 `app\core\cache.py` 里把 `r` 换成带 try/except 的安全包装或给 `get/set/delete` 加 try
- [ ] 818. 例如写 `def cache_get(key): try: return r.get(key) except Exception as e: logger.warning(...); return None`
- [ ] 819. 同法写 `cache_set(key, val, ex=60)` 与 `cache_delete(key)`
- [ ] 820. 在 `todos.py` 里把 `r.get/set/delete` 换成这三个包装
- [ ] 821. 重启 uvicorn，停掉 Redis：`docker stop pg-redis`
- [ ] 822. 访问 GET `/todos/1`（先清缓存场景），接口仍返回 200
- [ ] 823. 看终端有 WARNING 日志说明降级生效
- [ ] 824. 运行 `docker start pg-redis` 恢复，并把现象贴进笔记

#### 节 104　四个问题的小结（20 分钟）

- [ ] 825. 合上笔记，写第 1 句：密码为什么要加盐
- [ ] 826. 写第 2 句：JWT 的载荷为什么不能放密码
- [ ] 827. 写第 3 句：access token 为什么要设过期时间
- [ ] 828. 写第 4 句：既然会过期，为什么还需要黑名单
- [ ] 829. 每句 1–2 行，写完再对照笔记补漏
- [ ] 830. 把这 4 句贴到 `notes/W3-auth-redis.md` 的要点栏
- [ ] 831. 若哪一句写不出，回看 节90、93、101
- [ ] 832. 保存

### 第 39 天（02-12）第 7 章验收

#### 节 105　闭卷写 get_current_user（20 分钟）

- [ ] 833. 合上 `deps.py`，空白处写函数名与参数
- [ ] 834. 写第 1 步：从 Header 取 authorization，缺失抛 401
- [ ] 835. 写第 2 步：确认 `Bearer ` 前缀，切出 token
- [ ] 836. 写第 3 步：`decode_token`，捕获异常转 401
- [ ] 837. 写第 4 步：查用户（用 sub）与查黑名单（用 jti），任一不通过抛 401
- [ ] 838. 对照 `deps.py` 看差在哪
- [ ] 839. 把差异写成 1–2 条记进问题表
- [ ] 840. 把答案存 `study/成果/Day39_105.txt`

#### 节 106　清问题表与第 7 章笔记（20–25 分钟）

- [ ] 841. 打开 `notes/问题表.md`，检查第 7 章未解决条目
- [ ] 842. 挑 1 条重现并解决（或写下已排查的结论）
- [ ] 843. 打开 `notes/W3-auth-redis.md`
- [ ] 844. 补全「概念要点」：哈希加盐 / JWT 结构 / 黑名单 / 限流 / 降级
- [ ] 845. 补「可执行片段」：贴 `create_access_token` 或 `get_current_user`
- [ ] 846. 补「错误与修正」：贴 1 个真实报错（如 401 的原因）
- [ ] 847. 写「待搞清的问题」至少 1 条
- [ ] 848. 保存

#### 节 107　第 7 章验收全流程（20–25 分钟）

- [ ] 849. 打开 `/docs`（或写一个 PowerShell 顺序脚本），先 POST `/users` 注册新用户 `carol`
- [ ] 850. POST `/auth/login` 拿 token
- [ ] 851. 带 token POST `/todos` 建一条待办
- [ ] 852. PATCH 改 title，马上 GET 确认是新值（缓存已失效）
- [ ] 853. POST `/auth/logout`
- [ ] 854. 用同一个 token 调 `/auth/me`，确认返回 401
- [ ] 855. 把 6 步的响应码/关键输出存进 `study/成果/Day39_107.txt`
- [ ] 856. 在 `notes/问题表.md` 顶部给 节105–108 打勾

#### 节 108　提交第 7 章（20 分钟）

- [ ] 857. 在仓库根运行 `git status`，看第 7 章改了哪些文件
- [ ] 858. 确认 `.env` 不在待提交列表里（如有，检查 `.gitignore`）
- [ ] 859. 运行 `git add backend-plan notes`
- [ ] 860. 运行 `git commit -m "backend: 第7章 注册登录 JWT Redis"`
- [ ] 861. 运行 `git log --oneline -3` 确认
- [ ] 862. 把 commit 号补进 `notes/W3-auth-redis.md`
- [ ] 863. 检查 `study/成果/` 里有 节101、102、107 的证据文件
- [ ] 864. 若本周顺延过，在笔记顶部写新日期

## 第8章　测试、Docker 与交付（第 8 周 · 节 109–128 · 20 节 / 160 款）

### 第 40 天（02-15）pytest

#### 节 109　pytest 与 TestClient（20–25 分钟）

- [ ] 865. 运行 `python -m pip install pytest httpx`
- [ ] 866. 新建 `tests\__init__.py`（空）与 `tests\conftest.py`
- [ ] 867. 在 `conftest.py` 写 `import pytest` 与 `from fastapi.testclient import TestClient`
- [ ] 868. 写 `from app.main import app`
- [ ] 869. 写 `@pytest.fixture` 的 `def client(): return TestClient(app)`
- [ ] 870. 新建 `tests\test_smoke.py`，写 1 个用例：`def test_root(client): assert client.get("/").status_code == 200`
- [ ] 871. 运行 `pytest -q`，看到 1 passed
- [ ] 872. 把输出贴进 `study/成果/Day40_109.txt`

#### 节 110　三个认证测试（20–25 分钟）

- [ ] 873. 新建 `tests\test_auth.py`
- [ ] 874. 用例 1：`client.get("/todos")` 无 token 应返回 401
- [ ] 875. 用例 2：`client.post("/users", json={"username": "t1", "password": "123456"})` 应返回 201
- [ ] 876. 用例 3：`client.post("/auth/login", json={"username": "t1", "password": "wrong"})` 应返回 401
- [ ] 877. 再补一个登录成功用例：拿到 `access_token`（200）
- [ ] 878. 运行 `pytest tests/test_auth.py -q`
- [ ] 879. 若 401 不是 401（比如 500），看报错贴进问题表
- [ ] 880. 全绿后把结果贴进 `study/成果/Day40_110.txt`

#### 节 111　三个 CRUD 测试（25 分钟）

- [ ] 881. 在 `tests\test_todos.py` 写一个辅助 fixture：注册并登录，返回带 `Authorization` 头的 dict
- [ ] 882. 用例 1：带头发 POST `/todos` 得 201，返回里有 id
- [ ] 883. 用例 2：GET `/todos` 列表里能找到刚才的 id
- [ ] 884. 用例 3：PATCH 改 title 后 GET 单条看到新 title
- [ ] 885. 用例 4：DELETE 后再 GET 返回 404
- [ ] 886. 运行 `pytest tests/test_todos.py -q`
- [ ] 887. 修正失败断言（通常是用例间数据残留）
- [ ] 888. 全绿后记下用例数

#### 节 112　两个边界测试（20 分钟）

- [ ] 889. 在 `tests\test_todos.py` 加用例：GET `/todos/999999` 带 token 应得 404
- [ ] 890. 在 `tests\test_auth.py` 加用例：拿一个过期 token 调 `/auth/me` 得 401
- [ ] 891. 造过期 token：在 `sql\test_pw.py` 里用 `jwt.encode({"sub": "t1", "exp": int(time.time()) - 10}, settings.secret_key, algorithm="HS256")` 生成
- [ ] 892. 也可测篡改 token（改 1 个字符）应 401
- [ ] 893. 运行 `pytest -q` 看总数
- [ ] 894. 确认总数 ≥ 8 个用例
- [ ] 895. 把用例清单（文件名 :: 函数名）打印出来存 `study/成果/Day40_112.txt`
- [ ] 896. 保存

### 第 41 天（02-16）测试隔离与覆盖率

#### 节 113　测试隔离（25 分钟）

- [ ] 897. 在 `.env` 旁新建 `.env.test`，写 `DATABASE_URL=mysql+pymysql://root:rootpass@127.0.0.1:3306/appdb_test`
- [ ] 898. 在 MySQL 里建库：`CREATE DATABASE appdb_test;`（进客户端执行）
- [ ] 899. 在 `conftest.py` 的 fixture 里让测试用 `appdb_test`（设置环境变量后再 import app，或改 settings）
- [ ] 900. 每个测试前 `Base.metadata.drop_all` + `create_all`，或事务回滚
- [ ] 901. 记录跑测试前正式库 `todos` 的行数
- [ ] 902. 运行 `pytest -q`
- [ ] 903. 再记正式库行数，确认没变
- [ ] 904. 把两次行数记进 `study/成果/Day41_113.txt`

#### 节 114　覆盖率数字（20 分钟）

- [ ] 905. 运行 `python -m pip install pytest-cov`
- [ ] 906. 运行 `pytest --cov=app -q`
- [ ] 907. 看终端最后的总覆盖率百分比（TOTAL 行）
- [ ] 908. 把数字抄进 `notes/W4-test-docker.md` 草稿
- [ ] 909. 把覆盖率报告保存：`pytest --cov=app --cov-report=term-missing -q > study/成果/Day41_114.txt`
- [ ] 910. 打开文件看哪几行标 `Missing`
- [ ] 911. 圈出 1 个最值得补的分支/函数
- [ ] 912. 继续下一节

#### 节 115　补一个未覆盖用例（20–25 分钟）

- [ ] 913. 打开 节114 的 Missing 行对应的函数
- [ ] 914. 挑其中 1 个分支（如 Redis 降级、限流 429、不存在用户登录）
- [ ] 915. 在对应测试文件里写 1 个新用例触发它
- [ ] 916. 运行 `pytest --cov=app -q` 看该行是否不再 Missing
- [ ] 917. 如果还缺，检查断言是否真走到了那一行
- [ ] 918. 再记一次总覆盖率，与 节114 对比
- [ ] 919. 把「x% → y%」写进笔记
- [ ] 920. 保存

#### 节 116　README 草稿命令段（20 分钟）

- [ ] 921. 打开 `backend-plan\README.md`
- [ ] 922. 写 `## 本地启动` 标题
- [ ] 923. 贴虚拟环境创建与激活两条命令
- [ ] 924. 贴 `pip install -r requirements.txt`
- [ ] 925. 贴 `uvicorn app.main:app --reload`
- [ ] 926. 写 `## 运行测试` 标题，贴 `pytest -q`
- [ ] 927. 写 `## 查看文档` 标题，贴 `http://127.0.0.1:8000/docs`
- [ ] 928. 保存文件

### 第 42 天（02-17）Docker 化

#### 节 117　Dockerfile（20–25 分钟）

- [ ] 929. 新建 `backend-plan\Dockerfile`
- [ ] 930. 写 `FROM python:3.12-slim`
- [ ] 931. 写 `WORKDIR /app`
- [ ] 932. 写 `COPY requirements.txt .` 与 `RUN pip install --no-cache-dir -r requirements.txt`
- [ ] 933. 写 `COPY app ./app`
- [ ] 934. 写 `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`
- [ ] 935. 运行 `docker build -t backend-plan .` 等构建完成
- [ ] 936. 看到 `naming to ... backend-plan` 或 `exporting` 成功

#### 节 118　docker-compose.yml（25 分钟）

- [ ] 937. 新建 `backend-plan\docker-compose.yml`
- [ ] 938. 写 `services:` 下三个服务名：`api`、`db`、`redis`
- [ ] 939. `db` 用 `image: mysql:8`，写 environment（MYSQL_ROOT_PASSWORD、MYSQL_DATABASE=appdb）和 ports 3306
- [ ] 940. 给 `db` 加 healthcheck（`mysqladmin ping -h localhost -uroot -prootpass`）
- [ ] 941. `redis` 用 `image: redis:7`，ports 6379
- [ ] 942. `api` 写 `build: .`、ports 8000:8000、environment 里 `DATABASE_URL=mysql+pymysql://root:rootpass@db:3306/appdb` 与 `REDIS_URL=redis://redis:6379/0`
- [ ] 943. `api` 里写 `depends_on`（db: condition service_healthy；redis）
- [ ] 944. 保存文件

#### 节 119　容器里跑通（20–25 分钟）

- [ ] 945. 先停掉本机的 pg-mysql、pg-redis 容器以免端口冲突：`docker stop pg-mysql pg-redis`
- [ ] 946. 在 `backend-plan` 运行 `docker compose up -d --build`
- [ ] 947. 等 20–40 秒后运行 `docker compose ps`，三服务应 Up（db 为 healthy）
- [ ] 948. 浏览器打开 `http://127.0.0.1:8000/docs`
- [ ] 949. 在 `/docs` 里注册一个用户并登录
- [ ] 950. 成功拿到 token 即容器内全链路通
- [ ] 951. 运行 `docker compose logs api --tail 20` 看有无报错
- [ ] 952. 把结果截图存 `study/成果/Day42_119.png`

#### 节 120　重启后仍可用（20 分钟）

- [ ] 953. 运行 `docker compose down`
- [ ] 954. 等 5 秒，运行 `docker compose up -d`
- [ ] 955. 等 db 变 healthy（`docker compose ps`）
- [ ] 956. 再打开 `/docs` 调 GET `/todos`（无需登录，看是否 401）
- [ ] 957. 若 api 启动时 db 还没好：在 api 启动命令前加等待，或确认 depends_on healthcheck 生效
- [ ] 958. 登录一次确认数据还在（volume 默认保留，或验证）
- [ ] 959. 在笔记写 1 句：`docker compose up -d` 即可一键起三服务
- [ ] 960. 把 `docker compose ps` 输出贴进 `study/成果/Day42_120.txt`

### 第 43 天（02-18）README 与清理

#### 节 121　README 八节（25 分钟）

- [ ] 961. 在 `README.md` 写 `## 项目简介`（2–3 句：做什么、给谁用）
- [ ] 962. 写 `## 架构图`（用 ASCII 框：客户端 → FastAPI 路由 → service → MySQL / Redis）
- [ ] 963. 写 `## 数据流`（3–4 句：请求怎么走、token 怎么验、缓存怎么命中）
- [ ] 964. 写 `## 目录结构`（贴 `tree` 输出的简化版）
- [ ] 965. 写 `## 环境变量`（列表：DATABASE_URL、REDIS_URL、SECRET_KEY）
- [ ] 966. 写 `## API 列表`（方法 路径 说明 是否需要登录）
- [ ] 967. 检查 节116 写的「本地启动」「运行测试」「查看文档」三节还在
- [ ] 968. 保存，确认一共八节

#### 节 122　按 README 从零复核（25 分钟）

- [ ] 969. 复制 `backend-plan` 到临时目录 `C:\Temp\backend-check`（不带 `.venv`）
- [ ] 970. 新开一个 PowerShell，cd 进去
- [ ] 971. 只照 README 抄命令，不凭记忆
- [ ] 972. 建 venv → 装依赖 → 起服务
- [ ] 973. 打开 `/docs`，能打开即过第一步
- [ ] 974. 若某条命令不工作：记下现象并回 README 补一句说明
- [ ] 975. 把补出的缺漏列成 3 条以内清单
- [ ] 976. 清单贴进 `study/成果/Day43_122.txt`，临时目录可留到最后删

#### 节 123　清理（20 分钟）

- [ ] 977. 全局搜索 `TODO` 与 `print(`，删掉调试用的
- [ ] 978. 删掉注释掉的大段旧代码（如内存版残留）
- [ ] 979. 打开 `.gitignore` 确认含 `.env`、`.venv/`、`__pycache__/`
- [ ] 980. 再补 `.pytest_cache/`、`*.db`
- [ ] 981. 运行 `git status` 看有没有不该提交的文件
- [ ] 982. 运行 `pytest -q` 确认清理没弄坏测试
- [ ] 983. 把清理掉的内容写 1–2 句进笔记
- [ ] 984. 保存

#### 节 124　证据归档（20 分钟）

- [ ] 985. 截一张 `/docs` 首页的图（能看到全部接口分组）
- [ ] 986. 截一张 `docker compose ps` 三服务 healthy 的图
- [ ] 987. 截一张 `pytest -q` 全绿的终端图
- [ ] 988. 把三张图改名为 `Day44_验收_docs.png`、`Day44_验收_compose.png`、`Day44_验收_pytest.png`
- [ ] 989. 移入 `study/成果/`
- [ ] 990. 把 节119 的截图也核对在目录里
- [ ] 991. 打开 `study/成果/` 列一遍文件，缺的补
- [ ] 992. 保存收工

### 第 44 天（02-19）第 8 章总验收（缓冲日 02-22）

#### 节 125　验收一：一键启动（20 分钟）

- [ ] 993. 运行 `docker compose down`
- [ ] 994. 运行 `docker compose up -d`
- [ ] 995. 等 `docker compose ps` 里 db 变 healthy
- [ ] 996. 浏览器打开 `http://127.0.0.1:8000/docs`
- [ ] 997. 调一个接口（GET `/todos` 或登录）确认可用
- [ ] 998. 若 2 分钟内没起来：看 `docker compose logs api --tail 30` 找原因
- [ ] 999. 在 `notes/问题表.md` 记录「验收一 通过/不通过 + 原因」
- [ ] 1000. 保存

#### 节 126　验收二：测试全绿（20 分钟）

- [ ] 1001. 运行 `pytest -q`
- [ ] 1002. 确认全部 passed、0 failed
- [ ] 1003. 数总用例数，记到 `study/成果/Day44_126.txt`
- [ ] 1004. 运行 `pytest --cov=app -q` 记覆盖率数字
- [ ] 1005. 数字与 节114 对比（应不低）
- [ ] 1006. 若失败，看第一个失败断言并修
- [ ] 1007. 在问题表顶部给 节125–128 打勾
- [ ] 1008. 保存

#### 节 127　验收三：60 秒架构口述（20 分钟）

- [ ] 1009. 写 3 行骨架：接入层（路由/认证依赖）、业务层（service）、存储层（MySQL + Redis）
- [ ] 1010. 补一句：缓存读路径（先 Redis，未命中查库回填）
- [ ] 1011. 补一句：写路径（写库后删缓存）
- [ ] 1012. 看着骨架，开手机录音说 60 秒
- [ ] 1013. 回听一次，记最多 2 处说不顺的地方
- [ ] 1014. 再说一遍
- [ ] 1015. 把录音或文字稿存进 `study/成果/Day44_127.txt`
- [ ] 1016. 收尾

#### 节 128　寒假结业（25 分钟）

- [ ] 1017. 新建 `study\成果\寒假结业报告.md`
- [ ] 1018. 写「做了什么」：3–5 条（项目、接口数、测试数、覆盖率、Docker 三服务）
- [ ] 1019. 写「数字」：用例数 / 覆盖率 / 接口数 / 一次全新启动耗时
- [ ] 1020. 写「3 个坑」：每坑一句现象 + 一句怎么修的
- [ ] 1021. 写「还没解决的」：问题表剩余条目（≤3 条）
- [ ] 1022. 在仓库根运行 `git add backend-plan notes study` 并 commit：`git commit -m "backend: 寒假冲刺结业（作品一）"`
- [ ] 1023. 运行 `git log --oneline -1` 确认
- [ ] 1024. 在 `notes/问题表.md` 顶部写「第2编完成 2027-02-19」，第2编结束

---

# 第3编　学期推进（2027-03-01 – 06-30，16 周 × 6 节 = 96 节 / 768 款｜章 9–12｜节 129–224｜款 1025–1792）

> 前置：第2编作品一已完成。每周固定 3 次（建议周一 / 周三 / 周六），每次 45 分钟 = 连续 2 节。章末验收不过不进入下一章。

## 第9章　3 月：把框架替你做过的动作亲手做一遍（第 9–12 周 · 节 129–152 · 24 节 / 192 款）

### 第 9 周（03-01 – 03-06）用 socket 手写 HTTP

#### 节 129　socket 收到原始请求（20 分钟）

- [ ] 1025. 新建目录 `backend-plan\lab\`，新建 `lab\raw_http.py`
- [ ] 1026. 写 `import socket`，建 `s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)`
- [ ] 1027. 写 `s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)`（避免端口占用），再 `s.bind(("127.0.0.1", 8000))`
- [ ] 1028. 写 `s.listen(1)`，`print("listening...")`
- [ ] 1029. 写 `conn, addr = s.accept()` 打印 addr
- [ ] 1030. 写 `data = conn.recv(4096)`，打印 `data.decode(errors="replace")`
- [ ] 1031. 运行 `python lab\raw_http.py`，浏览器访问 `http://127.0.0.1:8000/`
- [ ] 1032. 终端能看到 `GET / HTTP/1.1` 开头的那行

#### 节 130　手写最小 HTTP 响应（20 分钟）

- [ ] 1033. 在 节129 脚本里 `conn.recv` 之后，准备 `body = b"hello"`
- [ ] 1034. 写响应状态行：`b"HTTP/1.1 200 OK\r\n"`
- [ ] 1035. 写头：`b"Content-Type: text/plain\r\n"` 与 `Content-Length: {len(body)}\r\n`
- [ ] 1036. 写空行 `\r\n`，拼上 body
- [ ] 1037. `conn.sendall(response)` 后 `conn.close()`
- [ ] 1038. 重启脚本，浏览器打开 `http://127.0.0.1:8000/`
- [ ] 1039. 页面显示 hello 即通
- [ ] 1040. 把终端收到的请求行存进 `study/成果/W5_5-2.txt`

#### 节 131　解析请求行并分支路由（20–25 分钟）

- [ ] 1041. 把 `data.decode()` 按 `\r\n` 切块，取第一块：`request_line`
- [ ] 1042. `method, path, version = request_line.split(" ")`
- [ ] 1043. 写 `if path == "/": body = b"home" elif path == "/ping": body = b"pong" else: status = "404 Not Found"; body = b"not found`
- [ ] 1044. 把状态行改成用 `status`（默认 `"200 OK"`）
- [ ] 1045. 重启脚本，浏览器访问 `/` 看 home
- [ ] 1046. 访问 `/ping` 看 pong
- [ ] 1047. 访问 `/abc` 看 not found
- [ ] 1048. 把三次输出存 `study/成果/W5_5-3.txt`

#### 节 132　读请求体并回显（20–25 分钟）

- [ ] 1049. 把请求按 `\r\n\r\n` 分成头和体两部分：`head, _, rest = text.partition("\r\n\r\n")`
- [ ] 1050. 在 head 里逐行找 `Content-Length:` 头，取出数字 `length`
- [ ] 1051. 若长度大于当前 rest 的字节数，再 `conn.recv(length - len(rest_bytes))` 补齐
- [ ] 1052. 把完整请求体存进 `body_recv`
- [ ] 1053. 当 `method == "POST"` 时，把 `body_recv` 原样作为响应 body
- [ ] 1054. 用 PowerShell `Invoke-RestMethod -Method Post -Body "hi there" http://127.0.0.1:8000/`
- [ ] 1055. 看返回是不是 `hi there`
- [ ] 1056. 把回显结果存 `study/成果/W5_5-4.txt`

#### 节 133　用标准库重写并对比（20–25 分钟）

- [ ] 1057. 新建 `lab\std_http.py`，写 `from http.server import BaseHTTPRequestHandler, HTTPServer`
- [ ] 1058. 写一个 `class Handler(BaseHTTPRequestHandler)`，实现 `do_GET`
- [ ] 1059. `do_GET` 里 `self.send_response(200)`、`self.send_header("Content-Type", "text/plain")`、`self.end_headers()`、`self.wfile.write(b"hello")`
- [ ] 1060. 底部写 `HTTPServer(("127.0.0.1", 8001), Handler).serve_forever()`
- [ ] 1061. 运行后用浏览器打开 `http://127.0.0.1:8001/` 看 hello
- [ ] 1062. 写下 3 条「标准库多了什么」（解析请求、自动带部分头、处理连接）
- [ ] 1063. 写下 1 条「标准库也没做什么」（路由、JSON、校验）
- [ ] 1064. 4 条结论写进 `notes/W5-http.md` 草稿

#### 节 134　第 9 周笔记与提交（20 分钟）

- [ ] 1065. 新建 `notes/W5-http.md`
- [ ] 1066. 「概念要点」写 3–5 条：请求行/请求头/请求体、响应三部分、Content-Length、状态码
- [ ] 1067. 「可执行片段」贴 `raw_http.py` 的响应拼接那 5 行
- [ ] 1068. 「错误与修正」写 1 条本周真实错误（如中文乱码、端口被占）
- [ ] 1069. 「待搞清的问题」写至少 1 条
- [ ] 1070. 保留 `lab\` 里的脚本（后面面试还要用），不用删
- [ ] 1071. 运行 `git add` 并 `git commit -m "backend: 第9章 socket手写HTTP"`
- [ ] 1072. `git log --oneline -1` 确认提交

### 第 10 周（03-08 – 03-13）REST 设计

#### 节 135　RESTful 路由表（20–25 分钟）

- [ ] 1073. 打开自己项目的 `todos.py`，把现有路由逐条抄成表格：方法 / 路径 / 状态码 / 用途
- [ ] 1074. 把非名词复数路径改成 `/todos`、`/users`
- [ ] 1075. 统一状态码：POST 201、DELETE 204、GET 200、未登录 401、不存在 404
- [ ] 1076. 在表里检查同一路径不同方法是否齐（GET/POST/PATCH/DELETE）
- [ ] 1077. 写成 `notes/W6-rest.md` 的「概念要点」首条
- [ ] 1078. 把表存为 `study/成果/W6_5-7.md`
- [ ] 1079. 若项目里还有 `getTodo` 这类动词路径，改成 REST 风格
- [ ] 1080. 保存

#### 节 136　幂等实验（20 分钟）

- [ ] 1081. 打开 PowerShell，先起项目服务
- [ ] 1082. 连续两次 `Invoke-RestMethod -Method Put http://127.0.0.1:8000/todos/1 -Body ... -ContentType application/json`（或 PATCH）
- [ ] 1083. 看第二次结果是否与第一次相同（PUT 幂等）
- [ ] 1084. 连续两次 `Invoke-RestMethod -Method Post ... /todos`，看是否每次新建一条（不幂等）
- [ ] 1085. 连续两次 DELETE 同一 id：第二次 404，但状态一致（幂等）
- [ ] 1086. 在笔记写 3 句结论：PUT/DELETE 幂等、POST 不幂等
- [ ] 1087. 把三次响应码存 `study/成果/W6_5-8.txt`
- [ ] 1088. 保存

#### 节 137　分页过滤排序参数（20–25 分钟）

- [ ] 1089. 在 `/todos` 的 `list_todos` 路由里加参数 `done: bool | None = None`
- [ ] 1090. 加 `q: str | None = None`
- [ ] 1091. 加 `sort: str = "id"`、`page: int = 1`、`size: int = 10`
- [ ] 1092. 在查询里：`done is not None` 时加 `where(Todo.done == done)`
- [ ] 1093. `q` 非空时加 `where(Todo.title.contains(q))`
- [ ] 1094. 排序：只允许白名单字段 `id/created_at/done`，否则 400；`size` 上限 100
- [ ] 1095. 分页用 `offset((page-1)*size).limit(size)`
- [ ] 1096. 打开 `/docs` 确认 5 个参数都显示，并各测一次

#### 节 138　统一错误响应体（20–25 分钟）

- [ ] 1097. 新建 `app\core\errors.py`，定义 `class AppError(Exception)`（含 code、message、status_code）
- [ ] 1098. 在 `app\main.py` 写 `@app.exception_handler(AppError)` 的异步处理函数
- [ ] 1099. 返回 `JSONResponse(status_code=exc.status_code, content={"error": {"code": exc.code, "message": exc.message}})`
- [ ] 1100. 再写一个 `@app.exception_handler(HTTPException)` 把 FastAPI 默认的 `detail` 也改成统一格式
- [ ] 1101. 在 `get_todo` 的 404 处换成抛 `AppError("TODO_NOT_FOUND", "待办不存在", 404)`
- [ ] 1102. 重启后访问 `/todos/999` 看返回结构
- [ ] 1103. 无 token 调 `/todos` 看 401 也是统一结构
- [ ] 1104. 把两个响应体贴进 `study/成果/W6_5-10.txt`

#### 节 139　路由版本前缀（20 分钟）

- [ ] 1105. 在 `app\main.py` 给 `include_router` 加 `prefix="/api/v1"`
- [ ] 1106. 重启服务，访问旧路径 `/todos` 确认 404
- [ ] 1107. 访问新路径 `/api/v1/todos` 确认 200
- [ ] 1108. 刷新 `/docs`，看接口分组前缀
- [ ] 1109. 更新 README 的 API 列表（加 `/api/v1`）
- [ ] 1110. 在笔记写 1 句：版本前缀让旧接口可以并存/迁移
- [ ] 1111. 把 404→200 结果存 `study/成果/W6_5-11.txt`
- [ ] 1112. 保存

#### 节 140　第 10 周笔记与提交（20 分钟）

- [ ] 1113. 新建 `notes/W6-rest.md`
- [ ] 1114. 要点栏：REST 名词复数、状态码、幂等、分页/过滤/排序、统一错误格式、版本化
- [ ] 1115. 可执行片段：贴 `AppError` 与 handler 的 8 行
- [ ] 1116. 错误与修正：贴 1 条本周真实问题
- [ ] 1117. 待搞清：至少 1 条
- [ ] 1118. 运行 `pytest -q` 确认改路由前缀后旧测试需同步改（改测试里的路径）
- [ ] 1119. 全绿后 `git commit -m "backend: 第10章 REST设计与统一错误"`
- [ ] 1120. `git log --oneline -1` 确认

### 第 11 周（03-15 – 03-20）JWT 原理手写

#### 节 141　手写 base64url 拼接（20–25 分钟）

- [ ] 1121. 新建 `lab\jwt_manual.py`，写 `import base64, json, hmac, hashlib`
- [ ] 1122. 写 `def b64url(data: bytes) -> str: return base64.urlsafe_b64encode(data).rstrip(b"=").decode()`
- [ ] 1123. 写 `header = {"alg": "HS256", "typ": "JWT"}`
- [ ] 1124. 写 `payload = {"sub": "alice", "exp": 1900000000}`（先随便给一个未来时间戳）
- [ ] 1125. 分别 `b64url(json.dumps(...).encode())` 得到 `h` 和 `p`
- [ ] 1126. 写 `signing_input = f"{h}.{p}"`
- [ ] 1127. 先只拼 `token = f"{h}.{p}.x"` 打印看结构
- [ ] 1128. 把 `h.p` 存到 `study/成果/W7_5-13.txt`

#### 节 142　手写 HMAC 签名并与 PyJWT 比对（20 分钟）

- [ ] 1129. 在 `jwt_manual.py` 写 `secret = "dev-secret"`
- [ ] 1130. 写 `sig = b64url(hmac.new(secret.encode(), signing_input.encode(), hashlib.sha256).digest())`
- [ ] 1131. `token = f"{signing_input}.{sig}"`，打印
- [ ] 1132. 在另一个终端用 PyJWT 调 `jwt.decode(token, secret, algorithms=["HS256"])` 验证：解出 payload 即签名与格式都对
- [ ] 1133. 用 `jwt.encode(payload, secret, algorithm="HS256")` 生成官方 token
- [ ] 1134. 把官方 token 的后两段与手写的对比，应完全一致
- [ ] 1135. 把两个 token 打印存 `study/成果/W7_5-14.txt`
- [ ] 1136. 保存

#### 节 143　篡改载荷验证（20 分钟）

- [ ] 1137. 在 `jwt_manual.py` 里把 payload 改成 `{"sub": "admin", ...}`
- [ ] 1138. 用原来的 `sig` 拼成新 token
- [ ] 1139. 用 `jwt.decode(new_token, secret, algorithms=["HS256"])` 验证
- [ ] 1140. 捕获异常并打印异常类型名（应为 `InvalidSignatureError`）
- [ ] 1141. 注意不要刷新签字，观察确实失败
- [ ] 1142. 写 1 句结论：改载荷但不重签 → 签名对不上 → 验签失败
- [ ] 1143. 把异常名与结论写进 `notes/W7-jwt.md` 草稿
- [ ] 1144. 保存

#### 节 144　项目里实测试过期（20 分钟）

- [ ] 1145. 打开 `app\core\config.py`，临时把 `access_token_minutes` 默认值改成 0.1（或直接到 `.env` 写 0.1）
- [ ] 1146. 重启 uvicorn，在 `/docs` 登录拿新 token
- [ ] 1147. 立刻调 `/auth/me` 应 200
- [ ] 1148. 等 10 秒后再调，应返回 401
- [ ] 1149. 看 uvicorn 日志/代码确认是 `ExpiredSignatureError` 被转成 401
- [ ] 1150. 把 `.env` 改回 60，重启恢复
- [ ] 1151. 把两次响应码存 `study/成果/W7_5-16.txt`
- [ ] 1152. 保存

#### 节 145　签名与加密的区别（20 分钟）

- [ ] 1153. 写第 1 句：JWT 前两段是 base64url 编码，不是加密
- [ ] 1154. 写第 2 句：任何人都能 decode 看 payload，所以不能放密码/敏感信息
- [ ] 1155. 写第 3 句：签名只保证「没被改」，不保证「看不到」
- [ ] 1156. 自己用 base64 解一下一个 token 的 payload，看到明文 JSON 佐证
- [ ] 1157. 把 3 句写进 `notes/W7-jwt.md`
- [ ] 1158. 若想加密该用什么，写 1 个词（如 JWE）即可，不展开
- [ ] 1159. 核对 3 句里没有把「签名」误说成「加密」
- [ ] 1160. 保存

#### 节 146　第 11 周笔记与提交（20 分钟）

- [ ] 1161. 整理 `notes/W7-jwt.md` 四栏
- [ ] 1162. 要点栏：JWT 三段结构、base64url、HS256 签名、篡改失败、过期、只签不加密
- [ ] 1163. 可执行片段：贴 `jwt_manual.py` 的签名 4 行
- [ ] 1164. 错误与修正：写 1 条本周真实错误
- [ ] 1165. 待搞清：至少 1 条
- [ ] 1166. 确认 `lab\jwt_manual.py` 可独立运行
- [ ] 1167. `git add` 并 `git commit -m "backend: 第11章 手写JWT原理"`
- [ ] 1168. `git log --oneline -1` 确认

### 第 12 周（03-22 – 03-27）缓存头、跨域、中间件

#### 节 147　给接口加 ETag（20–25 分钟）

- [ ] 1169. 在 `/api/v1/todos/{id}` 的路由里返回前算内容哈希：`etag = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()`
- [ ] 1170. 在响应里设头：用 `response: Response` 参数，`response.headers["ETag"] = f'"{etag}"'`
- [ ] 1171. 运行 `curl -i http://127.0.0.1:8000/api/v1/todos/1 -H "Authorization: Bearer ..."`（PowerShell 用 `curl.exe -i`）
- [ ] 1172. 看返回头里出现 `ETag: "..."`
- [ ] 1173. 若用 Invoke-RestMethod 看不到头：改用 `curl.exe -i`
- [ ] 1174. 记下 ETag 值
- [ ] 1175. 把带头的响应贴进 `study/成果/W8_5-19.txt`
- [ ] 1176. 保存

#### 节 148　条件请求 304（20–25 分钟）

- [ ] 1177. 在路由函数里加参数 `if_none_match: str | None = Header(None, alias="If-None-Match")`
- [ ] 1178. 在设 ETag 前判断：若 `if_none_match == f'"{etag}"'`，返回 `Response(status_code=304)`
- [ ] 1179. 重启服务，先请求一次拿到 ETag 值
- [ ] 1180. 再请求带上 `-H "If-None-Match: \"<值>\""`
- [ ] 1181. 看响应码 304 且 body 为空
- [ ] 1182. 改一下 todo 的 title 后再带旧 ETag 请求，应 200 返回新内容
- [ ] 1183. 把 304 与 200 两次响应存 `study/成果/W8_5-20.txt`
- [ ] 1184. 保存

#### 节 149　CORS 实验（20 分钟）

- [ ] 1185. 新建一个临时 `lab\cors.html`，写一段 `fetch("http://127.0.0.1:8000/api/v1/todos")` 并把结果写到页面
- [ ] 1186. 双击 html 打开（file:// 源），打开 F12 控制台看是否报 CORS 阻止
- [ ] 1187. 在 `app\main.py` 加 `from fastapi.middleware.cors import CORSMiddleware`
- [ ] 1188. 先写 `app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])` 测通，下一款再收窄
- [ ] 1189. 重启服务再打开 html，看请求通了
- [ ] 1190. 把 allow_origins 改成只放行一个源，确认规则生效
- [ ] 1191. 在笔记写 1 句：CORS 是浏览器行为，服务端要返回对应响应头
- [ ] 1192. 把结果存 `study/成果/W8_5-21.txt`

#### 节 150　请求耗时中间件（20–25 分钟）

- [ ] 1193. 新建 `app\core\timing.py`（或写进 `main.py`）
- [ ] 1194. 写 `@app.middleware("http")` 的 `async def add_timing(request, call_next):`
- [ ] 1195. 记录 `start = time.perf_counter()`
- [ ] 1196. `response = await call_next(request)`
- [ ] 1197. 算 `elapsed = (time.perf_counter() - start) * 1000`
- [ ] 1198. `response.headers["X-Process-Time-Ms"] = f"{elapsed:.2f}"` 并打印一行日志
- [ ] 1199. 重启后请求任意接口，终端每条请求日志都有毫秒数
- [ ] 1200. 用 `curl.exe -i` 看响应头也有 `X-Process-Time-Ms`

#### 节 151　月度闭卷画全链路图（20–25 分钟）

- [ ] 1201. 在纸上/空白页写 7 个框：浏览器 → CORS/中间件 → 路由 → 依赖(get_db/get_current_user) → service → MySQL；Redis 挂在 路由/service 之间
- [ ] 1202. 画箭头：请求从左边进，响应从右边回
- [ ] 1203. 在箭头旁标出缓存查询位置（读单条时先 Redis）
- [ ] 1204. 标出认证检查位置（依赖里 decode + 黑名单）
- [ ] 1205. 标出耗时中间件的计时起点与终点
- [ ] 1206. 与真实代码核对：每个框能指出对应文件/函数
- [ ] 1207. 把图拍照或写成 ASCII 存 `study/成果/W8_5-23.md`
- [ ] 1208. 保存

#### 节 152　月复盘与提交（20 分钟）

- [ ] 1209. 写「有效」：本月哪 2 件事真正学会了（附证据文件）
- [ ] 1210. 写「无效」：哪 1 件事花了时间没效果
- [ ] 1211. 写「下月改」：4 月的 1 条调整（如某节难度大要拆）
- [ ] 1212. 把 3 句写进 `notes/W8-review.md`
- [ ] 1213. 检查 `study/成果/` 里 3 月证据齐（每周至少 1 个）
- [ ] 1214. 运行 `pytest -q` 确认项目仍全绿
- [ ] 1215. `git add` 并 `git commit -m "backend: 第12章 缓存头中间件与3月复盘"`
- [ ] 1216. 更新 `notes/问题表.md` 顶部「第 9 章完成日期」

## 第10章　4 月：Alembic 迁移与项目打磨（第 13–16 周 · 节 153–176 · 24 节 / 192 款）

> 本月原则：**不新增功能**，只做迁移、清理、性能、测试。

### 第 13 周（03-29 – 04-03）Alembic

#### 节 153　初始化 Alembic（20 分钟）

- [ ] 1217. 运行 `python -m pip install alembic`
- [ ] 1218. 在 `backend-plan` 下运行 `alembic init migrations`
- [ ] 1219. 打开生成的 `alembic.ini`，把 `sqlalchemy.url =` 那行先注释掉
- [ ] 1220. 打开 `migrations\env.py`，找到 `target_metadata = None` 改成 `from app.db import Base` 后接 `target_metadata = Base.metadata`（并 import models 保证注册）
- [ ] 1221. 在 env.py 里把 url 设成从 `os.getenv("DATABASE_URL")` 或 `settings.database_url` 读
- [ ] 1222. 运行 `alembic current` 看能否连库（无版本输出正常）
- [ ] 1223. 把 `alembic.ini` 里 `prepend_sys_path = .` 确认存在（找不到 app 模块时加）
- [ ] 1224. 保存

#### 节 154　生成首版迁移（20–25 分钟）

- [ ] 1225. 先确保数据库为空库（或新建 `appdb_mig` 库），避免 autogenerate 把已有表当已有
- [ ] 1226. 运行 `alembic revision --autogenerate -m "init"`
- [ ] 1227. 看输出生成的文件路径 `migrations\versions\xxxx_init.py`
- [ ] 1228. 打开该文件，确认 `upgrade()` 里有 users 与 todos 的 create_table
- [ ] 1229. 检查外键和索引是否也在里面
- [ ] 1230. 若少了表：检查 `app\models\__init__.py` 是否 import 了两个模型
- [ ] 1231. 把生成文件的关键片段贴进 `study/成果/W9_6-2.txt`
- [ ] 1232. 保存

#### 节 155　upgrade 建出全部表（20 分钟）

- [ ] 1233. 在 MySQL 新库里执行 `alembic upgrade head`
- [ ] 1234. 进 MySQL 客户端运行 `SHOW TABLES;`，应看到 users、todos、alembic_version
- [ ] 1235. 运行 `SHOW CREATE TABLE todos;` 核对字段与 model 一致
- [ ] 1236. 运行 `SELECT * FROM alembic_version;` 看到版本号
- [ ] 1237. 把数据库连接串写进 README 的「环境变量」确认与实际一致
- [ ] 1238. 若报错：看报错最后一行，常见是 pymysql 没装或密码不对
- [ ] 1239. 把 SHOW TABLES 输出存 `study/成果/W9_6-3.txt`
- [ ] 1240. 保存

#### 节 156　加一列并迁移（20–25 分钟）

- [ ] 1241. 在 `app\models\todo.py` 给 Todo 加 `priority: Mapped[int] = mapped_column(default=1)`
- [ ] 1242. 运行 `alembic revision --autogenerate -m "add todo priority"`
- [ ] 1243. 打开新迁移文件，确认 `add_column('todos', sa.Column('priority', sa.Integer(), nullable=False, server_default='1'))` 类似内容
- [ ] 1244. 若 nullable=False 没 server_default 会失败，补上 server_default
- [ ] 1245. 运行 `alembic upgrade head`
- [ ] 1246. 运行 `SHOW COLUMNS FROM todos;` 看到 priority
- [ ] 1247. 把新迁移文件贴进 `study/成果/W9_6-4.txt`
- [ ] 1248. 保存

#### 节 157　downgrade 与再次 upgrade（20 分钟）

- [ ] 1249. 运行 `alembic downgrade -1`
- [ ] 1250. 运行 `SHOW COLUMNS FROM todos;` 确认 priority 列没了
- [ ] 1251. 运行 `alembic upgrade head`
- [ ] 1252. 再 SHOW COLUMNS 确认列回来且默认值 1
- [ ] 1253. 若 downgrade 报错：打开迁移文件的 `downgrade()` 检查是否写了 `drop_column`
- [ ] 1254. 运行 `alembic history` 看两条版本链
- [ ] 1255. 把 history 输出存 `study/成果/W9_6-5.txt`
- [ ] 1256. 保存

#### 节 158　第 13 周笔记与提交（20 分钟）

- [ ] 1257. 新建 `notes/W9-alembic.md`
- [ ] 1258. 要点：迁移文件是什么、upgrade/downgrade、autogenerate 的局限（改类型/重命名要手改）、server_default
- [ ] 1259. 可执行片段：贴一条常用命令 `alembic upgrade head` 与 `downgrade -1`
- [ ] 1260. 错误与修正：写 1 条本周真实报错
- [ ] 1261. 待搞清：至少 1 条
- [ ] 1262. 在 README 加一行「首次启动先跑 alembic upgrade head」
- [ ] 1263. `git add` 并 `git commit -m "backend: 第10章 Alembic迁移"`
- [ ] 1264. `git log --oneline -1` 确认

### 第 14 周（04-05 – 04-10）代码清理

#### 节 159　抽取重复代码（20–25 分钟）

- [ ] 1265. 打开 `app\services\todo_service.py`，找重复的查询拼装或 404 判断
- [ ] 1266. 把「按 id + user_id 查 todo 或抛 404」抽成 `_get_or_404(db, todo_id, user_id)`
- [ ] 1267. 在 `get/update/delete` 三处调用它
- [ ] 1268. 运行 `pytest -q` 确认全绿
- [ ] 1269. 用 `git diff --stat` 看行数变化（应减少）
- [ ] 1270. 再找 1 处重复（如密码校验/统一返回），同法抽一次
- [ ] 1271. 把「抽了什么」写 1 句进笔记
- [ ] 1272. 保存

#### 节 160　模型与迁移一致性检查（20 分钟）

- [ ] 1273. 运行 `alembic revision --autogenerate -m "check"` 看生成文件是否是空操作
- [ ] 1274. 若里面还有 `op.add_column` 等内容：说明 model 与迁移不一致，把缺的迁移补上（或回滚在 节156 一起做）
- [ ] 1275. 若是空迁移：删除该文件（或保留一条空版本也可以，推荐删）
- [ ] 1276. 运行 `alembic heads` 看只有一个 head
- [ ] 1277. 运行 `alembic current` 看与 head 一致
- [ ] 1278. 在笔记写 1 句：「每次改 model 后立刻 autogenerate，避免漂移」
- [ ] 1279. 把输出存 `study/成果/W10_6-8.txt`
- [ ] 1280. 保存

#### 节 161　mypy 类型检查（20–25 分钟）

- [ ] 1281. 运行 `python -m pip install mypy`
- [ ] 1282. 在 `backend-plan` 运行 `mypy app --ignore-missing-imports`
- [ ] 1283. 数报错条数，记下来
- [ ] 1284. 先修最容易的（缺类型注解、参数没写类型）
- [ ] 1285. 每修 1 类重跑一次，看数字下降
- [ ] 1286. 目标：报错 ≤ 3 条；实在修不动的在文件里加 `# type: ignore` 并写原因
- [ ] 1287. 把前后数字记进 `notes/W10-cleanup.md` 草稿
- [ ] 1288. 保存

#### 节 162　ruff 格式化（20 分钟）

- [ ] 1289. 运行 `python -m pip install ruff`
- [ ] 1290. 运行 `ruff check app` 看问题数和类型
- [ ] 1291. 运行 `ruff check --fix app` 自动修
- [ ] 1292. 运行 `ruff format app`
- [ ] 1293. 再运行 `ruff check app` 确认 0 问题（或只剩少量需手工）
- [ ] 1294. 运行 `pytest -q` 确认全绿
- [ ] 1295. 把 `ruff check` 与 `pytest` 两条命令写进 README
- [ ] 1296. 保存

#### 节 163　补 5 处 docstring（20 分钟）

- [ ] 1297. 打开 `app\core\security.py`，给 `hash_password`、`verify_password` 各加一行 docstring
- [ ] 1298. 给 `create_access_token` 加 docstring（说明参数与返回）
- [ ] 1299. 给 `decode_token` 加 docstring
- [ ] 1300. 打开 `todo_service.py` 给 `_get_or_404` 加 docstring
- [ ] 1301. 打开 `deps.py` 给 `get_current_user` 加 docstring（3 步流程）
- [ ] 1302. 每处 1 句话，说「做什么、返回什么」
- [ ] 1303. 把 5 处位置列成清单存 `study/成果/W10_6-11.txt`
- [ ] 1304. 保存

#### 节 164　第 14 周笔记与提交（20 分钟）

- [ ] 1305. 新建 `notes/W10-cleanup.md`
- [ ] 1306. 要点：抽取重复、迁移一致性、类型检查、格式化
- [ ] 1307. 可执行片段：贴 mypy/ruff/pytest 三条命令
- [ ] 1308. 错误与修正：写 1 条本周真实问题
- [ ] 1309. 待搞清：至少 1 条
- [ ] 1310. 运行 `pytest -q` 确认仍全绿
- [ ] 1311. `git add` 并 `git commit -m "backend: 第10章 代码清理与静态检查"`
- [ ] 1312. `git log --oneline -1` 确认

### 第 15 周（04-12 – 04-17）性能与可观测性

#### 节 165　组合索引与 EXPLAIN（20–25 分钟）

- [ ] 1313. 在 model 里给 Todo 加 `__table_args__ = (Index("ix_todos_user_done", "user_id", "done"),)`
- [ ] 1314. 生成迁移并 upgrade：`alembic revision --autogenerate -m "idx todos user done"` → `alembic upgrade head`
- [ ] 1315. 进 MySQL 对 `EXPLAIN SELECT * FROM todos WHERE user_id=1 AND done=0;` 记下 type/key
- [ ] 1316. 删索引对照：`DROP INDEX ix_todos_user_done ON todos;` 再 EXPLAIN
- [ ] 1317. 再 upgrade 回来（或 downgrade 再 upgrade）
- [ ] 1318. 对比两次 type：如 ref/range vs ALL
- [ ] 1319. 把两次 EXPLAIN 贴进 `study/成果/W11_6-13.txt`
- [ ] 1320. 保存

#### 节 166　请求计时脚本（20–25 分钟）

- [ ] 1321. 新建 `lab\bench.py`，装 `httpx`（已有），写 `import httpx, time, statistics`
- [ ] 1322. 先用 `/docs` 登录拿 token，写进脚本变量
- [ ] 1323. 循环 100 次：记录每次 `client.get(url, headers=...)` 的 `perf_counter` 耗时（毫秒）
- [ ] 1324. 算平均值和 P95：`sorted(times)[int(len(times)*0.95)-1]`
- [ ] 1325. 打印 `avg=..ms p95=..ms`
- [ ] 1326. 先跑没加缓存/或当前的版本，记录基线
- [ ] 1327. 把数字写进 `notes/W11-perf.md` 草稿
- [ ] 1328. 保存脚本

#### 节 167　缓存命中率日志（20 分钟）

- [ ] 1329. 在 `app\core\cache.py` 加两个模块级计数 `hits = 0; misses = 0`（或 Redis 计数）
- [ ] 1330. 在 `cache_get` 命中时 `hits += 1`，未命中 `misses += 1`
- [ ] 1331. 提供 `def stats(): return hits, misses`
- [ ] 1332. 在 `todos.py` 的 `get_todo` 路由里：若命中/未命中各 `logger.info("cache hit/miss todo_id=%s", todo_id)`
- [ ] 1333. 重启，连续请求同一 id 20 次
- [ ] 1334. 数终端 hit/miss 行数（应为 1 次 miss，19 次 hit）
- [ ] 1335. 把统计存 `study/成果/W11_6-15.txt`
- [ ] 1336. 保存

#### 节 168　统一日志格式（20 分钟）

- [ ] 1337. 在 `app\main.py` 开头写 `logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")`
- [ ] 1338. 重启 uvicorn，看访问日志和自己打的 info 行是否都有时间/级别/模块/消息
- [ ] 1339. 若 uvicorn 访问日志格式不同：在启动命令加 `--log-config` 太麻烦，先接受 uvicorn 自带格式
- [ ] 1340. 统一自己代码的 logger 都为 `logging.getLogger(__name__)`
- [ ] 1341. 跑一次请求，看输出里有 `INFO app.routers.todos ...`
- [ ] 1342. 把一条日志样例行贴进 `notes/W11-perf.md`
- [ ] 1343. 把格式串备份到 `app\core\logging_conf.py` 方便复用
- [ ] 1344. 保存

#### 节 169　全局异常 handler 与日志（20–25 分钟）

- [ ] 1345. 在 `app\main.py` 写 `@app.exception_handler(Exception)` 的 `async def unhandled(request, exc):`
- [ ] 1346. 在 handler 里 `logger.exception("unhandled error")` 记录 traceback
- [ ] 1347. 返回 `JSONResponse(status_code=500, content={"error": {"code": "INTERNAL", "message": "服务器内部错误"}})`
- [ ] 1348. 临时在一个路由里写 `raise RuntimeError("test")`（测完删）
- [ ] 1349. 访问该路由，看响应是 500 和通用信息（没有堆栈）
- [ ] 1350. 看终端/日志文件里有 traceback
- [ ] 1351. 删掉临时的 raise，确认测试仍全绿
- [ ] 1352. 把响应体贴进 `study/成果/W11_6-17.txt`

#### 节 170　第 15 周笔记与提交（20 分钟）

- [ ] 1353. 新建 `notes/W11-perf.md`
- [ ] 1354. 要点：组合索引与最左前缀、P95、缓存命中率、统一日志、异常不露栈
- [ ] 1355. 可执行片段：贴 `lab\bench.py` 的计时循环 5 行
- [ ] 1356. 错误与修正：写 1 条本周真实问题
- [ ] 1357. 待搞清：至少 1 条
- [ ] 1358. 运行 `pytest -q` 确认全绿
- [ ] 1359. `git add` 并 `git commit -m "backend: 第10章 性能与可观测性"`
- [ ] 1360. `git log --oneline -1` 确认

### 第 16 周（04-19 – 04-24）测试加固与月度复盘

#### 节 171　service 单元测试（20–25 分钟）

- [ ] 1361. 新建 `tests\test_todo_service.py`
- [ ] 1362. 用测试 session fixture 直接调 `create_todo(db, payload)` 断言返回 id 非空
- [ ] 1363. 写 `get_todo(db, id)` 存在与不存在两种情况
- [ ] 1364. 写 `list_todos(db, user_id=...)` 只返回该用户的
- [ ] 1365. 写 `_get_or_404` 不存在时抛 `AppError`/404 的测试（`pytest.raises`）
- [ ] 1366. 写 `delete_todo` 后查不到
- [ ] 1367. 运行 `pytest tests/test_todo_service.py -q` 确认 ≥ 5 个用例全绿
- [ ] 1368. 把用例数记进 `study/成果/W12_6-19.txt`

#### 节 172　失败场景测试（20–25 分钟）

- [ ] 1369. 在 `todo_service.py` 捕获数据库连接异常并转成 `AppError("DB_UNAVAILABLE", "数据库暂时不可用", 503)`
- [ ] 1370. 在路由里确保 AppError handler 会返回对应状态码
- [ ] 1371. 写测试：用 `monkeypatch` 把 `SessionLocal` 或 session 的 execute 替换成抛 `OperationalError`
- [ ] 1372. 断言接口返回 503
- [ ] 1373. 断言响应体是统一错误结构且不含 traceback
- [ ] 1374. 运行该测试确认通过
- [ ] 1375. 把测试贴进 `notes/W12` 草稿（下周补全）
- [ ] 1376. 保存

#### 节 173　覆盖率对比（20 分钟）

- [ ] 1377. 运行 `pytest --cov=app --cov-report=term-missing -q`
- [ ] 1378. 记下 TOTAL 百分比
- [ ] 1379. 翻出 节114 时记的 2 月数字
- [ ] 1380. 写一行「2 月 x% → 4 月 y%」
- [ ] 1381. 若下降了：看哪块新增代码没测，补 1 个用例或忽略
- [ ] 1382. 把对比行写进 `notes/W12` 草稿
- [ ] 1383. 把覆盖率输出存 `study/成果/W12_6-21.txt`
- [ ] 1384. 保存

#### 节 174　无新功能自查（20 分钟）

- [ ] 1385. 运行 `git log --oneline --since="2027-03-29" -- backend-plan`
- [ ] 1386. 逐条 commit 归类：修复 / 清理 / 测试 / 性能 / 迁移
- [ ] 1387. 若有「新功能」类：在笔记标出来
- [ ] 1388. 若有多余新功能：评估能否删掉或回滚到之前（不新增功能原则）
- [ ] 1389. 写一张分类清单（条目数 ≤ 10）
- [ ] 1390. 清单贴进 `study/成果/W12_6-22.md`
- [ ] 1391. 在清单末尾写结论：本月是否守住了「不新增功能」
- [ ] 1392. 保存

#### 节 175　月度闭卷画图（20 分钟）

- [ ] 1393. 画表关系：users 1—N todos，标出主键、外键、唯一约束
- [ ] 1394. 标出全部索引：users.username 唯一、todos 的 ix_todos_user_done
- [ ] 1395. 写出 Redis 键设计：`todo:{id}`（string, 60s）、`blacklist:{jti}`、`login:fail:{username}`
- [ ] 1396. 每个键写清过期策略
- [ ] 1397. 对照真实代码核对键名
- [ ] 1398. 改成 ASCII 或拍照存 `study/成果/W12_6-23.md`
- [ ] 1399. 检查图上没有画错外键方向
- [ ] 1400. 保存

#### 节 176　4 月复盘与提交（20 分钟）

- [ ] 1401. 写「有效」2 条（附证据文件）
- [ ] 1402. 写「无效」1 条
- [ ] 1403. 写「5 月改」1 条（例如面试题每周节奏）
- [ ] 1404. 存进 `notes/W12-review.md`
- [ ] 1405. 检查 `study/成果/` 4 月证据齐
- [ ] 1406. 运行 `pytest -q` 确认全绿
- [ ] 1407. `git add` 并 `git commit -m "backend: 第10章 测试加固与4月复盘"`
- [ ] 1408. 更新 `notes/问题表.md` 顶部「第 10 章完成日期」

## 第11章　5 月：面试题（每周一题，先写验证代码再写答案）（第 17–20 周 · 节 177–200 · 24 节 / 192 款）

### 第 17 周（04-26 – 05-01）题 1：可变默认参数与闭包延迟绑定

#### 节 177　复现默认参数坑（20 分钟）

- [ ] 1409. 新建 `lab\q01_default_arg.py`
- [ ] 1410. 写 `def add_item(x, bucket=[]): bucket.append(x); return bucket`
- [ ] 1411. 调 `add_item(1)` 打印，再调 `add_item(2)` 打印
- [ ] 1412. 观察第二次结果里出现了 `[1, 2]`
- [ ] 1413. 写 1 句现象：「默认参数 [] 只在函数定义时创建一次」
- [ ] 1414. 把运行输出存 `study/成果/W13_7-1.txt`
- [ ] 1415. 不改代码，先看现象
- [ ] 1416. 保存

#### 节 178　修法与闭包延迟绑定（20–25 分钟）

- [ ] 1417. 在文件里写修法：`def add_item2(x, bucket=None): if bucket is None: bucket = []; ...`
- [ ] 1418. 调两次确认互不影响
- [ ] 1419. 写闭包例子：`funcs = [lambda: i for i in range(3)]`
- [ ] 1420. 打印 `[f() for f in funcs]`，看到 `[2,2,2]` 而不是 `[0,1,2]`
- [ ] 1421. 修法：`[lambda i=i: i for i in range(3)]`
- [ ] 1422. 再打印验证 `[0,1,2]`
- [ ] 1423. 写 1 句原因：闭包捕获变量本身，不是值
- [ ] 1424. 把两段修法贴进 `study/成果/W13_7-2.txt`

#### 节 179　三行答案要点（20 分钟）

- [ ] 1425. 写第 1 行「现象」：连续调用结果被上次调用影响
- [ ] 1426. 写第 2 行「原因」：默认值在 def 时求值一次，所有调用共用同一对象
- [ ] 1427. 写第 3 行「修法」：默认值用 None，函数体内再建新对象；闭包用默认参数绑定当前值
- [ ] 1428. 合上代码，只看这 3 行能否讲清
- [ ] 1429. 用一句话补「为什么 Python 这么设计」（函数对象属性 __defaults__）
- [ ] 1430. 抽查：`add_item.__defaults__` 打印看是否同一个 list
- [ ] 1431. 把 3 行写进 `notes/q01.md`
- [ ] 1432. 保存

#### 节 180　录 90 秒讲解（20 分钟）

- [ ] 1433. 打开手机录音，先深呼吸一次
- [ ] 1434. 按「现象 → 例子 → 原因 → 修法」讲 90 秒内
- [ ] 1435. 停录，回听
- [ ] 1436. 记 1 处说不清的地方（写进 q01.md）
- [ ] 1437. 针对那处再查 1 分钟
- [ ] 1438. 再录第二遍
- [ ] 1439. 回听确认那处说顺了
- [ ] 1440. 录音文件或文字稿存 `study/成果/W13_7-4.txt`

#### 节 181　讲稿归档（20 分钟）

- [ ] 1441. 把 q01 的 3 行要点 + 1 段代码 + 录制日期整理进 `notes/q01.md`
- [ ] 1442. 标题写 `# Q01 可变默认参数与闭包延迟绑定`
- [ ] 1443. 代码放代码块（` ```python `）
- [ ] 1444. 标上对应文件 `lab\q01_default_arg.py`
- [ ] 1445. 在 q01.md 里加一行「复试口述稿」（≤150 字）
- [ ] 1446. 检查文件里没有乱码
- [ ] 1447. 把文件路径加到 `notes/README.md` 的题目清单（没有就建一个）
- [ ] 1448. 保存

#### 节 182　周复盘与提交（20 分钟）

- [ ] 1449. 写「有效」：这周哪一步让你真记住了（如自己复现出 [2,2,2]）
- [ ] 1450. 写「无效」：哪一步花时间没用
- [ ] 1451. 写「下周改」1 条
- [ ] 1452. 存 `notes/W13-review.md`
- [ ] 1453. 检查 `study/成果/` 里 节177–181 的证据
- [ ] 1454. 运行 `pytest -q` 确认项目没被 lab 改动影响
- [ ] 1455. `git add` 并 `git commit -m "backend: 第17周 面试题Q01可变默认参数"`
- [ ] 1456. `git log --oneline -1` 确认

### 第 18 周（05-03 – 05-08）题 2：GIL、线程、进程、协程怎么选

#### 节 183　线程 IO 密集实验（20 分钟）

- [ ] 1457. 新建 `lab\q02_concurrency.py`，写 `import threading, time`
- [ ] 1458. 写 `def sleeper(): time.sleep(1)`
- [ ] 1459. 记录 `t0 = time.perf_counter()`，起 2 个 `threading.Thread(target=sleeper)`
- [ ] 1460. `start()` 两个线程并 `join()` 两个
- [ ] 1461. 打印 `耗时 = time.perf_counter() - t0`
- [ ] 1462. 运行看是否约 1 秒（不是 2 秒）
- [ ] 1463. 把输出存 `study/成果/W14_7-7.txt`
- [ ] 1464. 保存

#### 节 184　进程 CPU 密集实验（20–25 分钟）

- [ ] 1465. 写 `def cpu_work(): sum(i*i for i in range(10_000_000))`
- [ ] 1466. 先单进程跑一次，记耗时
- [ ] 1467. 写 `from multiprocessing import Pool` 版本，起 2 个进程各跑一次
- [ ] 1468. 对比单进程 vs 2 进程总耗时（注意 Windows 下要写 `if __name__ == "__main__":`）
- [ ] 1469. 若 2 进程更快：印证多核利用；若差不多：说明启动开销
- [ ] 1470. 记下两组数字
- [ ] 1471. 输出存 `study/成果/W14_7-8.txt`
- [ ] 1472. 保存

#### 节 185　asyncio 并发实验（20 分钟）

- [ ] 1473. 在文件里写 `import asyncio`
- [ ] 1474. 写 `async def main(): await asyncio.gather(asyncio.sleep(1), asyncio.sleep(1))`
- [ ] 1475. 计时 `asyncio.run(main())`
- [ ] 1476. 运行看到约 1 秒
- [ ] 1477. 再写一个错误示范：在 async 函数里用 `time.sleep(1)` 顺序执行
- [ ] 1478. 对比写出「同步阻塞事件循环」的观察
- [ ] 1479. 输出存 `study/成果/W14_7-9.txt`
- [ ] 1480. 保存

#### 节 186　三行对照表（20 分钟）

- [ ] 1481. 表格 3 列：场景 / 推荐方式 / 理由
- [ ] 1482. 第 1 行：IO 密集（网络/磁盘）→ 线程 或 asyncio
- [ ] 1483. 第 2 行：CPU 密集 → 多进程（或子解释器/C 扩展）
- [ ] 1484. 第 3 行：高并发 IO、单线程事件循环 → asyncio
- [ ] 1485. 表下补 1 句：GIL 让同一时刻只有一个线程执行字节码
- [ ] 1486. 对照本周三组实测数字，在表里各填一个对应耗时
- [ ] 1487. 表存 `notes/q02.md`
- [ ] 1488. 保存

#### 节 187　录 90 秒讲解（20 分钟）

- [ ] 1489. 按「GIL 是什么 → 三种方式怎么选 → 各自代价」讲 90 秒
- [ ] 1490. 必须提到本周实测数字至少 1 个
- [ ] 1491. 回听，记 1 处说不清
- [ ] 1492. 补查那处
- [ ] 1493. 重录第二遍
- [ ] 1494. 回听确认顺了
- [ ] 1495. 录音/文稿存 `study/成果/W14_7-11.txt`
- [ ] 1496. 保存

#### 节 188　讲稿归档与提交（20 分钟）

- [ ] 1497. 整理 `notes/q02.md`：要点 3 行 + 代码片段 + 口述稿
- [ ] 1498. 核对文中数字与 节183–185 的输出一致
- [ ] 1499. 在 q02.md 标注文件 `lab\q02_concurrency.py`
- [ ] 1500. 在 `notes/README.md` 清单加 Q02
- [ ] 1501. 写周复盘 3 句进 `notes/W14-review.md`
- [ ] 1502. 运行 `pytest -q` 确认测试仍全绿
- [ ] 1503. `git add` 并 `git commit -m "backend: 第18周 面试题Q02并发与GIL"`
- [ ] 1504. `git log --oneline -1` 确认

### 第 19 周（05-10 – 05-15）题 3：索引、事务隔离、N+1

#### 节 189　EXPLAIN 自查（20 分钟）

- [ ] 1505. 打开 MySQL 客户端，连上项目库
- [ ] 1506. 对最常用查询运行 `EXPLAIN SELECT * FROM todos WHERE user_id=1 ORDER BY id;`
- [ ] 1507. 记录 type、key、rows 三列
- [ ] 1508. 在测试库执行 `ALTER TABLE todos DROP INDEX ix_todos_user_done;`，再 EXPLAIN 同一条
- [ ] 1509. 再 EXPLAIN 同一条，记录三列
- [ ] 1510. 对比两组结果，写 1 句差异
- [ ] 1511. 把两组贴进 `study/成果/W15_7-13.txt`
- [ ] 1512. 保存

#### 节 190　事务隔离实验（20–25 分钟）

- [ ] 1513. 开两个 MySQL 客户端窗口（A 和 B），都 `USE appdb_test;`（用测试库）
- [ ] 1514. A：`SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` 然后 `START TRANSACTION;`
- [ ] 1515. A 查一行数据 `SELECT title FROM todos WHERE id=1;`
- [ ] 1516. B：`UPDATE todos SET title='changed' WHERE id=1;`（自动提交）
- [ ] 1517. A 再查同一行，看到变了（不可重复读）
- [ ] 1518. 把隔离级别改 REPEATABLE READ 再重复前面几款（款 1514–1517），看到 A 两次结果一致
- [ ] 1519. 把两次观察写进 `notes/q03.md` 草稿
- [ ] 1520. 关掉两个窗口的会话（exit）

#### 节 191　N+1 复查（20 分钟）

- [ ] 1521. 在项目里开 `echo=True`（从 settings 临时打开）
- [ ] 1522. 构造 3 个用户各 2 条待办的测试数据（脚本）
- [ ] 1523. 写一个接口/脚本查 3 个用户并打印每个用户的 todos 数量
- [ ] 1524. 数 SQL 条数（不优化应是 1 + 3）
- [ ] 1525. 改成 `selectinload(User.todos)` 后再数（应为 2）
- [ ] 1526. 记下「4 条 → 2 条」
- [ ] 1527. 关掉 echo（改回配置）
- [ ] 1528. 把数字贴进 `notes/q03.md`

#### 节 192　三行答案要点（20 分钟）

- [ ] 1529. 第 1 行：索引是什么、为什么快、最左前缀
- [ ] 1530. 第 2 行：四种隔离级别 + 脏读/不可重复读/幻读
- [ ] 1531. 第 3 行：N+1 是什么、怎么发现、怎么修
- [ ] 1532. 每行不超过 2 句
- [ ] 1533. 对照本周实验，给每行补 1 个你测出的数字或现象
- [ ] 1534. 检查是否把「索引越多越好」说错（要写代价）
- [ ] 1535. 写进 `notes/q03.md`
- [ ] 1536. 保存

#### 节 193　录 90 秒讲解（20 分钟）

- [ ] 1537. 只讲三题合起来 90 秒：先索引、再隔离、再 N+1
- [ ] 1538. 每题带 1 个自己测的数字
- [ ] 1539. 回听记 1 处说不清
- [ ] 1540. 补查
- [ ] 1541. 重录
- [ ] 1542. 确认 90 秒内说完
- [ ] 1543. 录音/稿存 `study/成果/W15_7-17.txt`
- [ ] 1544. 保存

#### 节 194　讲稿归档与提交（20 分钟）

- [ ] 1545. 整理 `notes/q03.md` 完整
- [ ] 1546. 核对数字与 节189–191 输出一致
- [ ] 1547. 标文件 `lab\` 与 SQL 脚本名
- [ ] 1548. `notes/README.md` 清单加 Q03
- [ ] 1549. 周复盘 3 句进 `notes/W15-review.md`
- [ ] 1550. 运行 `pytest -q` 确认全绿
- [ ] 1551. `git add` 并 `git commit -m "backend: 第19周 面试题Q03索引事务N+1"`
- [ ] 1552. `git log --oneline -1` 确认

### 第 20 周（05-17 – 05-22）题 4：依赖注入、Pydantic 校验、同步与异步端点

#### 节 195　依赖覆盖实验（20–25 分钟）

- [ ] 1553. 在 `tests\conftest.py` 加一个 fixture：用 `app.dependency_overrides[get_current_user] = lambda: fake_user` 注入假用户
- [ ] 1554. 在 fixture 末尾 `yield` 后清除 `app.dependency_overrides.clear()`
- [ ] 1555. 写 1 个测试用它：不带头调 `/api/v1/todos` 应 200
- [ ] 1556. 运行该测试通过
- [ ] 1557. 再确认不覆盖时同一请求是 401（安全没被破坏）
- [ ] 1558. 写下 1 句：依赖注入在测试里可替换，生产不受影响
- [ ] 1559. 把代码贴进 `notes/q04.md` 草稿
- [ ] 1560. 保存

#### 节 196　Pydantic 自定义校验（20–25 分钟）

- [ ] 1561. 用 `/docs` 或 httpx 发 `POST /api/v1/users`，body 为 `{"username": "a", "password": "123"}` 的错类型（如 username 为数字）
- [ ] 1562. 看 422 响应 JSON 里 `detail` 的结构（loc/msg/type）
- [ ] 1563. 记下 3 个字段名
- [ ] 1564. 在 `UserCreate` 里加 `@field_validator("password")`（`from pydantic import field_validator`）
- [ ] 1565. 校验密码长度 ≥ 6，不满足 `raise ValueError("密码至少 6 位")`
- [ ] 1566. 重启，发短密码看 422 里的 msg
- [ ] 1567. 发正常密码看 201
- [ ] 1568. 把两个响应存 `study/成果/W16_7-20.txt`

#### 节 197　同步与异步端点阻塞实验（20–25 分钟）

- [ ] 1569. 在 `lab\` 新建一个独立小应用 `lab\async_demo.py`，写 `app = FastAPI()`
- [ ] 1570. 写 `@app.get("/block")` 的 `async def block(): time.sleep(2); return {"ok": True}`
- [ ] 1571. 写 `@app.get("/nonblock")` 的普通 `def nonblock(): time.sleep(2); return {"ok": True}`
- [ ] 1572. 启动在 8010 端口
- [ ] 1573. 开两个 PowerShell，同时 `curl.exe http://127.0.0.1:8010/block`，观察：两个请求总耗时约 4 秒（被阻塞）
- [ ] 1574. 再同时发两次 `/nonblock`，观察：总耗时约 2 秒（FastAPI 把它丢线程池）
- [ ] 1575. 写下结论：async def 里不能放阻塞调用
- [ ] 1576. 把两组耗时存 `study/成果/W16_7-21.txt`

#### 节 198　四题连讲（20 分钟）

- [ ] 1577. 打开录音，按 Q01、Q02、Q03、Q04 顺序
- [ ] 1578. 每题 30 秒，四题共 2 分钟
- [ ] 1579. 不看稿，忘了就跳，不卡壳
- [ ] 1580. 回听总时长
- [ ] 1581. 标记卡壳的题号（最多 2 个）
- [ ] 1582. 把卡壳题再录一遍单题
- [ ] 1583. 录音存 `study/成果/W16_7-22.txt`
- [ ] 1584. 更新 `notes/README.md` 四题清单全在

#### 节 199　5 月复盘（20 分钟）

- [ ] 1585. 写「有效」2 条（4 道题哪道你最有把握）
- [ ] 1586. 写「无效」1 条
- [ ] 1587. 写「6 月改」1 条
- [ ] 1588. 存 `notes/W16-review.md`
- [ ] 1589. 检查 4 个 `notes/q0X.md` 都齐（q01–q04）
- [ ] 1590. 运行 `pytest -q` 确认全绿
- [ ] 1591. `git add` 并 `git commit -m "backend: 第20周 面试题Q04与5月复盘"`
- [ ] 1592. 更新 `notes/问题表.md` 顶部「第 11 章完成日期」

#### 节 200　缓冲与查漏（20 分钟）

- [ ] 1593. 打开 `notes/问题表.md` 看 5 月遗留
- [ ] 1594. 挑 1 条未解决的重现并修/解释
- [ ] 1595. 翻 `notes/q0X.md` 看有没有「待搞清」未补的
- [ ] 1596. 挑 1 条补查并写上结论
- [ ] 1597. 检查 `study/成果/` 5 月每周至少 1 个证据
- [ ] 1598. 列出 6 月要做的事（部署 + 口述稿）
- [ ] 1599. 在 `notes/W16-review.md` 补一句 6 月目标
- [ ] 1600. 保存

## 第12章　6 月：部署、口述稿与结业（第 21–24 周 · 节 201–224 · 24 节 / 192 款）

### 第 21 周（05-24 – 05-29）部署准备

#### 节 201　定部署目标（20 分钟）

- [ ] 1601. 查自己有什么：有没有云服务器 / 能不能开 WSL2 / 本机能否 24 小时开
- [ ] 1602. 三选一写进 README：A 云主机 Docker+nginx；B WSL2 里 docker compose；C 本机 compose + 仅演示
- [ ] 1603. 在 `notes\deploy.md` 记下选择与原因
- [ ] 1604. 列出目标环境已装好的软件（`docker --version`、`nginx -v` 或 `wsl --status`）
- [ ] 1605. 把选择写进 `README.md` 的「部署」一节标题下
- [ ] 1606. 若一条都不满足：把「买/借服务器」或「装 WSL2」写进 6 月问题表
- [ ] 1607. 把检查结果贴进 `study/成果/W17_8-1.txt`
- [ ] 1608. 保存

#### 节 202　nginx 反向代理（20–25 分钟）

- [ ] 1609. 在 `backend-plan\deploy\` 新建 `nginx.conf`
- [ ] 1610. 写 `server { listen 80; location / { proxy_pass http://api:8000; proxy_set_header Host $host; } }`
- [ ] 1611. 在 `docker-compose.yml` 加第 4 个服务 `nginx`（`image: nginx:alpine`），挂载 `./deploy/nginx.conf:/etc/nginx/conf.d/default.conf:ro`，端口 `80:80`
- [ ] 1612. `api` 可保留 8000 端口供调试
- [ ] 1613. 运行 `docker compose up -d`，等 healthy
- [ ] 1614. 浏览器打开 `http://127.0.0.1/docs`（80 端口），能打开即通
- [ ] 1615. 若 502：看 `docker compose logs nginx --tail 20` 和 api 是否在跑
- [ ] 1616. 把成功截图存 `study/成果/W17_8-2.png`

#### 节 203　生产配置与密钥（20 分钟）

- [ ] 1617. 新建 `.env.production`，写一个新的 `SECRET_KEY`（≥32 位随机串）
- [ ] 1618. 确认 `.gitignore` 含 `.env.production`
- [ ] 1619. 在 compose 的 `api` 环境里读 `env_file: .env.production`
- [ ] 1620. 把 MySQL 密码从 `rootpass` 换成较强密码（或新建普通用户 `appuser`）
- [ ] 1621. `docker compose down` 再 `up -d`（若改了 MySQL 密码需改库账号，简单做法是新建用户）
- [ ] 1622. 在 `/docs` 重新注册/登录一次，确认正常
- [ ] 1623. 把换了什么（不含密钥值）写进 `notes\deploy.md`
- [ ] 1624. 保存

#### 节 204　重启策略与健康检查（20 分钟）

- [ ] 1625. 在 `docker-compose.yml` 给 `api` 加 `restart: unless-stopped`
- [ ] 1626. `db`、`redis`、`nginx` 也各加 `restart: unless-stopped`
- [ ] 1627. 给 `api` 加 healthcheck：slim 镜像没 curl，用 `python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/')"`
- [ ] 1628. `docker compose up -d`
- [ ] 1629. 运行 `docker compose ps` 看到 api 变 healthy
- [ ] 1630. 运行 `docker restart <api容器名>`，等 10 秒再 `ps` 看自动恢复
- [ ] 1631. 把 `ps` 输出贴进 `study/成果/W17_8-4.txt`
- [ ] 1632. 保存

#### 节 205　备份与恢复演练（20–25 分钟）

- [ ] 1633. 运行 `docker ps` 找到 db 容器名，执行 `docker exec <db容器> mysqldump -uroot -p密码 appdb > backup.sql`
- [ ] 1634. 确认 `backup.sql` 生成且非空（或落盘在容器内后用 `docker cp` 拷出）
- [ ] 1635. 在 `/docs` 记下当前 todos 条数，删掉 1 条
- [ ] 1636. 恢复：`Get-Content backup.sql -Raw | docker exec -i <db容器> mysql -uroot -p密码 appdb`
- [ ] 1637. 再查条数，确认回到备份时状态
- [ ] 1638. 把备份/恢复两条命令写进 README「运维」一节
- [ ] 1639. 把前后条数记录存 `study/成果/W17_8-5.txt`
- [ ] 1640. 保存

#### 节 206　第 21 周笔记与提交（20 分钟）

- [ ] 1641. 新建 `notes/W17-deploy.md`
- [ ] 1642. 要点：反向代理作用、生产密钥、restart/healthcheck、备份恢复
- [ ] 1643. 可执行片段：贴 nginx location 3 行
- [ ] 1644. 错误与修正：写 1 条本周真实错误
- [ ] 1645. 待搞清：至少 1 条
- [ ] 1646. 确认 `.env.production` 没进 `git status`
- [ ] 1647. `git add` 并 `git commit -m "backend: 第21周 部署准备(nginx/密钥/健康检查/备份)"`
- [ ] 1648. `git log --oneline -1` 确认

### 第 22 周（05-31 – 06-05）真的部署一遍

#### 节 207　照 README 部署（25 分钟）

- [ ] 1649. 选目标环境（节201 定好的那台），确保有 docker 与 compose
- [ ] 1650. 把代码拿过去：`git clone` 或 `scp`/复制 zip
- [ ] 1651. 建 `.env.production`，填生产密钥与库密码
- [ ] 1652. 照 README 部署一节逐条执行：`docker compose up -d --build`
- [ ] 1653. 等健康检查通过
- [ ] 1654. 从另一台设备/浏览器打开 `http://<目标地址>/docs`
- [ ] 1655. 在 `/docs` 注册、登录、建一条待办，确认可用
- [ ] 1656. 把访问成功截图存 `study/成果/W18_8-7.png`

#### 节 208　部署证据归档（20 分钟）

- [ ] 1657. 截一张浏览器打开 `/docs` 的图（地址栏要能看到目标地址）
- [ ] 1658. 截一张目标机上 `docker compose ps` 的图
- [ ] 1659. 复制一份部署日志：`docker compose logs --tail 50 > study/成果/W18_部署日志.txt`
- [ ] 1660. 把三份文件放进 `study/成果/`
- [ ] 1661. 在 `notes\deploy.md` 写「部署日期 + 目标地址 + 版本 commit」
- [ ] 1662. 把 commit 号与部署地址记进 README 顶部
- [ ] 1663. 检查截图里没有泄露密钥
- [ ] 1664. 保存

#### 节 209　运维手册 5 条命令（20 分钟）

- [ ] 1665. 在 README 写 `## 运维` 标题
- [ ] 1666. 第 1 条：启动 `docker compose up -d`
- [ ] 1667. 第 2 条：停止 `docker compose down`
- [ ] 1668. 第 3 条：看日志 `docker compose logs -f api`
- [ ] 1669. 第 4 条：备份（贴 节205 的 mysqldump 命令）
- [ ] 1670. 第 5 条：回滚 `git checkout <上一个 commit> && docker compose up -d --build`
- [ ] 1671. 每条命令后写 1 句「什么时候用」
- [ ] 1672. 把 5 条贴进 `study/成果/W18_8-9.md`

#### 节 210　模拟数据库故障（20–25 分钟）

- [ ] 1673. 在目标机运行 `docker compose stop db`
- [ ] 1674. 打开 `/docs` 调 GET `/api/v1/todos/1`（缓存里有的和没有的各试一次）
- [ ] 1675. 看接口返回：应是 503 或统一错误结构，不是裸露堆栈
- [ ] 1676. 记下实际响应码和耗时（是否超时很慢）
- [ ] 1677. 运行 `docker compose start db`，等 healthy
- [ ] 1678. 再调接口确认恢复 200
- [ ] 1679. 把现象 3 条写进 `notes\deploy.md`
- [ ] 1680. 结果存 `study/成果/W18_8-10.txt`

#### 节 211　改最便宜的一条（20–25 分钟）

- [ ] 1681. 列 3 条可改进点（如错误信息、超时设置、日志、README 小错）
- [ ] 1682. 按改动代价排序，标出最便宜的 1 条
- [ ] 1683. 动手改它（只改 1 处）
- [ ] 1684. 本地运行 `pytest -q` 确认全绿
- [ ] 1685. 重新部署一次：`docker compose up -d --build`
- [ ] 1686. 验证改的那处生效
- [ ] 1687. 把 3 条改进点与选了哪条写进笔记
- [ ] 1688. 保存

#### 节 212　第 22 周笔记与提交（20 分钟）

- [ ] 1689. 新建 `notes/W18-ops.md`
- [ ] 1690. 要点：部署流程、证据、5 条运维命令、故障表现
- [ ] 1691. 可执行片段：贴回滚命令
- [ ] 1692. 错误与修正：写 1 条本周真实问题
- [ ] 1693. 待搞清：至少 1 条
- [ ] 1694. 确认 `pytest -q` 全绿
- [ ] 1695. `git add` 并 `git commit -m "backend: 第22周 部署上线与运维手册"`
- [ ] 1696. `git log --oneline -1` 确认

### 第 23 周（06-07 – 06-12）3 分钟口述稿

#### 节 213　口述稿 v1（20–25 分钟）

- [ ] 1697. 新建 `notes/oral.md`，标题 `# 3 分钟项目口述稿`
- [ ] 1698. 写「一、背景与目标（30 秒）」：2–3 句（做什么系统、解决什么）
- [ ] 1699. 写「二、架构与数据流（90 秒）」：客户端 → nginx → FastAPI 路由 → 依赖（认证/DB/缓存）→ service → MySQL/Redis
- [ ] 1700. 每句话后面标代码位置（如 `app/routers/todos.py:get_todo`）
- [ ] 1701. 写「三、难点与解法（60 秒）」：挑 2 个（如缓存一致性、JWT 黑名单/事务）
- [ ] 1702. 数总字数，控制在 500–650 字
- [ ] 1703. 把稿存 `study/成果/W19_8-13.md`
- [ ] 1704. 保存

#### 节 214　录 v1 并回听（20 分钟）

- [ ] 1705. 开手机录音，计时
- [ ] 1706. 照稿讲一遍，记下实际时长
- [ ] 1707. 回听，记 3 处「说不清/卡壳/超时」的位置
- [ ] 1708. 把 3 条写进 `notes/oral.md` 底部「改进记录」
- [ ] 1709. 超出 3 分钟：标出哪段可以删
- [ ] 1710. 没到 2 分半：标出哪段要补例子
- [ ] 1711. 把 3 条改进记录写清楚
- [ ] 1712. 保存

#### 节 215　改稿 v2 并重录（20 分钟）

- [ ] 1713. 按 节214 的 3 条逐条改 `oral.md`
- [ ] 1714. 每条改完在「改进记录」里打勾
- [ ] 1715. 重录一遍并计时
- [ ] 1716. 回听确认 3 处都改到了
- [ ] 1717. 若仍超 3 分钟：删修饰词，保留数字和代码位置
- [ ] 1718. 把 v2 录音时长记下
- [ ] 1719. 录音/改稿存 `study/成果/W19_8-15.txt`
- [ ] 1720. 保存

#### 节 216　自问答「为什么这样设计」（20 分钟）

- [ ] 1721. 选 1 个设计点：如「缓存只缓存单条 todo，为什么不缓存列表」
- [ ] 1722. 写 4 句回答：列表变化频繁、失效难；单条失效简单（写后删 key）；60 秒过期兜底；Redis 挂了可降级
- [ ] 1723. 再准备 1 个备选问答：「为什么用 JWT 还要黑名单」
- [ ] 1724. 每个回答控制在 4 句
- [ ] 1725. 把两段写进 `notes/oral.md` 的「附录问答」
- [ ] 1726. 检查每句能指到代码
- [ ] 1727. 保存
- [ ] 1728. 继续

#### 节 217　再录一遍（20 分钟）

- [ ] 1729. 不看稿录音，计时
- [ ] 1730. 目标 ≤ 3 分钟、≥ 2 分 30 秒
- [ ] 1731. 回听：语速、卡壳次数
- [ ] 1732. 记下不超过 1 处问题
- [ ] 1733. 若有问题再录一版
- [ ] 1734. 确认版本为最终版
- [ ] 1735. 把最终版文件重命名 `oral_final.m4a`（或文字）
- [ ] 1736. 存 `study/成果/`

#### 节 218　口述稿归档与提交（20 分钟）

- [ ] 1737. 检查 `notes/oral.md` 完整（v2 稿 + 改进记录 + 附录问答）
- [ ] 1738. 在 `notes/README.md` 加「口述稿」链接
- [ ] 1739. 把最终录音/文字路径写进 README 顶部
- [ ] 1740. 写周复盘 3 句进 `notes/W19-review.md`
- [ ] 1741. 确认 `pytest -q` 全绿
- [ ] 1742. `git add` 并 `git commit -m "backend: 第23周 3分钟口述稿"`
- [ ] 1743. `git log --oneline -1` 确认
- [ ] 1744. 更新 `notes/问题表.md` 顶部「第 12 章周 23 完成」

### 第 24 周（06-14 – 06-19）结业验收

#### 节 219　验收清单逐条打勾（20–25 分钟）

- [ ] 1745. 写验收清单表头：项目 / 判据 / 证据路径 / 是否通过
- [ ] 1746. 第 1 项：干净环境按 README 能启动（证据：节207 截图）
- [ ] 1747. 第 2 项：`pytest -q` ≥ 8 个用例全绿（证据：输出）
- [ ] 1748. 第 3 项：部署地址 `/docs` 可访问（证据：截图）
- [ ] 1749. 第 4 项：README 八节完整（证据：文件）
- [ ] 1750. 第 5 项：口述稿 ≤ 3 分钟（证据：oral_final）
- [ ] 1751. 第 6 项：有复盘/结业报告（下面 节220）
- [ ] 1752. 把表存 `study/成果/W20_8-19.md`

#### 节 220　结业报告一页（20–25 分钟）

- [ ] 1753. 新建 `study\成果\后端结业报告.md`
- [ ] 1754. 写「目标」：2 句（做出可投递后端作品）
- [ ] 1755. 写「结果」：项目名、接口数、测试数、覆盖率、部署地址
- [ ] 1756. 写「数字」：表 3 行（用例数 / 覆盖率 / 一次冷启动耗时）
- [ ] 1757. 写「3 个坑」：每坑 1 句现象 + 1 句解法
- [ ] 1758. 写「下一步」：2 条（如继续加功能/学新框架）
- [ ] 1759. 控制在一页（约 300–500 字）
- [ ] 1760. 保存

#### 节 221　简历项目描述（20 分钟）

- [ ] 1761. 新建 `study\成果\简历项目描述.md`
- [ ] 1762. 第 1 句：项目是什么 + 技术栈（FastAPI、MySQL、Redis、Docker、nginx、pytest）
- [ ] 1763. 第 2 句：做了什么核心功能（注册登录 JWT+黑名单、待办 CRUD、缓存、限流）
- [ ] 1764. 第 3 句：亮点数字（测试数、覆盖率、缓存命中率、P95）
- [ ] 1765. 第 4 句：难点 1 条（如缓存一致性与降级）
- [ ] 1766. 控制在 3 行以内
- [ ] 1767. 检查不夸大（每个数字有证据）
- [ ] 1768. 保存

#### 节 222　旧交付物对照表（20 分钟）

- [ ] 1769. 新建 `study\成果\旧交付物对照.md`
- [ ] 1770. 行 1 手写装饰器：主动放弃（注明原因）
- [ ] 1771. 行 2 异步并发示例：第 18 周面试题 Q02 覆盖
- [ ] 1772. 行 3 深浅拷贝笔记：主动放弃
- [ ] 1773. 行 4 注册登录 SQL 逻辑：第 7 章 + 第 11 周覆盖，附证据路径
- [ ] 1774. 行 5 项目 A/B：只做作品一 + 第 10 章打磨，放弃项目 B
- [ ] 1775. 行 6–8 README / 部署 / 口述稿：分别标对应节与证据路径
- [ ] 1776. 保存

#### 节 223　总复盘三问（20 分钟）

- [ ] 1777. 写「有效」：整个 1–6 月哪 2 件事最值（附证据）
- [ ] 1778. 写「无效」：哪 2 件事花了时间没产出
- [ ] 1779. 写「下阶段」：7 月起做什么（找工作投递 / 补第二个项目 / 学新东西三选一）
- [ ] 1780. 每问写 1–2 句结论
- [ ] 1781. 存 `notes/W20-review.md`
- [ ] 1782. 核对没有把「看过」当成成果写
- [ ] 1783. 保存
- [ ] 1784. 继续到最后提交

#### 节 224　最终提交与收尾（20 分钟）

- [ ] 1785. 运行 `pytest -q` 确认全绿
- [ ] 1786. 在仓库根运行 `git status` 看未提交文件
- [ ] 1787. 确认没有 `.env`、密钥、大文件被列入
- [ ] 1788. 运行 `git add backend-plan notes study`
- [ ] 1789. 运行 `git commit -m "backend: 结业（作品一+部署+口述稿+结业报告）"`
- [ ] 1790. 运行 `git log --oneline -5` 确认
- [ ] 1791. 在 `notes/问题表.md` 顶部写「第3编完成 2027-06-19；06-21–06-30 为缓冲」
- [ ] 1792. 检查 `study/成果/` 里有：结业报告、简历描述、旧交付物对照、部署截图、测试截图、口述稿文件

---

## 附录A　节款统计（连续编号核对表）

| 编 | 章 | 节 | 款 | 节数 | 款数 |
|---|---|---|---|---|---|
| 第1编　Python 基础 | 第1–4章 | 节1–48 | 款1–384 | 48 | 384 |
| 第2编　寒假冲刺 | 第5–8章 | 节49–128 | 款385–1024 | 80 | 640 |
| 第3编　学期推进 | 第9–12章 | 节129–224 | 款1025–1792 | 96 | 768 |
| **合计** | **12 章** | **224 节** | **1792 款** | **224** | **1792** |

**编号规则**：编、章、节、款四层全部用阿拉伯数字，且全计划连续、不重置；**款号 = (节号 − 1) × 8 + 第几款（1–8）**，每节恒为 8 款。

## 附录B　旧编号 → 新编号对照表

| 原编号 | 新编号 | 主题 |
|---|---|---|
| （新增，无旧编号） | 第1编 第1–4章 · 节1–48 · 款1–384 | Python 基础（4 章 × 12 节） |
| 原第一编 第1章 · 节1-1–1-20 | 第2编 第5章 · 节49–68 · 款385–544 | 环境与 FastAPI 起步 |
| 原第一编 第2章 · 节2-1–2-20 | 第2编 第6章 · 节69–88 · 款545–704 | MySQL 与 SQLAlchemy |
| 原第一编 第3章 · 节3-1–3-20 | 第2编 第7章 · 节89–108 · 款705–864 | 注册登录、JWT 与 Redis |
| 原第一编 第4章 · 节4-1–4-20 | 第2编 第8章 · 节109–128 · 款865–1024 | 测试、Docker 与交付 |
| 原第二编 第5章 · 节5-1–5-24 | 第3编 第9章 · 节129–152 · 款1025–1216 | 3 月：socket / REST / JWT 原理 / 中间件 |
| 原第二编 第6章 · 节6-1–6-24 | 第3编 第10章 · 节153–176 · 款1217–1408 | 4 月：Alembic / 清理 / 性能 / 测试加固 |
| 原第二编 第7章 · 节7-1–7-24 | 第3编 第11章 · 节177–200 · 款1409–1600 | 5 月：面试题 4 题 |
| 原第二编 第8章 · 节8-1–8-24 | 第3编 第12章 · 节201–224 · 款1601–1792 | 6 月：部署 / 口述稿 / 结业 |

**换算公式**：原「第 c 章 节 c-n」→ 新节号 = BASE[c] + (n − 1)，BASE = {1: 49, 2: 69, 3: 89, 4: 109, 5: 129, 6: 153, 7: 177, 8: 201}；原款 a–h → 新第 1–8 款。
**周次**：第1编 = 第 1–4 周；第2编 = 第 5–8 周；第3编 = 第 9–24 周。**天次**：第1编 = 第 1–24 天；第2编 = 第 25–44 天（原第2编 Day01 即第 25 天，证据文件名如 `Day25_49.txt`）。旧名 `Day01_1-1.txt` → 新名 `Day25_49.txt`。

## 附录C　旧交付物对照（已按新编号）

| 旧交付物 | 新计划对应 | 状态 |
|---|---|---|
| 一 手写装饰器 | 节45（装饰器初识）+ 第 17 周题 1 顺带理解闭包 | 交付物放弃，只保留初识 |
| 二 异步并发示例 | 第 18 周 题 2（线程 / 进程 / 协程对比实验） | 以「面试题 + 验证代码」覆盖 |
| 三 深浅拷贝比较笔记 | 无 | 主动放弃 |
| 四 注册登录 SQL 逻辑 | 第 7 章（节 89–108）+ 第 11 周（节 141–146 手写 JWT） | 保留并强化 |
| 五 项目 A、B | 只做作品一（第2编 节 49–128）+ 第 10 章打磨 | 砍掉项目 B |
| 六 README | 节 121–122 + 第 12 章部署复核（节 207 起） | 保留 |
| 七 部署记录 | 第 21–22 周（节 201–212） | 保留 |
| 八 口述稿 | 第 23 周（节 213–218） | 保留 |

**免修记录**（跳过哪几节、为什么）：

| 节号 | 原因 | 日期 |
|---|---|---|
|  |  |  |

**结业验收日**：2027-06-30（06-21–06-30 为缓冲 10 天：只补前面跳过的节和结业缺口，不开新内容；未完成项写进《后端结业报告》的「下一步」）

---

