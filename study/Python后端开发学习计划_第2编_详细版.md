# Python 后端开发学习计划 · 第2编 寒假冲刺（详细版）

> 配套总计划：`Python后端开发学习计划_重启版.md` 的**第2编**；章 5–8、节 49–128、款 385–1024，节号款号日期完全一致。
> 本文件比总计划详细：每节给「本节目标 → 逐款操作（做什么 / 看到什么算过）→ 易错点」，代码和命令可直接照抄。
> 节奏：一**款** 2–3 分钟只做一件事；一**节** 8 款 ≈ 20–25 分钟；一**天** 4 节 ≈ 90 分钟；一共 4 章 / 20 天 / 80 节 / 640 款（第 25–44 天，节 49–128，款 385–1024）。

## 开工前一次性准备

**1. 会用的路径与命令**

| 项 | 值 |
|---|---|
| 仓库根 | `D:\Windows\TaiwanElection` |
| 项目目录 | `D:\Windows\TaiwanElection\backend-plan` |
| 系统 Python | `C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe` |
| 虚拟环境 | `backend-plan\.venv` |
| 笔记目录 | `backend-plan\notes\` |
| 证据目录 | `D:\Windows\TaiwanElection\study\成果\` |

**2. 每次新开 PowerShell 先设两行**（后面的命令都依赖它们）：

```powershell
$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"
cd D:\Windows\TaiwanElection\backend-plan
```

**3. 需要准备的外部软件**

| 软件 | 什么时候要 | 说明 |
|---|---|---|
| Docker Desktop | 第 31 天（02-02）起 | 用来起 MySQL 8 与 Redis 7。装不上就先在问题表记「Docker 不可用」，第 6–7 章暂用 SQLite 替代，但第 8 章 Docker 化前必须装上 |
| 编辑器 | 全程 | VS Code / PyCharm / 记事本任选，能高亮 Python 即可 |
| Git | 全程 | 仓库已有 git；`git --version` 能出版本即可 |

**4. 不会用虚拟环境激活时**：PowerShell 可能提示「无法加载文件，因为在此系统上禁止运行脚本」，可以只在当前窗口临时放开：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

或者干脆不激活，所有命令改用 `.\.venv\Scripts\python.exe` 代替 `python`。**激活不是必须的，能跑就行。**

**5. 最终项目目录长这样**（做完第 8 章时）：

```text
backend-plan/
├─ app/
│  ├─ __init__.py
│  ├─ main.py              # 入口：FastAPI() + include_router
│  ├─ db.py                # engine / SessionLocal / Base / get_db
│  ├─ core/
│  │  ├─ config.py         # Settings（读 .env）
│  │  ├─ security.py       # 哈希 + JWT
│  │  ├─ deps.py           # get_current_user
│  │  └─ cache.py          # Redis 封装（带降级）
│  ├─ models/              # user.py todo.py
│  ├─ schemas/             # user.py todo.py
│  ├─ services/            # todo_service.py
│  └─ routers/             # users.py auth.py todos.py
├─ sql/                    # 练手 SQL 与临时脚本
├─ tests/                  # pytest：conftest.py test_auth.py test_todos.py
├─ deploy/                 # nginx.conf（第 8 章）
├─ notes/                  # W1–W4 笔记 + 问题表.md
├─ .env / .env.example
├─ .gitignore
├─ requirements.txt
├─ Dockerfile
├─ docker-compose.yml
└─ README.md
```

## 第2编使用说明（贴着总计划）

- 每节先读「本节目标」一句，再从款 1 逐款做到款 8；每款做完就把 `[ ]` 改成 `[x]`。
- 任务里写了「看到…」的，要真的看到才算过；看不到就停在那一款，把现象记进 `notes/问题表.md`，**15 分钟上限**。
- 每天 4 节；落下不补课，顺延。春节 02-05 除夕、02-06 初一：没空就把这几节挪到 02-22 缓冲日；第 7 章整周没空就整章顺延一周。
- 第 25 天、节49 是免修测试：已经会的节可以标「免修」跳到后面（最多跳 8 节）。

---

# 第2编 寒假冲刺总览（01-25 – 02-19，第 5–8 章 / 20 天 / 节 49–128 / 款 385–1024）

| 章 | 周 | 日期 | 节的编号（连续） | 款号（连续） | 主题 | 章末产出 |
|---|---|---|---|---|---|---|
| 第5章 | 第 5 周 | 01-25 – 01-29 | 节49–68 | 款385–544 | 环境与 FastAPI 起步 | 内存版待办 CRUD、项目骨架、首次 git 提交 |
| 第6章 | 第 6 周 | 02-01 – 02-05 | 节69–88 | 款545–704 | MySQL 与 SQLAlchemy | FastAPI 接上 MySQL，数据可持久化，会看 EXPLAIN |
| 第7章 | 第 7 周 | 02-08 – 02-12 | 节89–108 | 款705–864 | 注册登录、JWT 与 Redis | 注册/登录/鉴权/缓存/限流/黑名单全链路 |
| 第8章 | 第 8 周 | 02-15 – 02-19 | 节109–128 | 款865–1024 | 测试、Docker 与交付 | pytest ≥8 绿、Docker 三服务一键起、README 八节 |

---

# 第5章　环境与 FastAPI 起步（第 5 周 · 节 49–68 · 01-25 – 01-29 · 20 节 / 160 款）

## 第 25 天（01-25）免修测试、环境、第一个接口

#### 节 49　免修测试（20–25 分钟）

**本节目标**：用三道小题摸清自己现在的底，决定后面哪些节能标「免修」。

**逐款**

- [ ] **385.** 在 `study\成果\` 下新建 `Day25_49.txt`，第一行写 `免修测试 2027-01-25`；再在 `backend-plan\notes\` 建 `问题表.md`，贴上总计划里的表头（节-款｜症状｜命令｜报错前 3 行｜试过什么｜状态）
- [ ] **386.** 闭卷写第 1 小题：`open()` 读一个不存在的文件，用 `try/except FileNotFoundError` 捕获并打印「文件不存在」。写完把代码存进 Day25_49.txt 的「第 1 题」下面
- [ ] **387.** 看着 b 的代码自查：`open` 的 `encoding="utf-8"` 有没有写？异常类型是不是 `FileNotFoundError`？在题旁标「会」或「不会」
- [ ] **388.** 闭卷写第 2 小题：一个 `class Dog`，两个属性（`name`、`age`）和一个方法 `bark()` 返回 `"wang"`；带 `__init__`。代码存进文件「第 2 题」
- [ ] **389.** 自查第 2 题：`__init__` 里 `self.name = name` 有没有写全？标「会」或「不会」
- [ ] **390.** 闭卷写第 3 小题：一句 `CREATE TABLE notes (id ..., title ..., done ...)` 加一句 `SELECT * FROM notes WHERE done = 0;`。存进「第 3 题」
- [ ] **391.** 自查第 3 题：主键、非空、默认值三个约束有没有？标「会」或「不会」
- [ ] **392.** 把三题的「会 / 不会」汇总成 3 行贴到文件最下面，并看一遍：哪一块标了「不会」，后面学到对应章时就不许标免修

**易错点**

- 这张表不是考试，别查资料、别翻旧代码，不会就写「不会」，目的就是摸清底。
- 免修不是跳过不学，是把省下的时间拿去清问题表；最多跳 8 节。

#### 节 50　建目录与虚拟环境（25 分钟）

**本节目标**：把 `backend-plan` 目录和独立 Python 环境建好，装好 FastAPI 和 uvicorn。

**逐款**

- [ ] **393.** 打开 PowerShell，运行 `cd D:\Windows\TaiwanElection`，再运行 `ls` 看当前目录对不对
- [ ] **394.** 运行 `New-Item -ItemType Directory backend-plan`，再 `cd backend-plan`；若目录已存在会提示，直接 cd 进去即可
- [ ] **395.** 运行 `$py = "C:\Users\Windows\AppData\Local\Programs\Python\Python313\python.exe"`，再运行 `& $py --version`，**看到 `Python 3.13.13`**（3.11+ 都可）
- [ ] **396.** 运行 `& $py -m venv .venv`，等 10–30 秒回到提示符，**看到**目录里多出 `.venv`（`ls` 可见）
- [ ] **397.** 运行 `.\.venv\Scripts\Activate.ps1`，**看到行首出现 `(.venv)`**。若报执行策略错误，先跑 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 再试；仍不行就跳过激活，后面的 `python` 全改成 `.\.venv\Scripts\python.exe`
- [ ] **398.** 运行 `python -m pip install fastapi`，等出现 `Successfully installed`（或 `Requirement already satisfied`）
- [ ] **399.** 运行 `python -m pip install "uvicorn[standard]"`，等安装完成
- [ ] **400.** 运行 `python -m pip freeze > requirements.txt`，再运行 `Get-Content requirements.txt`，**看到**里面至少有 `fastapi==...` 和 `uvicorn==...` 两行

**易错点**

- 别用 PATH 里默认的 `python` / `py`（本机那是别的环境，可能没装库）；一直用绝对路径 `$py` 或激活后的 `.venv`。
- 安装慢就多等，别中途 `Ctrl+C` 把 pip 弄坏。

#### 节 51　最小 FastAPI 应用（25 分钟）

**本节目标**：写出第一个接口，让它在 8000 端口跑起来，并在浏览器看到 JSON 和 `/docs`。

**逐款**

- [ ] **401.** 在 `backend-plan` 下运行 `New-Item -ItemType Directory app`，再运行 `New-Item app\__init__.py`（生成空文件，让 `app` 成为包）
- [ ] **402.** 新建 `app\main.py`，写下**完整 7 行**：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "hello"}
```

- [ ] **403.** 确认 b 里 `from fastapi import FastAPI` 顶格、`app = FastAPI()` 顶格、`@app.get("/")` 顶格、`def root():` 顶格（Python 缩进是语法）
- [ ] **404.** 在 `backend-plan` 目录运行 `uvicorn app.main:app --reload`，等日志里**看到 `Application startup complete.`**
- [ ] **405.** 不要关 uvicorn 窗口，浏览器打开 `http://127.0.0.1:8000/`，**看到**页面显示 `{"message":"hello"}`
- [ ] **406.** 浏览器打开 `http://127.0.0.1:8000/docs`，**看到** Swagger 风格接口文档页，里面有 `GET /`
- [ ] **407.** 把 `/docs` 页面截一张图存成 `study\成果\Day25_51.png`
- [ ] **408.** 回 uvicorn 窗口，**看到**有一行类似 `127.0.0.1:xxxxx - "GET / HTTP/1.1" 200 OK` 的访问日志

**易错点**

- `uvicorn app.main:app --reload` 里的冒号不能写错：左边是「模块路径 `app.main`」，右边是「变量名 `app`」。
- 改完代码保存后，`--reload` 会自动重启；终端出现 `Reloading...` 就说明生效了。
- 看到 `Windows error 10013` / `address already in use`：8000 端口被占，关掉占用窗口或改用 `--port 8001`。

#### 节 52　用命令行调接口、看日志（20 分钟）

**本节目标**：不只会在浏览器点，还会用命令行发请求，并读懂 uvicorn 日志。

**逐款**

- [ ] **409.** 保留 uvicorn 窗口不动，另外再开一个 PowerShell 窗口
- [ ] **410.** 在第二个窗口运行 `Invoke-RestMethod http://127.0.0.1:8000/`，**看到**终端输出 `message` 和 `hello`
- [ ] **411.** 回到 uvicorn 窗口，**找到**刚才那条请求日志：`GET / HTTP/1.1" 200`
- [ ] **412.** 在浏览器 `/docs` 页里点开 `GET /` → 点右侧 `Try it out` → 点 `Execute`
- [ ] **413.** 在 Responses 区域**看到** `Code: 200` 和 Response body 里的 `hello`
- [ ] **414.** 把 uvicorn 窗口里的几行请求日志复制，粘到 `study\成果\Day25_52.txt`
- [ ] **415.** 回 uvicorn 窗口按 `Ctrl+C` 停服务（看到 `Shutting down` 之类）；以后每次看日志都这样停，不要直接关窗口
- [ ] **416.** 在 `notes\问题表.md` 顶部写一行 `完成：49 ~ 52（01-25）`，并把今天没解决的卡点补进表里（没有就不写）

**易错点**

- 停服务请按 `Ctrl+C`；直接关闭窗口可能导致下次端口仍被占。
- `/docs` 里执行请求时，如果页面没刷新出接口，先确认保存文件后 uvicorn 已 `Reloading` 成功。

## 第 26 天（01-26）路径参数、查询参数、请求体

#### 节 53　路径参数（20 分钟）

**本节目标**：理解 `/todos/{todo_id}` 这种「路径占位」参数，并看懂类型标注带来的自动校验。

**逐款**

- [ ] **417.** 打开 `app\main.py`，在文件末尾加一行空行，再写装饰器 `@app.get("/todos/{todo_id}")`
- [ ] **418.** 下一行写函数（注意缩进 0 列）：`def get_todo(todo_id: int):` 和函数体 `return {"todo_id": todo_id}`
- [ ] **419.** 保存后浏览器访问 `http://127.0.0.1:8000/todos/1`，**看到** `{"todo_id":1}`
- [ ] **420.** 浏览器访问 `http://127.0.0.1:8000/todos/abc`，**看到** 422 错误 JSON（里面有 `int_parsing` 之类字样）
- [ ] **421.** 打开 `/docs`，找到 `/todos/{todo_id}` 接口，**看到** `todo_id` 参数被标成 `integer` / path
- [ ] **422.** 把 422 返回的 JSON 复制到 `study\成果\Day26_53.txt`，并高亮其中说明「不是整数」的那句
- [ ] **423.** 对比 `/todos/1`（200）与 `/todos/abc`（422）的差别，在笔记里写 1 句：路径参数也会按类型标注校验
- [ ] **424.** 保存文件，确认 uvicorn 窗口没有红色 Traceback

**易错点**

- 函数体必须缩进 4 空格；装饰器下面不能空一行就写 return。
- 类型标注写 `todo_id: int` 而不是 `"int"` 字符串。

#### 节 54　查询参数（20 分钟）

**本节目标**：写 `/todos?skip=0&limit=10&q=买菜` 这种问号后的可选参数，并会用默认值和 `Optional`。

**逐款**

- [ ] **425.** 打开 `app\main.py`，在文件顶部 `from fastapi import FastAPI` 下面加一行 `from typing import Optional`
- [ ] **426.** 在文件末尾新加 `@app.get("/todos")`，函数写 `def list_todos(skip: int = 0, limit: int = 10):`，函数体 `return {"skip": skip, "limit": limit}`
- [ ] **427.** 保存，浏览器访问 `http://127.0.0.1:8000/todos`，**看到** `{"skip":0,"limit":10}`
- [ ] **428.** 浏览器访问 `http://127.0.0.1:8000/todos?skip=2&limit=5`，**看到** `{"skip":2,"limit":5}`
- [ ] **429.** 给函数加第三个参数 `q: str = ""`，返回值改成 `{"skip": skip, "limit": limit, "q": q}`；保存
- [ ] **430.** 把 `q` 的类型改成 `Optional[str] = None`，保存后访问不带 q 的 `/todos`，**看到** `"q":null`
- [ ] **431.** 访问 `http://127.0.0.1:8000/todos?q=买菜`，**看到** 中文参数 `"q":"买菜"` 正常回显（浏览器地址栏中文会自动编码）
- [ ] **432.** 打开 `/docs`，展开 `GET /todos`，**看到** Parameters 里列出 `skip`、`limit`、`q` 三个查询参数

**易错点**

- 带默认值的参数必须放在没有默认值的参数后面，否则会报 `SyntaxError: non-default argument follows default argument`。
- 查询参数是「函数参数」且不在路径里，FastAPI 自动把它当 query 参数。

#### 节 55　Pydantic 请求体（20–25 分钟）

**本节目标**：用 Pydantic 模型接 POST 的 JSON body，并看懂 `/docs` 里的请求体表单。

**逐款**

- [ ] **433.** 在 `app\main.py` 顶部加 `from pydantic import BaseModel`（放在 import 区）
- [ ] **434.** 在 `app = FastAPI()` 下方空行写：

```python
class TodoCreate(BaseModel):
    title: str
    done: bool = False
```

- [ ] **435.** 在文件末尾加 `@app.post("/todos")`，函数写 `def create_todo(payload: TodoCreate):`，函数体先写 `return payload`
- [ ] **436.** 保存，确认 uvicorn 窗口没有报错；`/docs` 里应能看到 `POST /todos`
- [ ] **437.** 打开 `/docs`，点开 `POST /todos` → `Try it out`，Request body 改成 `{"title": "买菜"}`，点 `Execute`
- [ ] **438.** **看到**返回 200，Response body 是 `{"title":"买菜","done":false}`
- [ ] **439.** 把 Request body 的 `title` 改成数字 `123` 再 Execute，**看到** 422（`string_type`）
- [ ] **440.** 把正常 200 的响应体粘进 `study\成果\Day26_55.txt`

**易错点**

- `class TodoCreate(BaseModel):` 后面必须跟缩进的字段，不能写在一行用分号。
- 请求体是 JSON，`/docs` 里会自动给模板；自己用 curl 时要带 `-H "Content-Type: application/json"`。

#### 节 56　状态码与 HTTPException（20–25 分钟）

**本节目标**：会给接口指定 201 状态码，会在资源不存在时抛 404。

**逐款**

- [ ] **441.** 把 `app\main.py` 顶部的 `from fastapi import FastAPI` 改成 `from fastapi import FastAPI, HTTPException`
- [ ] **442.** 把 `@app.post("/todos")` 这一行改成 `@app.post("/todos", status_code=201)`
- [ ] **443.** 保存，确认 uvicorn 自动重载且没有报错
- [ ] **444.** 打开 `get_todo` 函数，把函数体改成下面 3 行：

```python
    if todo_id != 1:
        raise HTTPException(status_code=404, detail="待办不存在")
    return {"todo_id": todo_id}
```

- [ ] **445.** 浏览器访问 `/todos/1` **仍看到** `{"todo_id":1}`（200）；访问 `/todos/2` **看到** `{"detail":"待办不存在"}`
- [ ] **446.** 打开 `/docs` 发一次 `POST /todos`（body 填 `{"title":"测试"}`），**看到** Response Code 变成 201
- [ ] **447.** 看 uvicorn 日志，**确认**对应请求行里状态码是 404 和 201
- [ ] **448.** 在笔记里写 1 句：「404 = 资源不存在，422 = 参数格式不对」

**易错点**

- `HTTPException(status_code=404, detail="...")` 必须 `raise`，不 raise 不会生效。
- `status_code=201` 写在装饰器里，不是写在 `return` 里。

## 第 27 天（01-27）内存版 CRUD 与路由拆分

#### 节 57　内存存储与 create（20–25 分钟）

**本节目标**：用字典当「临时数据库」，实现真正的「新增并返回带 id 的记录」。

**逐款**

- [ ] **449.** 在 `app\main.py` 顶部 import 区加 `from typing import Optional`（若已有就跳过）；在 `app = FastAPI()` 下方加两行：`_TODOS: dict[int, dict] = {}` 和 `_NEXT_ID = 1`
- [ ] **450.** 在 `_NEXT_ID = 1` 下方写辅助函数（4 行，注意 `global`）：

```python
def _new_id() -> int:
    global _NEXT_ID
    n = _NEXT_ID
    _NEXT_ID += 1
    return n
```

- [ ] **451.** 把 `create_todo` 函数体改成 3 行：`todo_id = _new_id()`；`item = payload.model_dump()`；`_TODOS[todo_id] = item`；最后 `return {"id": todo_id, **item}`
- [ ] **452.** 保存，用 `/docs` 发两次 `POST /todos`，title 分别为「买菜」「写代码」
- [ ] **453.** **确认**两次返回里 id 分别是 1 和 2
- [ ] **454.** 在 `create_todo` 的 `return` 前加一行 `print(_TODOS)`，再发一次 POST，**看到**终端打印出两个键的字典
- [ ] **455.** 把两次 POST 的响应 JSON 存进 `study\成果\Day27_57.txt`（`print` 留着，第 8 章清理时再删）
- [ ] **456.** 不重启服务，直接进入下一节（内存数据要保留）

**易错点**

- `_new_id` 里必须写 `global _NEXT_ID`，否则 `_NEXT_ID += 1` 会报 `UnboundLocalError`。
- 接了 POST 之后，`get_todo` 若还在 `if todo_id != 1` 的写法里，下一节就会统一改掉。

#### 节 58　list 与 get（20 分钟）

**本节目标**：让 `GET /todos` 返回全部记录、`GET /todos/{id}` 能查单条，不存在则 404。

**逐款**

- [ ] **457.** 打开 `app\main.py` 的 `list_todos`，把函数体改成：

```python
    items = [{"id": k, **v} for k, v in _TODOS.items()]
    return items[skip: skip + limit]
```

- [ ] **458.** 把 `get_todo` 函数体改成：先 `item = _TODOS.get(todo_id)`；若 `item is None` 就 `raise HTTPException(status_code=404, detail="待办不存在")`；否则 `return {"id": todo_id, **item}`
- [ ] **459.** 浏览器访问 `http://127.0.0.1:8000/todos`，**看到**两条带 id 的记录（「买菜」「写代码」）
- [ ] **460.** 访问 `/todos/1`，**看到** id 为 1 的那条；访问 `/todos/999`，**看到** 404
- [ ] **461.** 访问 `/todos?skip=1&limit=1`，**确认**只返回第二条（id=2）
- [ ] **462.** 在 `list_todos` 里把 `q` 用上：`if q: items = [x for x in items if q in x["title"]]`
- [ ] **463.** 访问 `/todos?q=买菜`，**确认**只返回「买菜」那一条
- [ ] **464.** 把 `/todos` 的完整 JSON 存进 `study\成果\Day27_58.txt`

**易错点**

- 字典的 key 是 int，`{"id": k, **v}` 才能把 id 塞回返回体，别忘。
- 如果修改了函数定义却报 `NameError: name 'Optional' is not defined`，检查 54 第一步有没有 import。

#### 节 59　update 与 delete（20–25 分钟）

**本节目标**：用 PATCH 做部分更新（只改传了的字段），用 DELETE 删记录并返回 204。

**逐款**

- [ ] **465.** 在 `TodoCreate` 下面新加一个模型：

```python
class TodoUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None
```

- [ ] **466.** 在文件末尾加 `@app.patch("/todos/{todo_id}")`，函数写 `def update_todo(todo_id: int, payload: TodoUpdate):`
- [ ] **467.** 函数体先写 `data = payload.model_dump(exclude_unset=True)` 和 `print(data)`，保存后发一次 `PATCH /todos/1`，body 只填 `{"done": true}`，**看到**终端只打印 `{'done': True}`
- [ ] **468.** 在 c 下面补 3 行：`item = _TODOS.get(todo_id)`；`if item is None: raise HTTPException(404, "待办不存在")`；`item.update(data)`；最后 `return {"id": todo_id, **item}`（删掉临时 print）
- [ ] **469.** 用 `/docs` 发 `PATCH /todos/1` body `{"done": true}`，**确认**返回里 `title` 还是「买菜」，`done` 变成 `true`
- [ ] **470.** 在文件顶部把 `from fastapi import FastAPI, HTTPException` 再加 `Response`，然后加：

```python
@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    if todo_id not in _TODOS:
        raise HTTPException(404, "待办不存在")
    del _TODOS[todo_id]
    return Response(status_code=204)
```

- [ ] **471.** 用 `/docs` 发 `DELETE /todos/2`，**看到** 204；再 `GET /todos` **确认**只剩 1 条；再 DELETE 一次 `/todos/2` **看到** 404
- [ ] **472.** 更新 `notes\问题表.md`：把 59 遇到的报错（若有）标成已解决或记原因

**易错点**

- `exclude_unset=True` 只保留「客户端传了的字段」，这是 PATCH 的关键；不写它会把没传的 `title` 覆盖成 `None`。
- 204 不能有响应体，所以 `return Response(status_code=204)`。

#### 节 60　用 APIRouter 拆分（20–25 分钟）

**本节目标**：把待办路由从 `main.py` 挪到 `app\routers\todos.py`，认识「主文件只负责组装」。

**逐款**

- [ ] **473.** 运行 `New-Item -ItemType Directory app\routers`，再新建 `app\routers\__init__.py`（空文件）
- [ ] **474.** 新建 `app\routers\todos.py`，顶部写：

```python
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/todos", tags=["todos"])
```

- [ ] **475.** 把 `main.py` 里的 `TodoCreate`、`TodoUpdate`、`_TODOS`、`_NEXT_ID`、`_new_id` 和四个路由函数整段剪到 `todos.py`（import 保持 c 里的版本）
- [ ] **476.** 把 `todos.py` 里所有 `@app.get` / `@app.post` / `@app.patch` / `@app.delete` 改成 `@router.get` / `@router.post` / …
- [ ] **477.** 把函数装饰器里的路径前缀去掉 `/todos`：`/todos` → `""`（列表接口），`/todos/{todo_id}` → `"/{todo_id}"`；注意 `@router.get("")` 与 `@router.post("")`
- [ ] **478.** 把 `app\main.py` 改回只剩：

```python
from fastapi import FastAPI
from app.routers import todos

app = FastAPI()
app.include_router(todos.router)
```

- [ ] **479.** 重启 uvicorn（保存后自动重载），刷新 `/docs`，**看到**接口都归在 `todos` 分组下；依次测 `GET /todos`、`POST /todos`、`GET /todos/1` 都正常
- [ ] **480.** 在 `notes\W1-fastapi.md` 草稿里写 1 句：「prefix 写前缀，tags 管分组，main 只负责 include_router」

**易错点**

- 拆完后路由路径是 `prefix + 装饰器路径`：`prefix="/todos"` + `get("")` = `/todos`。如果写成 `get("/todos")` 就变成 `/todos/todos`。
- 拆出后 `main.py` 里 `from app.routers import todos` 会导入 `app.routers.todos` 模块，然后 `todos.router` 才是路由对象。

## 第 28 天（01-28）项目骨架与配置

#### 节 61　项目骨架目录（20 分钟）

**本节目标**：把目录结构按将来要长的样子一次性建好，免得后面边写边搬。

**逐款**

- [ ] **481.** 在 `backend-plan` 下运行 `New-Item -ItemType Directory app\core`，再 `New-Item -ItemType Directory app\models, app\schemas, app\services`
- [ ] **482.** 运行 `New-Item app\core\__init__.py, app\models\__init__.py, app\schemas\__init__.py, app\services\__init__.py`（4 个空文件）
- [ ] **483.** 确认 `app\__init__.py` 和 `app\routers\__init__.py` 也已存在（没有就补 `New-Item`）
- [ ] **484.** 新建 `app\core\config.py`（先建空文件占位）
- [ ] **485.** 在 `backend-plan` 运行 `Get-ChildItem -Recurse -File app | Select-Object FullName`，**看到**每个子目录都有 `__init__.py`
- [ ] **486.** 把目录结构（自己整理成树形文字，例如 `app/ ├─ core/ ├─ models/ ...`）贴进 `notes\W1-fastapi.md` 的「概念要点」
- [ ] **487.** 重启 uvicorn（或让 `--reload` 自己重载），访问 `/docs`，**确认**接口还在、没有报错
- [ ] **488.** 如果 uvicorn 因为找不到模块报错，检查命令是不是在 `backend-plan` 目录里跑的

**易错点**

- `__init__.py` 是空文件就行；目录有了它才能被 `import`.
- 新建空目录没影响，但删掉旧文件前先确认 `main.py` 里不再引用。

#### 节 62　配置管理 .env（25 分钟）

**本节目标**：把「会变的配置」（应用名、数据库串、密钥）从代码里挪到 `.env`，并留一份 `.env.example`。

**逐款**

- [ ] **489.** 在已激活 `.venv` 的窗口运行 `python -m pip install pydantic-settings`
- [ ] **490.** 打开 `app\core\config.py`，写：

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    app_name: str = "backend-plan"
    database_url: str = "sqlite:///./dev.db"

settings = Settings()
```

- [ ] **491.** 在 `backend-plan` 根目录新建 `.env`，写两行：`APP_NAME=待办API` 和 `DATABASE_URL=sqlite:///./dev.db`
- [ ] **492.** 新建 `.env.example`，内容与 `.env` 相同但值改成占位：`APP_NAME=待办API`、`DATABASE_URL=sqlite:///./dev.db`
- [ ] **493.** 在 `app\main.py` 顶部加 `from app.core.config import settings`，把 `/` 的返回改成 `{"message": "hello", "app_name": settings.app_name}`
- [ ] **494.** 保存，重启 uvicorn 后访问 `http://127.0.0.1:8000/`，**看到** `"app_name":"待办API"`
- [ ] **495.** 把 `.env` 里 `APP_NAME` 改成 `我的API`，保存，**确认**重载后再访问 `/` 变成新名字（说明真的在读文件）
- [ ] **496.** 把 `.env` 改回 `待办API`，保存

**易错点**

- 变量名大小写不敏感：`.env` 的 `APP_NAME` 对应 `app_name` 字段。
- 启动目录不对（不在 `backend-plan` 里）会找不到 `.env`，`settings.app_name` 仍是默认值 `backend-plan`。

#### 节 63　日志（20 分钟）

**本节目标**：不用 print 调试，改用 logging 打一条带模块名的 info 日志。

**逐款**

- [ ] **497.** 打开 `app\routers\todos.py`，在文件顶部 import 区加 `import logging`，再空一行写 `logger = logging.getLogger(__name__)`
- [ ] **498.** 在 `create_todo` 函数的 `return` 前加一行 `logger.info("create todo title=%s", payload.title)`
- [ ] **499.** 保存，用 `/docs` 发一条 `POST /todos`（title 填「日志测试」）
- [ ] **500.** 看 uvicorn 窗口，**找**有没有出现 `INFO` 开头的这一行；没有就继续 e
- [ ] **501.** 打开 `app\main.py`，在文件最顶部（`from fastapi import FastAPI` 之上）写：

```python
import logging
logging.basicConfig(level=logging.INFO)
```

- [ ] **502.** 保存等重载，再发一次 POST，**看到**终端出现类似 `INFO:app.routers.todos:create todo title=日志测试` 的一行
- [ ] **503.** 把该日志行复制进 `study\成果\Day28_63.txt`
- [ ] **504.** 在笔记写 1 句：「`getLogger(__name__)` 会自动带上模块名，比 print 多了级别和来源」

**易错点**

- 如果还是看不到：检查 `basicConfig(level=logging.INFO)` 是否写在了任何 logger 调用之前。
- 日志级别默认 WARNING，`logger.info` 会被过滤掉，所以 `basicConfig` 里 `level=logging.INFO` 必须有。

#### 节 64　.gitignore 与首次提交（20 分钟）

**本节目标**：把不该进仓库的东西挡在门外，并完成第一次 git 提交。

**逐款**

- [ ] **505.** 在 `backend-plan` 根目录新建 `.gitignore`，写四行：`.venv/`、`__pycache__/`、`.env`、`*.pyc`
- [ ] **506.** 新建 `README.md`，第一行写 `# 待办 API`，第二行空行，第三行写 `FastAPI 学习项目，Day 1 起步。`
- [ ] **507.** 运行 `cd D:\Windows\TaiwanElection`，再运行 `git status --short`，**确认**列表里没有 `.venv`、`.env`、`__pycache__`
- [ ] **508.** 运行 `git add backend-plan`，再运行 `git status --short`，**核对**待提交文件：`.gitignore`、`README.md`、`requirements.txt`、`app/` 下的 py 文件
- [ ] **509.** 运行 `git config user.name` 与 `git config user.email`，有输出就跳过；提示没有的话运行 `git config --global user.name "你的名字"` 与 `git config --global user.email "你的邮箱"`
- [ ] **510.** 运行 `git commit -m "backend: 第 5 章 FastAPI 内存 CRUD 与项目骨架"`
- [ ] **511.** 运行 `git log --oneline -1`，**看到**刚才的提交信息
- [ ] **512.** 把 commit 号（前 7 位）抄进 `notes\W1-fastapi.md` 顶部

**易错点**

- 如果 `git status` 里看到 `.env` 或 `.venv`，说明 `.gitignore` 没写对，先修好再 `git add`（已经 add 的用 `git restore --staged 文件` 撤回）。
- 不要用 `git add .` 一把梭，容易把缓存目录、临时文件带进去。

## 第 29 天（01-29）闭卷重写 + 笔记 + 第 5 章验收

#### 节 65　闭卷重写 CRUD（25 分钟）

**本节目标**：不抄旧代码，从空文件把 4 个端点写出来，检验这一周真记住了多少。

**逐款**

- [ ] **513.** 新建 `app\rewrite_main.py`，第一行写 `from fastapi import FastAPI`，再写 `app = FastAPI()`；**不许打开 `todos.py`**
- [ ] **514.** 凭记忆写出 4 个端点骨架：`GET /todos`、`POST /todos`、`PATCH /todos/{todo_id}`、`DELETE /todos/{todo_id}`
- [ ] **515.** 把内存存储 `dict` 和 Pydantic 模型凭记忆写出来
- [ ] **516.** 在 `backend-plan` 运行 `uvicorn app.rewrite_main:app --port 8001`（另开一个窗口，因为 8000 还占着），**看到**启动成功
- [ ] **517.** 打开 `http://127.0.0.1:8001/docs`，**看到** 4 个端点都在
- [ ] **518.** 想不起来的地方不要翻旧代码，在代码里加 `# ？没想起来` 标记
- [ ] **519.** 用 `/docs` 走一遍「建 → 查 → 改 → 删」，**确认**能跑通（缺的端点先空着也行）
- [ ] **520.** 把每个 `# ？` 标记逐条抄进 `notes\问题表.md`，这就是第二遍要补的清单

**易错点**

- 闭卷重写不是考试判分，想不起来恰恰指出了需要补的地方；一旦翻旧代码，这次重写就失去意义。
- 端口用 8001，别和 8000 冲突。

#### 节 66　清问题表（20 分钟）

**本节目标**：练会自己排查报错：重现 → 猜原因 → 改一处 → 重跑。

**逐款**

- [ ] **521.** 打开 `notes\问题表.md`，按时间顺序列出所有「状态 ≠ 已解决」的条目
- [ ] **522.** 挑最早的一条，照着「命令」列重新跑一次，**看**报错是否还能复现
- [ ] **523.** 读报错信息的**最后一行**和**倒数第二行**，在表里「试过什么」列写一句你的猜测
- [ ] **524.** 针对猜测查一处：`/docs`、报错原文、官方文档，只查 1 分钟
- [ ] **525.** 只改 1 处代码或命令，再重跑
- [ ] **526.** 若通过：状态改「已解决」，并补一句原因（以后回看能懂）
- [ ] **527.** 若仍失败：再写第 2 种猜测并试一次；到 15 分钟仍不行，状态写「已排查 2 种，待继续」
- [ ] **528.** 重复第 2–7 款直到处理掉至少 1 条（最多处理 3 条）

**易错点**

- 一次不要改好几处，不然不知道是哪处修好的。
- 报错要抄原文，别只写「报错了」。

#### 节 67　写第 5 章笔记（20–25 分钟）

**本节目标**：按四栏模板写出 `notes\W1-fastapi.md`，把这一周沉淀下来。

**逐款**

- [ ] **529.** 新建 `notes\W1-fastapi.md`，第一行写 `# 第 5 章 环境与 FastAPI 起步`，下一行写日期
- [ ] **530.** 写栏一 `## 概念要点`：3–5 条，用自己的话（例如：路由=装饰器+函数、路径/查询/请求体参数区别、APIRouter 前缀、.env 配置）
- [ ] **531.** 写栏二 `## 可执行片段`：从 `todos.py` 贴一段真跑过的代码（如 APIRouter 那 6 行）
- [ ] **532.** 写栏三 `## 错误与修正`：写 1 个这周实际遇到的错：症状 + 原因 + 怎么修的
- [ ] **533.** 写栏四 `## 待搞清的问题`：至少写 1 条（比如：为什么 FastAPI 能自动生成 /docs）
- [ ] **534.** 把 `study` 的成果路径写到笔记头部（方便以后找证据）
- [ ] **535.** 检查 65 到 68 的款有没有没打勾的，补上
- [ ] **536.** `Ctrl+S` 保存文件

**易错点**

- 要点必须「自己话」改写，不要整段复制文档——抄一遍记不住，想一遍才记住。
- 「错误与修正」别空着，实在没有就往前翻问题表挑一条。

#### 节 68　第 5 章验收（20 分钟）

**本节目标**：合上所有文件，用 5 句话讲清「一个请求从进来到返回要走哪几步」。

**逐款**

- [ ] **537.** 新建 `study\成果\Day29_68.txt`，只写标题「请求到响应的 5 步」；合上所有代码文件
- [ ] **538.** 写第 1 步：客户端（浏览器 / Invoke-RestMethod）发 HTTP 请求到 `127.0.0.1:8000`
- [ ] **539.** 写第 2 步：uvicorn 收到请求，按路径和方法匹配 FastAPI 路由
- [ ] **540.** 写第 3 步：FastAPI 用类型标注 / Pydantic 校验路径、查询、请求体参数
- [ ] **541.** 写第 4 步：调用路由函数（可能经过 `Depends` 依赖），拿到返回值
- [ ] **542.** 写第 5 步：返回值序列化成 JSON，带状态码写回响应（出错时由 HTTPException 返回 4xx）
- [ ] **543.** 核对 5 句话是否和真实代码对得上，在每句后面用括号标一个对应的文件名（如 `路由: app/routers/todos.py`）
- [ ] **544.** 保存文件，在 `notes\问题表.md` 顶部写 `第 5 章完成 2027-01-29`；第 5 章结束

**易错点**

- 第 3 步（参数校验）最容易漏，要点出 Pydantic/类型标注。
- 别把 uvicorn 说成「Web 框架」：uvicorn 是 ASGI 服务器，FastAPI 才是框架。

---

# 第6章　MySQL 与 SQLAlchemy（第 6 周 · 节 69–88 · 02-01 – 02-05 · 20 节 / 160 款）

> 本周主线：先用 Python 自带 `sqlite3` 把 SQL 手感练熟（第 6 天），再用 Docker 起 MySQL（第 7 天），然后用 SQLAlchemy 把 FastAPI 从「内存版」换成「数据库版」（第 8–9 天），第 10 天验收。
> 本机系统 Python 3.13 自带 `sqlite3`，这一章 69 到 72 不需要装任何东西。

## 第 30 天（02-01）SQL 基础（先用 SQLite 练手）

#### 节 69　SQLite 建表（20 分钟）

**本节目标**：用 Python 的 `sqlite3` 建出 `todos` 表，看到 `sqlite_master` 里出现表名。

**逐款**

- [ ] **545.** 在 `backend-plan` 下运行 `New-Item -ItemType Directory sql`，新建 `sql\01_init.sqlite.sql`
- [ ] **546.** 在 SQL 文件里写（第一行是注释）：

```sql
-- 建 todos 表（SQLite 练手）
CREATE TABLE IF NOT EXISTS todos (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    done INTEGER DEFAULT 0,
    created_at TEXT
);
```

- [ ] **547.** 新建 `sql\run_sqlite.py`，写：

```python
import sqlite3

conn = sqlite3.connect("dev.db")
sql = open("sql/01_init.sqlite.sql", encoding="utf-8").read()
conn.executescript(sql)
conn.commit()

rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print(rows)
conn.close()
```

- [ ] **548.** 在 `backend-plan` 目录运行 `python sql\run_sqlite.py`，**看到**输出里有 `todos`
- [ ] **549.** 看 `backend-plan` 目录有没有多出 `dev.db` 文件（`ls` 可见）
- [ ] **550.** 在 `run_sqlite.py` 里把查询改成 `SELECT sql FROM sqlite_master WHERE name='todos'`，再运行一次，**看到**建表语句原文
- [ ] **551.** 把输出复制到 `study\成果\Day30_69.txt`
- [ ] **552.** 在 `notes\W2-sqlalchemy.md` 先写标题与一行日期（笔记先起头）

**易错点**

- 运行脚本时的工作目录必须是 `backend-plan`（文件里用的是相对路径 `sql/...`、`dev.db`）。
- `executescript` 可以一次执行多条 SQL；普通 `execute` 一次只能一条。

#### 节 70　INSERT 与 SELECT（20 分钟）

**本节目标**：会插 3 行、会带 `WHERE` / `ORDER BY` / `LIMIT` 查询。

**逐款**

- [ ] **553.** 在 `sql\run_sqlite.py` 里、`conn.commit()` 之后，插入三条：

```python
conn.executemany(
    "INSERT INTO todos (title, done, created_at) VALUES (?, ?, datetime('now'))",
    [("买菜", 0), ("写代码", 0), ("跑步", 1)],
)
conn.commit()
```

- [ ] **554.** 写查询并逐行打印：

```python
for row in conn.execute("SELECT * FROM todos").fetchall():
    print(row)
```

- [ ] **555.** 运行脚本，**看到** 3 行，每行有 id、title、done、created_at（id 应为 1,2,3，若脚本重复运行过可能更大，无所谓）
- [ ] **556.** 加一句 `SELECT * FROM todos WHERE done = 0;` 并 `print(conn.execute(...).fetchall())`，**看到**只出未完成的两条
- [ ] **557.** 加一句 `SELECT * FROM todos ORDER BY id DESC LIMIT 2;`，**看到**只有 2 行且 id 大的在前
- [ ] **558.** 把这三条 SQL 语句和各自输出写在同一段注释里，方便回看
- [ ] **559.** 运行一次确认脚本不报错、每次运行不会因为重复 id 报错（`id INTEGER PRIMARY KEY` 会让 SQLite 自动分配新 id）
- [ ] **560.** 把本次输出追加进 `study\成果\Day30_70.txt`

**易错点**

- 在 SQLite 里 `id INTEGER PRIMARY KEY` 会自动递增，不用显式传 id。
- 字符串参数用 `?` 占位，不要用 f-string 拼进去（下一节 72 会专门练）。

#### 节 71　UPDATE、DELETE、COUNT（20 分钟）

**本节目标**：会改一行、删一行、数行数，并知道 UPDATE / DELETE 不写 WHERE 会改全表。

**逐款**

- [ ] **561.** 在 `run_sqlite.py` 末尾加 `conn.execute("UPDATE todos SET done = 1 WHERE id = 1")` 和 `conn.commit()`
- [ ] **562.** 加 `print(conn.execute("SELECT id, done FROM todos WHERE id = 1").fetchall())`，**看到** `(1, 1)`
- [ ] **563.** 加 `conn.execute("DELETE FROM todos WHERE id = 3")` 和 `conn.commit()`
- [ ] **564.** 加 `n = conn.execute("SELECT COUNT(*) FROM todos").fetchone()[0]`，打印 `n`，**看到**数字比之前少 1
- [ ] **565.** 在文件里加一行注释（不执行）：`-- 危险：UPDATE todos SET done=1; 不写 WHERE 会改全表`
- [ ] **566.** 再运行一次脚本，**确认** `COUNT` 结果不变（UPDATE 已幂等、DELETE 删过的 id 没有就不删）
- [ ] **567.** 把 COUNT 输出写进 `study\成果\Day30_71.txt`
- [ ] **568.** 保存脚本

**易错点**

- UPDATE / DELETE 忘记 `WHERE` 是新手最常犯的错，执行前先念一遍有没有 WHERE。
- Python 里执行完写操作要 `conn.commit()`，否则别的连接查不到。

#### 节 72　参数化查询（20 分钟）

**本节目标**：所有用户输入都走 `?` 占位符，并在注释里说清为什么不能拼字符串。

**逐款**

- [ ] **569.** 在 `run_sqlite.py` 里写 `conn.execute("INSERT INTO todos (title) VALUES (?)", ("参数化1",))`，注意单元素元组要带逗号
- [ ] **570.** 再插一条 `("参数化2",)`
- [ ] **571.** 写查询 `conn.execute("SELECT id, title FROM todos WHERE title LIKE ?", ("参数化%",)).fetchall()` 并打印
- [ ] **572.** 运行，**看到**返回 2 行「参数化1」「参数化2」
- [ ] **573.** 在脚本末尾加注释：

```python
# 为什么不能拼字符串：
# 若写成 f"SELECT * FROM todos WHERE title = '{user_input}'"，
# 用户输入 ' OR '1'='1 就会变成：SELECT * FROM todos WHERE title = '' OR '1'='1'，
# 把全表查出来（SQL 注入）。用 ? 占位符，驱动会把输入当纯数据，不参与语法。
```

- [ ] **574.** 在 `notes\W2-sqlalchemy.md` 草稿里写 1 句结论：「用户输入永远走 `?` 占位符，不进 SQL 字符串」
- [ ] **575.** `conn.commit()` 后确认 `conn.close()` 在脚本最后
- [ ] **576.** 保存脚本，第 6 天 4 节结束

**易错点**

- 单元素元组 `("参数化1",)` 少写逗号会变成字符串，`execute` 会报参数数量不对。
- `LIKE` 的 `%` 要写在参数值里（`"参数化%"`），不能写在 SQL 的 `?` 外面除非不需要参数。

## 第 31 天（02-02）MySQL 容器与表操作

#### 节 73　起 MySQL 容器（20–25 分钟）

**本节目标**：用 Docker 一条命令起 MySQL 8，容器在 3306 端口等着连。

**逐款**

- [ ] **577.** 确认 Docker Desktop 已装：运行 `docker --version`，**看到**版本号；没有装就先装（Windows 版 Docker Desktop 需要 WSL2，装完重启一次电脑）
- [ ] **578.** 打开 Docker Desktop 窗口，**看到**左下角/状态栏变成 Running（白鲸图标不再转圈）
- [ ] **579.** 运行 `docker run --name pg-mysql -e MYSQL_ROOT_PASSWORD=rootpass -e MYSQL_DATABASE=appdb -p 3306:3306 -d mysql:8`
- [ ] **580.** 首次会拉镜像（2–5 分钟），等命令返回一串容器 ID；若报 `port is already allocated`，说明 3306 被占，先查 `docker ps` 有没有旧容器
- [ ] **581.** 运行 `docker ps`，**看到** `pg-mysql` 的 STATUS 是 `Up ...`
- [ ] **582.** 在 `notes\问题表.md` 记下：容器名 `pg-mysql`、库名 `appdb`、root 密码 `rootpass`、端口 3306（只记在本地笔记，不写进代码仓库）
- [ ] **583.** 运行 `docker logs pg-mysql --tail 5`，若还没看到 `ready for connections` 就等 10 秒再看一遍
- [ ] **584.** 在 `study\成果\Day31_73.txt` 记下 Docker 版本号与 `docker ps` 的容器行

**易错点**

- Docker 装不上别死磕：在问题表写「Docker 不可用」，第 6–7 章的 MySQL/Redis 步骤可以先用 SQLite / 内存字典替代继续往下，第 8 章 Docker 化之前再解决。
- 密码 `rootpass` 只是练手用，后面生产配置会换。

#### 节 74　进 MySQL 客户端（20 分钟）

**本节目标**：会进容器里的 `mysql` 命令行，知道库、表、版本怎么看。

**逐款**

- [ ] **585.** 运行 `docker exec -it pg-mysql mysql -uroot -prootpass appdb`
- [ ] **586.** **看到**提示符变成 `mysql>`，说明连上了
- [ ] **587.** 运行 `SHOW DATABASES;`，**看到**列表里有 `appdb`
- [ ] **588.** 运行 `USE appdb;`，**看到** `Database changed`
- [ ] **589.** 运行 `SHOW TABLES;`，**看到** `Empty set`（还没建表，正常）
- [ ] **590.** 运行 `SELECT VERSION();`，**看到**类似 `8.0.x`
- [ ] **591.** 运行 `exit`（或 `quit`）退出 MySQL 客户端，提示符回到 PowerShell
- [ ] **592.** 把版本号、库名贴进 `study\成果\Day31_74.txt`

**易错点**

- `mysql` 命令后面 `-p` 和密码之间**不能有空格**：`-prootpass` 而不是 `-p rootpass`。
- 每次 `docker exec` 进来之后默认不知道用哪个库，要 `USE appdb;`（或者像 a 那样在命令末尾带库名）。

#### 节 75　MySQL 建表与插入（20–25 分钟）

**本节目标**：在 MySQL 里建出和 SQLite 对应的 `todos` 表，插入 3 条，并说出 2 处语法不同。

**逐款**

- [ ] **593.** 新建 `sql\02_mysql.sql`，第一行写 `USE appdb;`
- [ ] **594.** 写建表：

```sql
CREATE TABLE IF NOT EXISTS todos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    done TINYINT DEFAULT 0
);
```

- [ ] **595.** 写插入：`INSERT INTO todos (title) VALUES ('买菜'), ('写代码'), ('跑步');`
- [ ] **596.** 把文件喂给容器（PowerShell 里用管道，别用 `<`）：

```powershell
Get-Content sql\02_mysql.sql -Raw -Encoding UTF8 | docker exec -i pg-mysql mysql -uroot -prootpass --default-character-set=utf8mb4 appdb
```

- [ ] **597.** 运行 `docker exec -it pg-mysql mysql -uroot -prootpass --default-character-set=utf8mb4 appdb -e "SELECT * FROM todos;"`
- [ ] **598.** **看到** 3 行，id 是 1、2、3，中文正常不是乱码
- [ ] **599.** 在笔记里写 2 处和 SQLite 的不同：① 自增主键用 `AUTO_INCREMENT`（SQLite 是 `INTEGER PRIMARY KEY`）；② 文本类型 `VARCHAR(100)`（SQLite 用 `TEXT`）
- [ ] **600.** 把 SELECT 输出存进 `study\成果\Day31_75.txt`

**易错点**

- 中文乱码：命令行加 `--default-character-set=utf8mb4`，文件保存为 UTF-8。
- MySQL 的 `VARCHAR` 必须给长度（`VARCHAR(100)`），不写长度会建表失败——这一点到 SQLAlchemy 的 `String(100)` 同样适用。

#### 节 76　索引 EXPLAIN 实验（20 分钟）

**本节目标**：知道索引是什么、会用 `EXPLAIN` 看查询走没走索引。

**逐款**

- [ ] **601.** 进 MySQL 客户端：`docker exec -it pg-mysql mysql -uroot -prootpass appdb`，先 `USE appdb;`
- [ ] **602.** 运行 `EXPLAIN SELECT * FROM todos WHERE done = 0;`
- [ ] **603.** 看结果里 `type` 列（此时多为 `ALL`）和 `key` 列（此时多为 `NULL`）
- [ ] **604.** 运行 `CREATE INDEX idx_todos_done ON todos(done);`
- [ ] **605.** 再运行同一条 `EXPLAIN ...`，看 `type` 是否变成 `ref`、`key` 是否变成 `idx_todos_done`；如果 3 行数据仍然显示 `ALL`，就写一句「数据太少，优化器判断全表更快」
- [ ] **606.** 运行 `SHOW INDEX FROM todos;`，**看到** `idx_todos_done` 那一行
- [ ] **607.** 在 `notes\W2-sqlalchemy.md` 写 1 句：「索引换来更快查，代价是写更慢、占空间；组合索引有最左前缀」
- [ ] **608.** 把两次 EXPLAIN 输出都贴进 `study\成果\Day31_76.txt`

**易错点**

- `EXPLAIN` 只是「看执行计划」，不会真的把结果全查出来；不要加 `ANALYZE`（会真查）。
- MySQL 8 里 `key` 是实际用的索引，`possible_keys` 是候选。

## 第 32 天（02-03）SQLAlchemy 接上 FastAPI

#### 节 77　SQLAlchemy 模型（20–25 分钟）

**本节目标**：装好 SQLAlchemy，把 Python 类映射到 MySQL 的 `todos` 表。

**逐款**

- [ ] **609.** 运行 `python -m pip install sqlalchemy pymysql`
- [ ] **610.** 新建 `app\db.py`，写：

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "mysql+pymysql://root:rootpass@127.0.0.1:3306/appdb"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass
```

- [ ] **611.** 新建 `app\models\todo.py`，写：

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    done: Mapped[bool] = mapped_column(default=False)
```

- [ ] **612.** 新建临时脚本 `sql\create_tables.py`，写 `from app.db import Base, engine` 和 `from app.models.todo import Todo`，最后 `Base.metadata.create_all(engine)`
- [ ] **613.** 在 `backend-plan` 目录运行 `python sql\create_tables.py`，**不要报错**
- [ ] **614.** 运行 `docker exec -it pg-mysql mysql -uroot -prootpass appdb -e "SHOW TABLES; SHOW CREATE TABLE todos\G"`，**确认** `todos` 表在且字段对应
- [ ] **615.** 若报 `VARCHAR requires a length`：检查 b 里有没有写 `String(100)`（这是 MySQL 下的必写项）
- [ ] **616.** 把 `SHOW CREATE TABLE` 输出存 `study\成果\Day32_77.txt`

**易错点**

- MySQL 下 `Mapped[str]` 不写 `String(100)` 会直接建表失败。
- 若之前 75 已经建过同名表，`create_all` 不会改表结构，只要字段对得上就没事。

#### 节 78　Session 与 get_db 依赖（20 分钟）

**本节目标**：写出 `get_db()` 生成器依赖，让路由能通过 `Depends(get_db)` 拿到数据库会话。

**逐款**

- [ ] **617.** 打开 `app\db.py`，在末尾加：

```python
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **618.** 打开 `app\routers\todos.py`，在顶部加 `from fastapi import Depends` 与 `from app.db import get_db`
- [ ] **619.** 在文件末尾加一个测试路由：

```python
@router.get("/db-ping")
def db_ping(db=Depends(get_db)):
    from sqlalchemy import text
    return {"db": db.execute(text("SELECT 1")).scalar()}
```

- [ ] **620.** 保存，等 uvicorn 重载；浏览器访问 `http://127.0.0.1:8000/todos/db-ping`，**看到** `{"db":1}`
- [ ] **621.** 看终端日志，若有 mysql 连接报错，把报错贴进 `notes\问题表.md`（常见：密码错、容器没起来、端口不是 3306）
- [ ] **622.** 在 `/docs` 里展开 `GET /todos/db-ping`，**确认**接口出现、能 Execute 通过
- [ ] **623.** 在笔记写 1 句：「`yield db` 的生成器依赖，请求结束会自动执行 finally 关闭会话」
- [ ] **624.** 保存文件

**易错点**

- 路由路径 `/todos/db-ping` 要放在 `/todos/{todo_id}` **之前**定义，否则 `db-ping` 会被当成 `todo_id` 去解析成 int 导致 422（或直接挪到上面）。
- 如果测试完不想留这个调试接口，后面可以删，但先留着验证 DB 通。

## 第 33 天（02-04）关联、事务、N+1

#### 节 79　service 层四个函数（20–25 分钟）

**本节目标**：把数据库操作从路由里拆出来，写成 service 层的纯函数。

**逐款**

- [ ] **625.** 新建 `app\services\todo_service.py`，写：

```python
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.todo import Todo
from app.schemas.todo import TodoCreate

def list_todos(db: Session):
    return db.scalars(select(Todo)).all()

def get_todo(db: Session, todo_id: int):
    return db.get(Todo, todo_id)

def create_todo(db: Session, payload: TodoCreate) -> Todo:
    obj = Todo(title=payload.title, done=payload.done)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

def delete_todo(db: Session, todo_id: int) -> bool:
    obj = db.get(Todo, todo_id)
    if obj is None:
        return False
    db.delete(obj)
    db.commit()
    return True
```

- [ ] **626.** 新建 `app\schemas\todo.py`，把 `TodoCreate` / `TodoUpdate` 从 `todos.py` 挪过来（带 `from pydantic import BaseModel` 与 `from typing import Optional`）
- [ ] **627.** 新建 `sql\test_service.py`，写 `from app.db import SessionLocal` 与 `from app.services import todo_service`、`from app.schemas.todo import TodoCreate`
- [ ] **628.** 写测试脚本主体：`db = SessionLocal()`；`obj = todo_service.create_todo(db, TodoCreate(title="service测试"))`；`print(obj.id, obj.title)`
- [ ] **629.** 运行 `python sql\test_service.py`，**看到**打印出 id 与「service测试」
- [ ] **630.** 再写 `print(len(todo_service.list_todos(db)))` 与 `print(todo_service.get_todo(db, obj.id).title)`，再运行确认
- [ ] **631.** 把输出存 `study\成果\Day32_79.txt`
- [ ] **632.** 最后写 `db.close()` 并保存

**易错点**

- 如果报 `ModuleNotFoundError: No module named 'app'`：说明脚本的 `sys.path` 里没有 `backend-plan`。在 `sql\` 下的临时脚本第一行加 `import sys; sys.path.insert(0, r"D:\Windows\TaiwanElection\backend-plan")`，然后在 `backend-plan` 目录运行。
- `db.refresh(obj)` 是为了拿到数据库生成的自增 id；漏了它 `obj.id` 可能是 `None`。

#### 节 80　路由切换成数据库版（20–25 分钟）

**本节目标**：让待办接口全部走 MySQL，重启服务数据还在。

**逐款**

- [ ] **633.** 打开 `app\routers\todos.py`，删掉（或整段注释）`_TODOS`、`_NEXT_ID`、`_new_id` 和 `print`
- [ ] **634.** 顶部改成从 `app.schemas.todo import TodoCreate, TodoUpdate`、`from app.services import todo_service`、`from app.db import get_db`、`from sqlalchemy.orm import Session` 导入
- [ ] **635.** `list_todos` 改成 `def list_todos(skip: int = 0, limit: int = 10, q: Optional[str] = None, db: Session = Depends(get_db)):`，函数体先调 `todo_service.list_todos(db)`，再按 q 过滤、按 skip/limit 切片
- [ ] **636.** `create_todo` 改成 `def create_todo(payload: TodoCreate, db: Session = Depends(get_db)):`，函数体 `obj = todo_service.create_todo(db, payload); return {"id": obj.id, "title": obj.title, "done": obj.done}`
- [ ] **637.** `get_todo` 改成 `obj = todo_service.get_todo(db, todo_id)`；为 None 抛 404；否则返回字典
- [ ] **638.** `update_todo`、`delete_todo` 同样改成走 `db`：查不到抛 404，改完 `db.commit()`，删完返回 `Response(status_code=204)`
- [ ] **639.** 保存，重启 uvicorn，用 `/docs` POST 一条「持久化测试」，记下返回 id；按 `Ctrl+C` 停掉再启动，`GET /todos` **确认**那条还在
- [ ] **640.** 把重启前后两次 `GET /todos` 的截图或 JSON 存进 `study\成果\Day32_80.txt`

**易错点**

- 路由函数里参数顺序：FastAPI 里带默认值的 `payload: TodoCreate` 是请求体，`db: Session = Depends(...)` 是依赖，二者都写没问题。
- `get_todo` 查不到时不要返回 `None` 给 FastAPI，必须 `raise HTTPException(404)`。
- 忘了 `commit()` 会表现为「POST 返回 200 但 GET 查不到」。

#### 节 81　users 表与外键（20–25 分钟）

**本节目标**：加一个用户表，并让 `todos` 挂到用户下：外键 + 双向 `relationship`。

**逐款**

- [ ] **641.** 新建 `app\models\user.py`，写：

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    todos: Mapped[list["Todo"]] = relationship(back_populates="user")
```

- [ ] **642.** 打开 `app\models\todo.py`，把 import 改成 `from sqlalchemy import ForeignKey, String`、`from sqlalchemy.orm import Mapped, mapped_column, relationship`；在类里加两行：

```python
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped["User"] = relationship(back_populates="todos")
```

- [ ] **643.** 打开 `app\models\__init__.py`，写 `from app.models.user import User` 与 `from app.models.todo import Todo`（保证建表时两个模型都被导入）
- [ ] **644.** 因两个模型互相引用，在两个文件的第一行（docstring 之后）加 `from __future__ import annotations`，避免前向引用报错
- [ ] **645.** 重建表（练手数据可丢）：在 MySQL 里 `DROP TABLE IF EXISTS todos; DROP TABLE IF EXISTS users;`（或用脚本 `Base.metadata.drop_all(engine)` 再 `create_all(engine)`）
- [ ] **646.** 跑 `python sql\create_tables.py` 重新建表，**不要报错**
- [ ] **647.** 运行 `docker exec -it pg-mysql mysql -uroot -prootpass appdb -e "SHOW CREATE TABLE todos\G"`，**看到** `CONSTRAINT ... FOREIGN KEY (user_id) REFERENCES users (id)`
- [ ] **648.** 把输出存 `study\成果\Day33_81.txt`

**易错点**

- 两个模型互相 import 会循环导入，用 `from __future__ import annotations` + 字符串形式的类型标注（`"Todo"`、`"User"`）解决。
- 外键列类型必须和被引用主键一致（都是 `int`）。

#### 节 82　关联查询与 SQL 日志（20 分钟）

**本节目标**：打开 SQL 日志，看清 ORM 到底发了什么 SQL，并会按用户查待办。

**逐款**

- [ ] **649.** 打开 `app\db.py`，把 `create_engine(DATABASE_URL)` 临时改成 `create_engine(DATABASE_URL, echo=True)`
- [ ] **650.** 保存，访问一下 `GET /todos/db-ping` 或重启 uvicorn，**看到**终端打印出 `SELECT 1` 及其参数（echo 生效）
- [ ] **651.** 新建 `sql\rel_demo.py`（通过 `python sql\rel_demo.py` 运行，脚本第一行加 `import sys; sys.path.insert(0, r"D:\Windows\TaiwanElection\backend-plan")`）
- [ ] **652.** 在脚本里插一个用户：`u = User(username="alice", password_hash="x"); db.add(u); db.commit(); db.refresh(u)`
- [ ] **653.** 插两条待办挂在 alice 名下：`Todo(title="alice的待办1", user_id=u.id)`、`Todo(title="alice的待办2", user_id=u.id)`，`db.add_all` 后 `commit()`
- [ ] **654.** 写 `select(Todo).where(Todo.user_id == u.id)` 并 `db.scalars(...).all()`，**看到** echo 打印带 `WHERE todos.user_id = %s` 的 SQL
- [ ] **655.** 改成关系访问：`u2 = db.get(User, u.id); print([t.title for t in u2.todos])`，**观察**终端是 JOIN 还是第二条 SELECT（默认是懒加载第二条 SELECT）
- [ ] **656.** 把两条观察写进 `notes\W2-sqlalchemy.md`

**易错点**

- `echo=True` 只适合调试，日志会很多；做完这节可以改回 False，或改成从 `settings` 读取。
- 脚本要显式 `db.commit()`，否则 `u.id` 拿不到。

#### 节 83　事务回滚实验（20 分钟）

**本节目标**：亲眼看到「没 commit 的写入可以全部回滚」，理解事务的原子性。

**逐款**

- [ ] **657.** 新建 `sql\tx_demo.py`（同样第一行加 `sys.path.insert(0, r"D:\Windows\TaiwanElection\backend-plan")`），写 `from sqlalchemy import func, select`
- [ ] **658.** 写 `db = SessionLocal()`；`from app.models.todo import Todo`；`before = db.scalar(select(func.count()).select_from(Todo))`；打印 `before`
- [ ] **659.** 写 `try:` 块：先取一个已有用户 `u = db.scalars(select(User)).first()`；`db.add(Todo(title="回滚1", user_id=u.id))`；`db.add(Todo(title="回滚2", user_id=u.id))`；然后 `raise RuntimeError("boom")`
- [ ] **660.** `except Exception as e:` 里打印 e，并 `db.rollback()`
- [ ] **661.** 再查一次 `after = db.scalar(select(func.count()).select_from(Todo))`，**确认** `after == before`（两条都没进库）
- [ ] **662.** 再写对照段：`db.add(Todo(title="提交1", user_id=u.id))`；`db.commit()`；查 count，**看到**多了 1
- [ ] **663.** 运行脚本核对输出，在笔记写 1 句：「要么全 commit，要么 rollback，不会留半条」
- [ ] **664.** 把输出存 `study\成果\Day33_83.txt`

**易错点**

- 两个 `db.add` 后不 commit 真的不会进库；一旦 `commit()` 后无法 `rollback`，这就是「先写后抛」的实验要点。
- `raise` 后如果没被 except 捕获，脚本会直接崩，记得包 try/except。

#### 节 84　N+1 观察与 selectinload（20–25 分钟）

**本节目标**：数 SQL 条数，亲眼看到 N+1 问题，并用 `selectinload` 修好。

**逐款**

- [ ] **665.** 确认 `app\db.py` 里 `echo=True` 暂时开着（看 SQL 用）
- [ ] **666.** 新建 `sql\nplus1_demo.py`（同样加 sys.path），写 `db = SessionLocal()`；先确保有 2–3 个用户、每个用户 1–2 条待办（不够就补插）
- [ ] **667.** 写循环：`for u in db.scalars(select(User)).all(): print(u.username, len(u.todos))`
- [ ] **668.** 运行脚本，**数**终端打印了几条 SQL：读所有用户 1 条 + 每个用户一条 `SELECT ... WHERE todos.user_id = ...`（1 + 用户数）
- [ ] **669.** 在文件开头 import `from sqlalchemy.orm import selectinload`，把查询改成 `db.scalars(select(User).options(selectinload(User.todos))).all()`
- [ ] **670.** 再运行，**再数一次** SQL 条数（应为 2 条：用户一查，待办一查）
- [ ] **671.** 在笔记写：「N+1 → 2 条；列表接口查关联对象用 selectinload 预载」
- [ ] **672.** 把 `app\db.py` 里的 `echo=True` 改回 False 或改成读配置，并存下两次计数到 `study\成果\Day33_84.txt`

**易错点**

- 数 SQL 是「数每一条 SELECT 语句」，包括那条重复执行的 `WHERE user_id = ?`。
- `selectinload` 不能用在已经 `.all()` 之后再挂，要在 `select()` 时就 `.options(...)`。

## 第 34 天（02-05）第 6 章验收（除夕，可提前一天做）

#### 节 85　闭卷写 CREATE TABLE（20 分钟）

**本节目标**：不查资料，凭记忆写出带主键、非空、默认值、外键的 `todos` 建表语句。

**逐款**

- [ ] **673.** 合上代码文件，新建 `study\成果\Day34_85.txt`，标题写「闭卷 CREATE TABLE」
- [ ] **674.** 写出主键行：`id INT AUTO_INCREMENT PRIMARY KEY`
- [ ] **675.** 写出 `title VARCHAR(100) NOT NULL`
- [ ] **676.** 写出 `done TINYINT DEFAULT 0`
- [ ] **677.** 写出 `user_id INT` 和外键约束 `FOREIGN KEY (user_id) REFERENCES users(id)`
- [ ] **678.** 打开终端跑 `docker exec -it pg-mysql mysql -uroot -prootpass appdb -e "SHOW CREATE TABLE todos\G"` 对照
- [ ] **679.** 把没写对/没想起来的地方用注释标出（最多允许错 1 处）
- [ ] **680.** 保存文件

**易错点**

- MySQL 的 `VARCHAR` 一定要长度；`TINYINT` 不是 `BOOL`（虽然 MySQL 里也可以写 BOOL 当别名）。
- 外键约束写法要写清 `FOREIGN KEY (列) REFERENCES 表(列)`。

#### 节 86　清问题表与第 6 章笔记（20–25 分钟）

**本节目标**：把第 6 章问题表清一遍，并补全 `notes\W2-sqlalchemy.md` 四栏。

**逐款**

- [ ] **681.** 打开 `notes\问题表.md`，过一遍第 6 章的条目
- [ ] **682.** 挑 1 条重现 → 猜原因 → 改 1 处 → 重跑；解决就标「已解决 + 原因」，仍不行写「已排查 N 种」
- [ ] **683.** 打开 `notes\W2-sqlalchemy.md`，写栏一 `## 概念要点`：表/主键/外键/索引/事务/N+1 任选 3–5 条
- [ ] **684.** 写栏二 `## 可执行片段`：贴 1 段 `create_todo` 或 `get_db` 的代码
- [ ] **685.** 写栏三 `## 错误与修正`：贴 1 个这周真实报错（如 `VARCHAR requires a length`）
- [ ] **686.** 写栏四 `## 待搞清的问题`：至少 1 条
- [ ] **687.** 保存笔记
- [ ] **688.** 在问题表顶部写 `第 6 章完成 2027-02-05`（若今天没做完就写实际日期）

**易错点**

- 要点还是自己的话；直接贴报错原文到笔记没问题，但原因要写自己的理解。

#### 节 87　第 6 章验收（20 分钟）

**本节目标**：亲眼看到「重启服务数据还在」，证明持久化生效。

**逐款**

- [ ] **689.** 启动 uvicorn（若未启动），用 `/docs` 发 `POST /todos`，title 填「重启仍在测试」
- [ ] **690.** 记下返回的 id 和 title
- [ ] **691.** 回 uvicorn 窗口按 `Ctrl+C` 停止，再运行 `uvicorn app.main:app --reload` 启动
- [ ] **692.** 访问 `GET /todos`（或 `/docs` 里执行），**确认**刚才那条还在
- [ ] **693.** 进 MySQL 客户端运行 `SELECT id, title FROM todos ORDER BY id DESC LIMIT 3;`，**看到**同一行
- [ ] **694.** 截一张 `/todos` 返回里有「重启仍在测试」的图存 `study\成果\Day34_87.png`（或把 JSON 存 txt）
- [ ] **695.** 在 `notes\问题表.md` 顶部给 85 到 88 打勾
- [ ] **696.** 运行 `exit` 退出 MySQL 客户端

**易错点**

- 如果重启后数据没了：多半是 `create_todo` 没 commit，或连到了别的库（检查 `DATABASE_URL` 里的库名是不是 `appdb`）。

#### 节 88　提交并发给打卡（20 分钟）

**本节目标**：把第 6 章改动提交一次 git，保持「一章一提交」。

**逐款**

- [ ] **697.** 在 `D:\Windows\TaiwanElection` 运行 `git status --short`，看改动清单
- [ ] **698.** **确认** `.env`、`.venv`、`__pycache__`、`dev.db` 不在待提交列表里（`dev.db` 若是 SQLite 练手的，加进 `.gitignore`）
- [ ] **699.** 需要的话往 `.gitignore` 补 `dev.db`、`*.sqlite`；保存后再 `git status --short` 复查
- [ ] **700.** 运行 `git add backend-plan sql notes`（按实际路径；`notes` 在 `backend-plan` 下就写 `backend-plan`）
- [ ] **701.** 运行 `git commit -m "backend: 第 6 章 MySQL与SQLAlchemy"`
- [ ] **702.** 运行 `git log --oneline -3`，**看到**本次提交
- [ ] **703.** 把 commit 号补进 `notes\W2-sqlalchemy.md` 顶部
- [ ] **704.** 若今天除夕没完成：把这 8 款移到 02-22 缓冲日，第 7 章相应顺延，不补课

**易错点**

- git 里的路径都在 `backend-plan/` 下，`git add` 时可以只写 `git add backend-plan`，不要带 `sql/` 这种相对路径除非你就在 `backend-plan` 里。
- 提交前看 `git status` 是唯一防泄漏的办法。

---

# 第7章　注册登录、JWT 与 Redis（第 7 周 · 节 89–108 · 02-08 – 02-12 · 20 节 / 160 款）

> 本章把「用户」接进来：注册存哈希密码 → 登录发 JWT → 接口用依赖验 token → Redis 做缓存、黑名单、限流、降级。
> 本周所有新文件都在 `app/` 下，`sql\` 下只放临时验证脚本；临时脚本第一行统一加 `import sys; sys.path.insert(0, r"D:\Windows\TaiwanElection\backend-plan")`，并在 `backend-plan` 目录运行。

## 第 35 天（02-08）用户与密码

#### 节 89　用户注册接口（20–25 分钟）

**本节目标**：先写注册接口的「壳」：接收用户名密码，返回里不带密码。

**逐款**

- [ ] **705.** 新建 `app\schemas\user.py`，写：

```python
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class UserOut(BaseModel):
    id: int
    username: str

    model_config = {"from_attributes": True}
```

- [ ] **706.** 新建 `app\routers\users.py`，顶部写：

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut

router = APIRouter(prefix="/users", tags=["users"])
```

- [ ] **707.** 写注册路由（password_hash 先占位）：

```python
@router.post("", response_model=UserOut, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists:
        raise HTTPException(400, "用户名已存在")
    user = User(username=payload.username, password_hash="TODO")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
```

- [ ] **708.** 打开 `app\main.py`，加 `from app.routers import users`，并加一行 `app.include_router(users.router)`
- [ ] **709.** 保存，重启 uvicorn（`--reload` 会自动）；刷新 `/docs`，**看到** `users` 分组和 `POST /users`
- [ ] **710.** 在 `/docs` 发 `POST /users`，body 填 `{"username": "alice", "password": "123456"}`，**看到** 201，返回 `{"id": 1, "username": "alice"}`
- [ ] **711.** **确认**返回 JSON 里没有 `password` 或 `password_hash`
- [ ] **712.** 再发同一个用户名一次，**看到** 400「用户名已存在」

**易错点**

- `response_model=UserOut` 会把返回的多余字段过滤掉，所以返回 ORM 的 `user` 对象也不会漏出 `password_hash`。
- `UserOut` 里的 `model_config = {"from_attributes": True}` 让 Pydantic 能从 ORM 对象属性读取字段（v2 默认只认 dict）。
- `APIRouter(prefix="/users")` 配 `@router.post("")`：路径是 `/users`，建议 `""` 不要写成 `"/"`（写成 `/` 会变成 `/users/` 多一个尾斜杠）。

#### 节 90　密码哈希函数（20–25 分钟）

**本节目标**：不用第三方库，用标准库 `secrets` + `hashlib.pbkdf2_hmac` 写「加盐哈希」。

**逐款**

- [ ] **713.** 新建 `app\core\security.py`，顶部写 `import hashlib` 与 `import secrets`
- [ ] **714.** 写函数（5 行）：

```python
def hash_password(pw: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", pw.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()
    return f"{salt}${digest}"
```

- [ ] **715.** 打开 `app\routers\users.py`，把 `password_hash="TODO"` 改成 `password_hash=hash_password(payload.password)`，并在顶部加 `from app.core.security import hash_password`
- [ ] **716.** 保存，用 `/docs` 新注册一个用户 `bob` / `123456`（alice 已存在就换名）
- [ ] **717.** 运行 `docker exec -it pg-mysql mysql -uroot -prootpass appdb -e "SELECT id, username, password_hash FROM users;"`，**看到** `password_hash` 是 `32位hex$64位hex` 的长串，不是明文
- [ ] **718.** 把 bob 的 `password_hash` 复制一行存进 `study\成果\Day35_90.txt`
- [ ] **719.** 在笔记写 1 句：「盐 16 字节随机 → 同一密码每次哈希也不同，防彩虹表」
- [ ] **720.** 保存

**易错点**

- `bytes.fromhex(salt)` 要求 `salt` 是偶数长度十六进制字符串，`token_hex(16)` 生成 32 位 hex，正好 16 字节。
- 200_000 次迭代会让每次注册/登录慢几十到一百多毫秒，这是故意的；别为了快把次数改小。

#### 节 91　校验密码函数（20 分钟）

**本节目标**：会从 `salt$hash` 里拆出盐，重算哈希并用恒定时间比较。

**逐款**

- [ ] **721.** 在 `app\core\security.py` 末尾加：

```python
def verify_password(pw: str, stored: str) -> bool:
    salt, digest = stored.split("$", 1)
    cand = hashlib.pbkdf2_hmac(
        "sha256", pw.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()
    return secrets.compare_digest(cand, digest)
```

- [ ] **722.** 新建 `sql\test_pw.py`，第一行写 `import sys; sys.path.insert(0, r"D:\Windows\TaiwanElection\backend-plan")`
- [ ] **723.** 接着写 `from app.core.security import hash_password, verify_password`；`h = hash_password("123456")`；`print(verify_password("123456", h))`；`print(verify_password("wrong", h))`
- [ ] **724.** 在 `backend-plan` 运行 `python sql\test_pw.py`，**看到** `True` 和 `False`
- [ ] **725.** 在脚本里再写 `print(hash_password("123456"))`，运行两次对比，**看到**两次结果不同（盐不同）
- [ ] **726.** 把两次输出都存进 `study\成果\Day35_91.txt`
- [ ] **727.** 在笔记写 1 句：「校验 = 拆盐 → 重算 → 恒定时间比较」
- [ ] **728.** 保存脚本

**易错点**

- `stored.split("$", 1)` 只切第一个 `$`；不要用 `split("$")` 无脑解包（万一哈希里出现 `$` 会炸，虽然 hex 不会）。
- 比较哈希用 `secrets.compare_digest` 而不是 `==`，防时序攻击（面试也常问）。

#### 节 92　登录接口（20–25 分钟）

**本节目标**：校验用户名密码，成功先返回占位 token，失败返回 401。

**逐款**

- [ ] **729.** 新建 `app\routers\auth.py`，顶部写：

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
```

- [ ] **730.** 写登录路由：

```python
@router.post("/login")
def login(payload: UserCreate, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "用户名或密码错误")
    return {"access_token": "TODO", "token_type": "bearer"}
```

- [ ] **731.** 在 `app\main.py` 里 `from app.routers import auth`，并加 `app.include_router(auth.router)`
- [ ] **732.** 保存，刷新 `/docs`，**看到** `auth` 分组和 `POST /auth/login`
- [ ] **733.** 用 `/docs` 发正确用户名密码（bob / 123456），**看到** 200 和 `{"access_token":"TODO","token_type":"bearer"}`
- [ ] **734.** 用 bob / 错密码，**看到** 401 `{"detail":"用户名或密码错误"}`
- [ ] **735.** 用不存在的用户名 + 任意密码，**看到** 也是 401（不要提示「用户不存在」，防枚举）
- [ ] **736.** 把两次响应码存进 `study\成果\Day35_92.txt`

**易错点**

- 不存在的用户和密码错要返回同一句提示，避免别人试用户名是否存在。
- 拿不到 401 时检查 `verify_password` 有没有返回 True 被 `not` 反转对。

## 第 36 天（02-09）JWT 与登录保护

#### 节 93　生成 JWT（20–25 分钟）

**本节目标**：装 PyJWT，把「用户名写进 token 并签名、带过期时间」做出来。

**逐款**

- [ ] **737.** 运行 `python -m pip install pyjwt`
- [ ] **738.** 打开 `backend-plan\.env`，加两行：`SECRET_KEY=dev-secret-change-me-32-chars-min`、`ACCESS_TOKEN_MINUTES=60`；`.env.example` 同步加上同样两行
- [ ] **739.** 打开 `app\core\config.py`，在 `Settings` 里加两行：`secret_key: str = "dev-secret"` 与 `access_token_minutes: int = 60`
- [ ] **740.** 打开 `app\core\security.py`，顶部加 `import datetime`、`import jwt`、`from app.core.config import settings`
- [ ] **741.** 在文件末尾写：

```python
def create_access_token(sub: str, minutes: int | None = None) -> str:
    minutes = minutes if minutes is not None else settings.access_token_minutes
    payload = {
        "sub": sub,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(minutes=minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")
```

- [ ] **742.** 在 `sql\test_pw.py` 里加 `from app.core.security import create_access_token`、`import jwt`，写 `tok = create_access_token("bob")`、`print(tok)`、`print(jwt.decode(tok, settings.secret_key, algorithms=["HS256"]))`（记得 import settings）
- [ ] **743.** 运行 `python sql\test_pw.py`，**看到**打印的 token 是三段 dot 分开的字符串；decode 输出里有 `sub: 'bob'` 和 `exp: <时间戳>`
- [ ] **744.** 把 token 和 decode 结果贴进 `study\成果\Day36_93.txt`

**易错点**

- `datetime.now()` 不带时区会报错或时间不对；要用 `datetime.now(datetime.timezone.utc)`。
- `.env` 里的变量名 `SECRET_KEY` 对应字段 `secret_key`（大小写不敏感）。
- PyJWT 的 `encode` 需要返回 str（PyJWT 2.x 返回 str），如果不是，`decode` 也能兼容。

#### 节 94　验证 JWT（20 分钟）

**本节目标**：封装 `decode_token`，并实测「改一个字符就验签失败」。

**逐款**

- [ ] **745.** 在 `app\core\security.py` 末尾写：

```python
def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.secret_key, algorithms=["HS256"])
```

- [ ] **746.** 打开 `app\routers\auth.py`，import 里加 `create_access_token`，把 `/login` 返回值改成 `{"access_token": create_access_token(user.username), "token_type": "bearer"}`
- [ ] **747.** 保存，用 `/docs` 登录 bob，**复制**拿到的 `access_token`
- [ ] **748.** 在 `sql\test_pw.py` 里写 `from app.core.security import decode_token`，把刚复制的 token 粘进 `tok = "..."`，`print(decode_token(tok))`
- [ ] **749.** 运行，**看到** payload（sub=bob、exp 时间戳）
- [ ] **750.** 把 token 任意改一个字符（放回 `tok`），再运行，**看到**抛 `jwt.exceptions.InvalidSignatureError`（属于 `jwt.PyJWTError`）
- [ ] **751.** 在 `notes\W3-auth-redis.md` 草稿写：篡改 → `InvalidSignatureError`；过期 → `ExpiredSignatureError`
- [ ] **752.** 把两种异常名与输出存 `study\成果\Day36_94.txt`

**易错点**

- 算法参数要写 `algorithms=["HS256"]`（列表），不写或写错会抛 `InvalidAlgorithmError`。
- 复制 token 时别把引号/换行带进去。

#### 节 95　get_current_user 依赖（25 分钟）

**本节目标**：写一个 FastAPI 依赖：从 `Authorization: Bearer ...` 取 token、验签、查用户。

**逐款**

- [ ] **753.** 新建 `app\core\deps.py`，写：

```python
from fastapi import Depends, Header, HTTPException
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.core.security import decode_token
from app.models.user import User

def get_current_user(
    authorization: str | None = Header(None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "未登录")
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise HTTPException(401, "登录已失效")
    user = db.scalar(select(User).where(User.username == payload.get("sub")))
    if user is None:
        raise HTTPException(401, "用户不存在")
    return user
```

- [ ] **754.** 打开 `app\routers\auth.py`，加 `from app.core.deps import get_current_user`，再加一个接口：

```python
from app.schemas.user import UserOut

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
```

- [ ] **755.** 保存重启，打开 `/docs`，点右上角 `Authorize`，在输入框里填 `Bearer <你的token>`（注意 Bearer 后面一个空格），点 Authorize 确认
- [ ] **756.** 展开 `GET /auth/me` → `Try it out` → `Execute`，**看到** 200，返回 `{"id": ..., "username": "bob"}`
- [ ] **757.** 不带 token 直接调 `/auth/me`，**看到** 401「未登录」
- [ ] **758.** 带一个乱写的 token 调 `/auth/me`，**看到** 401「登录已失效」
- [ ] **759.** 如果报依赖里找不到 `select`/`User`：对照 a 的 import 逐行补齐
- [ ] **760.** 在笔记写 1 句：「`Header(None)` 让 Swagger 的 Authorize 按钮能自动把 token 带进来」

**易错点**

- FastAPI 的 Authorize 填 token 时，Swagger 会自动加 `Bearer ` 前缀吗？——**默认 `HTTPBearer` 才会**；这里我们手写 `Header`，所以在 Authorize 弹窗里要手动填 `Bearer xxx`（或在取 header 时兼容没有 Bearer 的情况，后面可优化）。
- `except jwt.PyJWTError` 能同时接住过期和验签失败两类异常。

#### 节 96　`/auth/me` 与接口保护（20–25 分钟）

**本节目标**：让待办接口都要登录，并且用户只能看到自己的待办。

**逐款**

- [ ] **761.** 打开 `app\routers\todos.py`，顶部加 `from app.core.deps import get_current_user` 与 `from app.models.user import User`
- [ ] **762.** 给 `list_todos` 签名加 `user: User = Depends(get_current_user)`；函数体改成：
  - 先 `obj_list = todo_service.list_todos(db)`
  - 再 `obj_list = [t for t in obj_list if t.user_id == user.id]`
  - 再按 `q` 过滤、按 `skip/limit` 切片
- [ ] **763.** 给 `create_todo` 签名加 `user: User = Depends(get_current_user)`；调用 service 时传 `user_id=user.id`（把 `todo_service.create_todo(db, payload, user_id=user.id)` 的签名同步加上 `user_id: int` 参数，内部 `Todo(..., user_id=user_id)`）
- [ ] **764.** 给 `get_todo`、`update_todo`、`delete_todo` 都加 `user`，并在查到对象后校验 `obj.user_id == user.id`，否则抛 404（不要抛 403，避免泄露「这个 id 存在」）
- [ ] **765.** 保存重启，在 `/docs` 用 alice 的 token 调 `GET /todos`，**看到**只有 alice 的
- [ ] **766.** 用 bob 的 token 调同样接口，**看到**没有 alice 的待办
- [ ] **767.** 不带 token 调 `GET /todos`，**看到** 401
- [ ] **768.** 在 `notes\W3-auth-redis.md` 写 1 句：「多租户隔离 = 每条查询都带 user_id 条件」

**易错点**

- 之前 `test_service.py`、`todos.py` 的 service 调用都要同步改参数，否则会报 `unexpected keyword argument user_id`。
- 只保护「列表」不保护「单条」是常见漏洞，这里四个接口都要加。

## 第 37 天（02-10）Redis 与缓存

#### 节 97　起 Redis 容器（20 分钟）

**本节目标**：Docker 起 Redis 7，能用 `redis-cli` 读写一个键。

**逐款**

- [ ] **769.** 运行 `docker run --name pg-redis -p 6379:6379 -d redis:7`
- [ ] **770.** 运行 `docker ps`，**看到** `pg-redis` 状态 `Up`
- [ ] **771.** 运行 `docker exec -it pg-redis redis-cli ping`，**看到** `PONG`
- [ ] **772.** 运行 `docker exec -it pg-redis redis-cli set testkey hello`，**看到** `OK`
- [ ] **773.** 运行 `docker exec -it pg-redis redis-cli get testkey`，**看到** `hello`
- [ ] **774.** 运行 `docker exec -it pg-redis redis-cli del testkey`，**看到** `(integer) 1`
- [ ] **775.** 打开 `.env` 与 `.env.example`，各加一行 `REDIS_URL=redis://127.0.0.1:6379/0`
- [ ] **776.** 把 `PONG` 与 set/get 输出存 `study\成果\Day37_97.txt`

**易错点**

- 若 6379 端口被占：先 `docker ps` 看有没有旧 redis 容器，`docker stop` 或换个端口（换了要同步改 `.env` 的 REDIS_URL）。
- `docker exec` 每次都是新进程，不会记住上次用的库（0 号库是默认）。

#### 节 98　Python 连 Redis（20–25 分钟）

**本节目标**：装 `redis` 包，封装一个 `r`，会 `set/get/ttl/delete`。

**逐款**

- [ ] **777.** 运行 `python -m pip install redis`
- [ ] **778.** 在 `app\core\config.py` 的 `Settings` 里加 `redis_url: str = "redis://127.0.0.1:6379/0"`
- [ ] **779.** 新建 `app\core\cache.py`，写：

```python
import redis
from app.core.config import settings

r = redis.Redis.from_url(settings.redis_url, decode_responses=True)

def cache_get(key: str):
    return r.get(key)

def cache_set(key: str, value: str, ex: int = 60) -> None:
    r.set(key, value, ex=ex)

def cache_delete(key: str) -> None:
    r.delete(key)
```

- [ ] **780.** 新建 `sql\test_redis.py`（第一行加 sys.path），写 `from app.core.cache import r`，`r.set("k", "v", ex=60)`，`print(r.get("k"))`，`print(r.ttl("k"))`
- [ ] **781.** 运行 `python sql\test_redis.py`，**看到**输出 `v` 和一个 ≤60 的数字
- [ ] **782.** 在脚本里加 `r.delete("k")` 后再 `print(r.get("k"))`，**看到** `None`
- [ ] **783.** 把输出存 `study\成果\Day37_98.txt`
- [ ] **784.** 保存

**易错点**

- `decode_responses=True` 让取出来的是 str 而不是 bytes；不加的话 `print` 出来是 `b'v'`。
- `redis.Redis` 是惰性连接，`from_url` 不报错不代表连上了；第一次 `get` 才会真正连，连不上会抛 `ConnectionError`。

#### 节 99　给单条查询加缓存（20–25 分钟）

**本节目标**：`GET /todos/{id}` 先查 Redis，命中直接回；未命中查库并回填 60 秒。

**逐款**

- [ ] **785.** 在 `app\routers\todos.py` 顶部加 `import json`，并 import `cache_get, cache_set`
- [ ] **786.** 在 `get_todo` 函数开头（查库之前）写：

```python
    cached = cache_get(f"todo:{todo_id}")
    if cached is not None:
        return json.loads(cached)
```

- [ ] **787.** 在 `get_todo` 查到对象之后、return 之前，把返回字典存起来并写缓存：

```python
    data = {"id": obj.id, "title": obj.title, "done": obj.done}
    cache_set(f"todo:{todo_id}", json.dumps(data, ensure_ascii=False), ex=60)
    return data
```

- [ ] **788.** 保存重启 uvicorn（若开着 SQL echo，可临时打开看 SQL）
- [ ] **789.** 连续两次调 `GET /todos/1`（带 token），**看到**第一次 SQL 日志有 `SELECT ... WHERE todos.id = ?`，第二次没有
- [ ] **790.** 运行 `docker exec -it pg-redis redis-cli keys "todo:*"`，**看到** `todo:1` 这样的键
- [ ] **791.** 把第二次「无 SQL」的日志片段贴进 `study\成果\Day37_99.txt`
- [ ] **792.** 保存

**易错点**

- 如果 `cache_get` 返回 None 但你确定写进去了：检查 key 是 `todo:1` 还是 `todo: 1`（多了空格）。
- 缓存里存 JSON 时要 `ensure_ascii=False` 才能存中文（否则变成 `\uXXXX`，也能用但不好读）。
- 如果 `obj` 是 ORM 对象不能直接 `json.dumps`，要先转成 dict（就是步骤 c 的 `data`）。

#### 节 100　写操作让缓存失效（20 分钟）

**本节目标**：改/删待办后删掉缓存键，避免读到旧数据。

**逐款**

- [ ] **793.** 打开 `app\routers\todos.py`，import `cache_delete`
- [ ] **794.** 在 `update_todo` 里 `db.commit()` 之后加 `cache_delete(f"todo:{todo_id}")`
- [ ] **795.** 在 `delete_todo` 里 `db.commit()` 之后加 `cache_delete(f"todo:{todo_id}")`
- [ ] **796.** 保存重启，先 `GET /todos/1` 一次让缓存种上
- [ ] **797.** 用 `PATCH /todos/1` 把 title 改成「缓存失效测试」
- [ ] **798.** 立刻 `GET /todos/1`，**看到**返回的是「缓存失效测试」而不是旧标题
- [ ] **799.** 在笔记写 1 句：「写后删键（Cache Aside）：改完删缓存，下次读再回填」
- [ ] **800.** 把结果存 `study\成果\Day37_100.txt`

**易错点**

- 只删 `todo:{id}` 这一条即可，别把整个库 `flushall`（会把登录黑名单等一起清掉）。
- 顺序：先 `commit()` 成功再删缓存，否则事务失败时缓存被误删（虽然删了也问题不大，但先 commit 更严谨）。

## 第 38 天（02-11）登出黑名单与限流

#### 节 101　登出黑名单（25 分钟）

**本节目标**：JWT 签发后无法撤回，用 Redis 黑名单实现「登出后 token 立即失效」。

**逐款**

- [ ] **801.** 打开 `app\core\security.py`，在 `create_access_token` 的 payload 里加 `"jti": secrets.token_hex(8)`（`secrets` 已导入）
- [ ] **802.** 打开 `app\core\deps.py`，import `cache_get`，在 decode 之后、查用户之前加：

```python
    if cache_get(f"blacklist:{payload.get('jti')}"):
        raise HTTPException(401, "已登出")
```

- [ ] **803.** 打开 `app\routers\auth.py`，加 `import time`、`from fastapi import Header`、`from app.core.config import settings`、`from app.core.security import decode_token`、`from app.core.cache import r`
- [ ] **804.** 加登出接口：

```python
@router.post("/logout")
def logout(user: User = Depends(get_current_user), authorization: str | None = Header(None)):
    token = authorization.split(" ", 1)[1]
    payload = decode_token(token)
    remaining = int(payload["exp"] - time.time())
    if remaining > 0:
        r.set(f"blacklist:{payload.get('jti')}", "1", ex=remaining)
    return {"message": "已登出"}
```

- [ ] **805.** 保存重启，重新登录拿一个新 token（旧的没有 jti，不能用于测试）
- [ ] **806.** 用新 token 调 `GET /auth/me`，**看到** 200
- [ ] **807.** 带同一个 token 调 `POST /auth/logout`，**看到** 200；再调 `GET /auth/me`，**看到** 401「已登出」
- [ ] **808.** 把 3 次响应码与结果存 `study\成果\Day38_101.txt`

**易错点**

- 加 jti 之前签发的旧 token 没有 jti 字段，`payload.get('jti')` 是 None，黑名单查 `blacklist:None` 查不到——不会崩，但旧 token 无法登出；测试前重新登录一次即可。
- `blacklist:{jti}` 的过期时间设为 token 剩余有效期，过期自动删除，不占内存。

#### 节 102　登录限流（20–25 分钟）

**本节目标**：同一用户名 1 分钟内输错 5 次后返回 429。

**逐款**

- [ ] **809.** 打开 `app\routers\auth.py`，import `r`（已有）与 `HTTPException`（已有）
- [ ] **810.** 在 `login` 函数最开头写：

```python
    key = f"login:fail:{payload.username}"
    if int(r.get(key) or 0) >= 5:
        raise HTTPException(429, "尝试太频繁，请稍后再试")
```

- [ ] **811.** 在 `login` 里 `raise HTTPException(401, ...)` 之前加：

```python
        r.incr(key)
        if r.ttl(key) < 0:
            r.expire(key, 60)
```

- [ ] **812.** 在 `login` 成功 `return` 之前加 `r.delete(key)`
- [ ] **813.** 保存重启；新建 `sql\test_limit.py`（第一行 sys.path），用 `httpx` 连发 6 次错密码登录同一用户名：

```python
import httpx
for i in range(6):
    resp = httpx.post("http://127.0.0.1:8000/auth/login",
                      json={"username": "bob", "password": "wrong"})
    print(i + 1, resp.status_code)
```

- [ ] **814.** 运行脚本，**看到**前 5 次 401、第 6 次 429
- [ ] **815.** 运行 `docker exec -it pg-redis redis-cli del "login:fail:bob"` 清掉计数；再登录一次正常账号，**看到** 200
- [ ] **816.** 把 6 次状态码输出存 `study\成果\Day38_102.txt`

**易错点**

- `r.ttl(key)` 对不存在的 key 返回 `-2`，对没有设置过期时间的 key 返回 `-1`；用 `if r.ttl(key) < 0: r.expire(key, 60)` 保证首次失败时设置 60 秒过期（若 key 不存在时先 incr 后 ttl 是 -1，正常）。
- 测试时会把 bob 锁 60 秒，测完记得 `del` 那个 key，不然自己都登不进。

#### 节 103　Redis 降级（20 分钟）

**本节目标**：Redis 挂了接口不能跟着挂——捕获连接异常，降级为直接查库。

**逐款**

- [ ] **817.** 打开 `app\core\cache.py`，加 `import logging` 与 `logger = logging.getLogger(__name__)`
- [ ] **818.** 把 `cache_get` / `cache_set` / `cache_delete` 改成带 try/except：

```python
def cache_get(key: str):
    try:
        return r.get(key)
    except Exception as e:
        logger.warning("cache_get failed: %s", e)
        return None

def cache_set(key: str, value: str, ex: int = 60) -> None:
    try:
        r.set(key, value, ex=ex)
    except Exception as e:
        logger.warning("cache_set failed: %s", e)

def cache_delete(key: str) -> None:
    try:
        r.delete(key)
    except Exception as e:
        logger.warning("cache_delete failed: %s", e)
```

- [ ] **819.** `deps.py` 里查黑名单那一句也改成 try 包一下（或调 `cache_get` 已是安全的，可以不改）；`login` 限流里的 `r.get/incr/expire/delete` 同理：可以保留直连，但建议也加 try（否则 Redis 挂时登录 500 而不是降级）
- [ ] **820.** 保存重启 uvicorn；运行 `docker stop pg-redis` 停掉 Redis
- [ ] **821.** 用 `/docs` 调 `GET /todos/1`（带 token），**看到**仍返回 200 数据
- [ ] **822.** 看 uvicorn 窗口出现 `WARNING ... cache_get failed` 之类日志
- [ ] **823.** 运行 `docker start pg-redis` 恢复 Redis，再调一次接口确认缓存恢复可用
- [ ] **824.** 把现象（含 WARNING 行）存 `study\成果\Day38_103.txt`

**易错点**

- `redis.exceptions.ConnectionError` 是 `Exception` 子类，用 `except Exception` 能接住；更精准可以写 `except redis.RedisError`。
- 登录限流如果直接 `r.get` 没 try，Redis 挂时登录会直接 500——这就是「降级不完整」，做完 c 可以顺手验证一下。

#### 节 104　四个问题的小结（20 分钟）

**本节目标**：能脱口说出密码、JWT、过期、黑名单四件事的原因。

**逐款**

- [ ] **825.** 合上笔记，写第 1 句：密码为什么要加盐（同一密码不同哈希、防彩虹表、泄露一锅端不了）
- [ ] **826.** 写第 2 句：JWT 载荷为什么不能放密码（只是 base64 编码，任何人可解码）
- [ ] **827.** 写第 3 句：access token 为什么要设过期时间（泄露后窗口有限、无法永久用）
- [ ] **828.** 写第 4 句：既然会过期，为什么还需要黑名单（用户主动登出/改密码后要立即失效）
- [ ] **829.** 每句 1–2 行写完，再打开笔记对照，把不准确的地方改掉
- [ ] **830.** 把 4 句贴到 `notes\W3-auth-redis.md` 的要点栏
- [ ] **831.** 哪句写不出就回看 90 / 94 / 101 对应节
- [ ] **832.** 保存

**易错点**

- 不要把「JWT 签名」说成「加密」：签名 = 防篡改，任何人都能读 payload。
- 「过期」和「黑名单」是互补手段，不是二选一。

## 第 39 天（02-12）第 7 章验收

#### 节 105　闭卷写 get_current_user（20 分钟）

**本节目标**：合上 `deps.py`，把鉴权依赖的四步写出来。

**逐款**

- [ ] **833.** 新建 `study\成果\Day39_105.txt`，写上函数名 `def get_current_user(...)` 和两个参数
- [ ] **834.** 写第 1 步：取 `Authorization` 头，缺失或不是 `Bearer ` 开头 → 401
- [ ] **835.** 写第 2 步：切出 token（`split(" ", 1)[1]`）
- [ ] **836.** 写第 3 步：`decode_token` 验签，捕获 `PyJWTError` → 401
- [ ] **837.** 写第 4 步：查黑名单（jti）→ 401；按 sub 查用户 → 没有则 401；返回用户
- [ ] **838.** 对照 `deps.py` 找差异，写在文件底部
- [ ] **839.** 把差异里属于「想不起来」的记进 `notes\问题表.md`
- [ ] **840.** 保存文件

**易错点**

- 容易漏「读 header 失败」的分支；生产代码里每个失败路径都要抛 401 或 403，而不是返回 None。
- 黑名单检查要在 decode 之后（要先拿到 jti）。

#### 节 106　清问题表与第 7 章笔记（20–25 分钟）

**本节目标**：清掉第 7 章卡点，把 `notes\W3-auth-redis.md` 四栏补全。

**逐款**

- [ ] **841.** 打开 `notes\问题表.md`，过一遍第 7 章未解决条目
- [ ] **842.** 挑 1 条重现 → 猜原因 → 改一处 → 重跑；解决标「已解决 + 原因」
- [ ] **843.** 打开 `notes\W3-auth-redis.md`，补「概念要点」：加盐哈希 / JWT 三段 / 黑名单 / 限流 / 降级
- [ ] **844.** 补「可执行片段」：贴 `create_access_token` 或 `get_current_user`
- [ ] **845.** 补「错误与修正」：贴 1 个这章真实报错（如 401 原因）
- [ ] **846.** 补「待搞清的问题」至少 1 条
- [ ] **847.** 保存
- [ ] **848.** 在问题表顶部写 `第 7 章完成 2027-02-12`

**易错点**

- 别把整段代码复制成要点；要点是自己一句话能讲清的。

#### 节 107　第 7 章验收全流程（20–25 分钟）

**本节目标**：用一个脚本或 `/docs` 把「注册→登录→建待办→改缓存→登出」走通。

**逐款**

- [ ] **849.** 新建 `sql\accept_ch3.py`（第一行 sys.path），写 `import httpx, json`，`c = httpx.Client(base_url="http://127.0.0.1:8000")`
- [ ] **850.** 注册新用户：`r = c.post("/users", json={"username": "carol", "password": "123456"})`，打印状态码（201 或 400 已存在）
- [ ] **851.** 登录：`tok = c.post("/auth/login", json={"username": "carol", "password": "123456"}).json()["access_token"]`；写 `h = {"Authorization": f"Bearer {tok}"}`
- [ ] **852.** 建待办：`r = c.post("/todos", headers=h, json={"title": "验收1"})`，打印状态码与 `r.json()`，记下 id
- [ ] **853.** 改待办：`c.patch(f"/todos/{todo_id}", headers=h, json={"title": "验收1-改"})`；立刻 `c.get(f"/todos/{todo_id}", headers=h)`，**确认**拿到新标题
- [ ] **854.** 登出：`c.post("/auth/logout", headers=h)`；再用同一个 `h` 调 `/auth/me`，**确认** 401
- [ ] **855.** 把整段输出存进 `study\成果\Day39_107.txt`
- [ ] **856.** 在 `notes\问题表.md` 顶部给 105 到 108 打勾

**易错点**

- carol 已存在时注册返回 400 属正常，直接去登录即可；或换个用户名。
- 登出后 token 立刻失效，所以 f 之后不能再拿 `h` 做别的测试。

#### 节 108　提交第 7 章（20 分钟）

**本节目标**：把第 7 章改动提交 git，并确认没有密钥进仓库。

**逐款**

- [ ] **857.** 在仓库根运行 `git status --short`，看第 7 章改了哪些文件
- [ ] **858.** **确认** `.env` 不在待提交列表；若在，检查 `.gitignore` 并 `git restore --staged .env`
- [ ] **859.** 运行 `git add backend-plan notes`（按实际路径）
- [ ] **860.** 运行 `git commit -m "backend: 第 7 章 注册登录 JWT Redis"`
- [ ] **861.** 运行 `git log --oneline -3`，**看到**本次提交
- [ ] **862.** 把 commit 号补进 `notes\W3-auth-redis.md` 顶部
- [ ] **863.** 检查 `study\成果\` 里有 101、102、107 的证据文件
- [ ] **864.** 若本周顺延过，在笔记顶部写新日期；第 7 章结束

**易错点**

- 提交前一定查 `.env` 与 `sql\test_*.py` 里有没有硬编码的密码/token；测试 token 过期了也没关系，但密码串不该提交。
- 如果之前 `git add` 过 `.env`，要用 `git rm --cached` 才能彻底移出索引。

---

# 第8章　测试、Docker 与交付（第 8 周 · 节 109–128 · 02-15 – 02-19 · 20 节 / 160 款）

> 本周主线：pytest 把已有功能钉住 → 修受影响的测试 → 隔离测试库 → 覆盖率 → Docker 化 → README → 从零复核 → 清理 → 三连验收 → 结业报告。
> 本周结束时要能对别人说：「`git clone` 下来，照 README 三条命令，起一个带 MySQL + Redis 的 FastAPI 服务，测试全绿」。

## 第 40 天（02-15）pytest 与 TestClient

#### 节 109　pytest 与 TestClient（20–25 分钟）

**本节目标**：装 `pytest` 和 `httpx`，用 `TestClient` 跑通第一个冒烟测试。

**逐款**

- [ ] **865.** 在 `backend-plan` 下运行 `python -m pip install pytest httpx`，看到 Successfully installed 或 already satisfied
- [ ] **866.** 在 `backend-plan` 下新建 `tests` 目录：`New-Item -ItemType Directory tests`，再新建空文件 `tests\__init__.py`
- [ ] **867.** 新建 `tests\conftest.py`，写 `import pytest` 与 `from fastapi.testclient import TestClient`
- [ ] **868.** 在 `conftest.py` 里写 `from app.main import app`
- [ ] **869.** 在 `conftest.py` 里写：

```python
@pytest.fixture
def client():
    return TestClient(app)
```

- [ ] **870.** 新建 `tests\test_smoke.py`，写 `def test_root(client): assert client.get("/").status_code == 200`
- [ ] **871.** 在 `backend-plan` 下运行 `python -m pytest -q`，**看到** `1 passed`
- [ ] **872.** 把 `pytest -q` 输出贴进 `study\成果\Day40_109.txt`

**易错点**

- 在 `backend-plan` 目录下运行 pytest；脚本顶部若 import `app` 失败，看是不是环境变量 `PYTHONPATH` 没包含当前目录——pytest 默认会把当前目录加进 sys.path，通常直接能跑。
- 若 `import pytest` 出现插件冲突警告，不影响 1 passed。

#### 节 110　三个认证测试（20–25 分钟）

**本节目标**：用三个用例钉住「未登录 401、注册 201、错密码 401」，再补一个登录成功用例拿 token。

**逐款**

- [ ] **873.** 新建 `tests\test_auth.py`，顶部写 `import uuid`（后面造唯一用户名用）
- [ ] **874.** 写用例 1：`def test_todos_requires_login(client): assert client.get("/todos").status_code == 401`
- [ ] **875.** 写用例 2：`def test_register(client): u = "t_" + uuid.uuid4().hex[:8]; r = client.post("/users", json={"username": u, "password": "123456"}); assert r.status_code == 201; assert r.json()["username"] == u`
- [ ] **876.** 写用例 3：`def test_login_wrong_password(client): client.post("/users", json={"username": "t2", "password": "123456"}); r = client.post("/auth/login", json={"username": "t2", "password": "wrong"}); assert r.status_code == 401`
- [ ] **877.** 再补一个：注册唯一 `t3_...` 用户 → 正确密码登录 → `assert r.status_code == 200; assert "access_token" in r.json()`
- [ ] **878.** 在 `backend-plan` 运行 `python -m pytest tests/test_auth.py -q`，**看到** 4 passed
- [ ] **879.** 若出现 500：把报错最后 10 行贴进 `notes\问题表.md`（典型：MySQL 没起、alice 的旧数据没 password_hash、`verify_password` 收到 `TODO` 拆 `$` 失败）
- [ ] **880.** 把 `4 passed` 输出贴进 `study\成果\Day40_110.txt`

**易错点**

- 测试用固定用户名 `t1` 跑第二遍会 400「已存在」，所以用 `uuid.uuid4().hex[:8]` 生成唯一名；或每轮前先清 `appdb` 的 `users` 表（113 会统一处理）。
- 之前注册的旧数据 `password_hash` 是 `TODO`，用旧用户登录会抛 `ValueError: not enough values to unpack`——测试里新建用户即可绕开，或手动改掉旧数据。

#### 节 111　三个 CRUD 测试（25 分钟）

**本节目标**：写一个「注册并登录、返回带 Authorization 头的 dict」的 fixture，把 POST/GET/PATCH/DELETE 四条链钉住。

**逐款**

- [ ] **881.** 新建 `tests\test_todos.py`，顶部写：

```python
import uuid
import pytest

@pytest.fixture
def auth_headers(client):
    u = "c_" + uuid.uuid4().hex[:8]
    client.post("/users", json={"username": u, "password": "123456"})
    r = client.post("/auth/login", json={"username": u, "password": "123456"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}
```

- [ ] **882.** 用例 1：`def test_create_todo(client, auth_headers): r = client.post("/todos", json={"title": "t1"}, headers=auth_headers); assert r.status_code == 201; assert "id" in r.json()`
- [ ] **883.** 用例 2（在同一测试或新测试里接续）：创建后 `GET /todos`，**断言**列表里能找到刚创建的 id
- [ ] **884.** **注意**：把用例 1 和 2 合成为一个测试函数 `test_create_then_list`，避免跨测试共享 id（pytest 不保证顺序）
- [ ] **885.** 用例 3：`def test_patch_todo(client, auth_headers):` POST 一个 → 拿 id → `client.patch(f"/todos/{tid}", json={"title": "改过"}, headers=auth_headers)` → `GET /todos/{tid}` → 断言 title 是「改过」
- [ ] **886.** 用例 4：POST 一个 → `DELETE /todos/{tid}` 断言 204 → 再 `GET /todos/{tid}` 断言 404
- [ ] **887.** 运行 `python -m pytest tests/test_todos.py -q`，**看到** 3 passed（若失败多为断言/清理问题，按报错修正）
- [ ] **888.** 记下 `test_todos.py` 的用例数到 `study\成果\Day40_111.txt`

**易错点**

- 用例之间共享固定的 todo id 是坑：用 fixture 现场造数据、现场消费（独立）。
- PATCH 请求体 `TodoUpdate` 里 `title` 是可选的，只传 title 就够。
- 测试会产生测试用户和待办，113 用独立测试库一次性解决污染。

#### 节 112　两个边界测试（20 分钟）

**本节目标**：补「不存在的 id → 404」「过期 token → 401」，并确认总用例数 ≥ 8。

**逐款**

- [ ] **889.** 在 `tests\test_todos.py` 里加：`def test_get_missing_todo(client, auth_headers): assert client.get("/todos/999999", headers=auth_headers).status_code == 404`
- [ ] **890.** 在 `tests\test_auth.py` 里加过期 token 用例，先写 `import time`、`import jwt`、`from app.core.config import settings`
- [ ] **891.** 在用例里造过期 token：`tok = jwt.encode({"sub": "t1", "exp": int(time.time()) - 10}, settings.secret_key, algorithm="HS256")`
- [ ] **892.** `r = client.get("/auth/me", headers={"Authorization": "Bearer " + tok}); assert r.status_code == 401`
- [ ] **893.** 再加一个篡改 token 用例（用合法登录拿 token，改最后 2 个字符，断言 `/auth/me` 得 401）
- [ ] **894.** 运行 `python -m pytest -q`，**确认**总数 ≥ 8 个用例且全 passed
- [ ] **895.** 运行 `python -m pytest --collect-only -q` 把用例清单（`文件::函数名`）存 `study\成果\Day40_112.txt`
- [ ] **896.** 保存所有测试文件

**易错点**

- 过期 token 用 `int(time.time()) - 10` 是「10 秒前过期」；用 `datetime` 也行但用时间戳最省事。
- 篡改最后一个字符可能改到的是 base64 的填充位不改变解码？保险起见改签名段中间的字符，或直接改 payload 段里一个字符，效果更明显。

## 第 41 天（02-16）测试隔离与覆盖率

#### 节 113　测试隔离（25 分钟）

**本节目标**：测试用独立库 `appdb_test`，跑完不影响正式库。

**逐款**

- [ ] **897.** 在 `backend-plan` 下新建 `.env.test`，写一行 `DATABASE_URL=mysql+pymysql://root:rootpass@127.0.0.1:3306/appdb_test`
- [ ] **898.** 进 MySQL 建库：`docker exec -it pg-mysql mysql -uroot -prootpass -e "CREATE DATABASE IF NOT EXISTS appdb_test CHARACTER SET utf8mb4;"`（或进客户端执行 `CREATE DATABASE appdb_test;`）
- [ ] **899.** 改造配置：`app\core\config.py` 的 `Settings` 里把环境变量来源加上 `.env.test`（或更简单——在 `conftest.py` 顶部、import app **之前**写：

```python
import os
os.environ["DATABASE_URL"] = "mysql+pymysql://root:rootpass@127.0.0.1:3306/appdb_test"
```

）
- [ ] **900.** 在 `conftest.py` 里加「每测试前清表」的自动 fixture：

```python
from app.db import engine
from app.models import Base

@pytest.fixture(autouse=True)
def _clean_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
```

- [ ] **901.** 先记录正式库行数：`docker exec -it pg-mysql mysql -uroot -prootpass appdb -e "SELECT COUNT(*) FROM todos;"`
- [ ] **902.** 运行 `python -m pytest -q`，**看到**全 passed
- [ ] **903.** 再记正式库行数，**确认**和 e 一样没变
- [ ] **904.** 把两次行数写进 `study\成果\Day41_113.txt`，并在笔记写 1 句：「测试库 appdb_test 每轮 drop_all/create_all，正式库零污染」

**易错点**

- `os.environ["DATABASE_URL"] = ...` 必须在 `from app.main import app` **之前**执行，因为 settings 是 import 时读取的；写在文件顶部最稳。
- 如果遇到 `pytest` 收集用例时已经建过 engine 的旧配置，清一下 `__pycache__` 或重启终端再跑。
- `drop_all` 删表时若外键顺序报错，检查模型 import 顺序（`app.models.__init__` 里 user、todo 都导入了）。

#### 节 114　覆盖率数字（20 分钟）

**本节目标**：会看 `pytest --cov=app` 的 TOTAL 行和 Missing 行，记下基线数字。

**逐款**

- [ ] **905.** 运行 `python -m pip install pytest-cov`
- [ ] **906.** 运行 `python -m pytest --cov=app -q`，**看到**末尾有 `TOTAL  xx%` 一行
- [ ] **907.** 把 TOTAL 百分比抄进 `notes\W4-test-docker.md` 草稿（例：`基线覆盖率 68%`）
- [ ] **908.** 存带缺失行的报告：`python -m pytest --cov=app --cov-report=term-missing -q > study\成果\Day41_114.txt`
- [ ] **909.** 打开 `Day41_114.txt`，找 `Missing` 列有数字的行（如 `app/core/cache.py  20-26`）
- [ ] **910.** 圈出 1 个「最值得补」的分支或函数（优先选 `cache.py` 降级分支、`auth.py` 限流、`deps.py` 黑名单）
- [ ] **911.** 在笔记写下「下一步补：<文件>:<行号> <哪条分支>」
- [ ] **912.** 继续下一节

**易错点**

- `--cov=app` 里的 `app` 是包名，不是路径；在 `backend-plan` 下运行才找得到。
- PowerShell 里 `>` 重定向会把 stderr 丢掉，pytest 的 `-q` 输出在 stdout，能正常存进文件。

#### 节 115　补一个未覆盖用例（20–25 分钟）

**本节目标**：根据 114 的 Missing 行补 1 个用例，覆盖率数字往上涨。

**逐款**

- [ ] **913.** 打开 114 圈出的那个函数（例：`app/core/cache.py` 的 `cache_get`）
- [ ] **914.** 选 1 个分支写用例，常见选择：① 限流 429（连发 5 次错密码第 6 次应 429）；② 不存在的用户登录 401；③ 管理员不同用户删别人待办得 404
- [ ] **915.** 在对应测试文件里加用例（例：`tests\test_auth.py`）：

```python
def test_login_rate_limited(client):
    u = "r_" + uuid.uuid4().hex[:8]
    client.post("/users", json={"username": u, "password": "123456"})
    for _ in range(5):
        client.post("/auth/login", json={"username": u, "password": "wrong"})
    r = client.post("/auth/login", json={"username": u, "password": "wrong"})
    assert r.status_code == 429
```

- [ ] **916.** 运行 `python -m pytest --cov=app -q`，看该用例是否通过
- [ ] **917.** 若不通过：检查 Redis 是否在跑（`docker ps` 里 pg-redis Up）；检查限流计数 key 是否被清（`docker exec -it pg-redis redis-cli keys "login:fail:*"`）
- [ ] **918.** 用 `--cov-report=term-missing` 再看该行是否不再 Missing，记下新 TOTAL 百分比
- [ ] **919.** 把「x% → y%」写进 `notes\W4-test-docker.md`
- [ ] **920.** 保存测试文件

**易错点**

- 限流测试会往 Redis 里写 `login:fail:r_xxxx`，key 会 60 秒后过期；不碍事，但别在循环里用同一个用户名把别人锁了。
- 覆盖率涨 1–3 个点就是成功，不要为了凑 100% 写无意义断言。

#### 节 116　README 草稿命令段（20 分钟）

**本节目标**：先把 README 里最常用的三条命令写下来（后面 121 再补全八节）。

**逐款**

- [ ] **921.** 打开（或新建）`backend-plan\README.md`
- [ ] **922.** 写标题 `## 本地启动`
- [ ] **923.** 贴 venv 创建与激活两条命令：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

- [ ] **924.** 贴 `pip install -r requirements.txt`（如果还没有 `requirements.txt`，先 `pip freeze > requirements.txt`）
- [ ] **925.** 贴 `uvicorn app.main:app --reload`
- [ ] **926.** 写 `## 运行测试`，贴 `pytest -q`
- [ ] **927.** 写 `## 查看文档`，贴 `http://127.0.0.1:8000/docs`
- [ ] **928.** 保存文件

**易错点**

- PowerShell 激活脚本可能被执行策略拦：报「无法加载文件」时用 `.\.venv\Scripts\python.exe -m pytest -q` 绕过激活。
- `pip freeze` 在 `.venv` 里运行，别把全局环境的一堆包写进去。

## 第 42 天（02-17）Docker 化

#### 节 117　Dockerfile（20–25 分钟）

**本节目标**：把 FastAPI 应用打成一个可运行镜像。

**逐款**

- [ ] **929.** 在 `backend-plan` 下新建 `Dockerfile`
- [ ] **930.** 写 `FROM python:3.12-slim`（与总计划一致；本机 3.13 代码兼容 3.12）
- [ ] **931.** 写 `WORKDIR /app`
- [ ] **932.** 写两行：

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

（国内网络慢，加 `-i` 镜像源；网络好可去掉）

- [ ] **933.** 写 `COPY app ./app`
- [ ] **934.** 写 `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`
- [ ] **935.** 运行 `docker build -t backend-plan .`，**看到**最后一行 `naming to docker.io/library/backend-plan`（或 `exporting ... done`）
- [ ] **936.** 运行 `docker images backend-plan`，**看到**镜像列表里有它

**易错点**

- `requirements.txt` 里太杂会导致镜像很大、构建慢；先只留运行必需：`fastapi uvicorn sqlalchemy pymysql pyjwt redis pydantic-settings`（测试用的 pytest/httpx 可省）。
- 构建时忘在 `backend-plan` 目录，会报 `failed to read dockerfile`。

#### 节 118　docker-compose.yml（25 分钟）

**本节目标**：写出 api + db + redis 三服务编排，db 带 healthcheck，api 等 db 健康再起。

**逐款**

- [ ] **937.** 在 `backend-plan` 下新建 `docker-compose.yml`
- [ ] **938.** 写顶层 `services:`，下面依次写 `api:`、`db:`、`redis:`
- [ ] **939.** `db` 段：

```yaml
  db:
    image: mysql:8
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: appdb
    ports:
      - "3306:3306"
    volumes:
      - db_data:/var/lib/mysql
```

- [ ] **940.** 给 `db` 加（与 `volumes` 同级）：

```yaml
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-uroot", "-prootpass"]
      interval: 5s
      timeout: 5s
      retries: 10
```

- [ ] **941.** `redis` 段：`image: redis:7`、`ports: - "6379:6379"`
- [ ] **942.** `api` 段：

```yaml
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: mysql+pymysql://root:rootpass@db:3306/appdb
      REDIS_URL: redis://redis:6379/0
      SECRET_KEY: dev-secret-change-me-32-chars-min
```

- [ ] **943.** 给 `api` 加 `depends_on`：

```yaml
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started
```

- [ ] **944.** 文件末尾加顶层 `volumes:` 和 `  db_data:`，保存

**易错点**

- `environment` 值里有 `:`（如 `mysql+pymysql://...`）在 YAML 里没问题，但**不能**出现冒号+空格未加引号；URL 里是 `://` 没有空格，安全。
- 容器内连 db 用服务名 `db:3306`（不是 `127.0.0.1`）。
- 缩进一律 2 空格，别混 tab。

#### 节 119　容器里跑通（20–25 分钟）

**本节目标**：`docker compose up -d --build` 后，`/docs` 里能注册登录，全链路在容器里打通。

**逐款**

- [ ] **945.** 先停掉本机的 `pg-mysql`、`pg-redis` 以免 3306/6379 端口冲突：`docker stop pg-mysql pg-redis`
- [ ] **946.** 在 `backend-plan` 运行 `docker compose up -d --build`（首次构建 1–2 分钟）
- [ ] **947.** 等 20–40 秒，运行 `docker compose ps`，**看到**三服务：api Up、db Up (healthy)、redis Up
- [ ] **948.** 浏览器打开 `http://127.0.0.1:8000/docs`，**看到**接口分组（todos、users、auth）
- [ ] **949.** 在 `/docs` 里 `POST /users` 注册一个新用户（如 `dock1` / `123456`），**看到** 201
- [ ] **950.** 登录 `POST /auth/login`，**看到** 200 并拿到 `access_token`
- [ ] **951.** 运行 `docker compose logs api --tail 20`，**确认**没有 Traceback/ERROR
- [ ] **952.** 截一张包含 `/docs` 和登录成功的图存 `study\成果\Day42_119.png`

**易错点**

- 若报 `Connection refused`：多半 api 比 db 先起来——`depends_on` healthcheck 没写对，或 db 还在 `unhealthy`，等 10 秒看 `docker compose ps`。
- 容器里表结构不存在（`Table 'appdb.todos' doesn't exist`）：容器启动不会自动建表，需要把建表逻辑加到启动流程（在 `app/main.py` 启动时 `Base.metadata.create_all(engine)`，或挂初始化 SQL）。最省事：在 `app/main.py` 里 `from app.db import engine, Base` + `from app import models` 后直接调一次 `Base.metadata.create_all(engine)`（放在 `app = FastAPI(...)` 之后）。
- 端口被占：`docker ps` 里有没有别的 8000/3306/6379 容器。

#### 节 120　重启后仍可用（20 分钟）

**本节目标**：`down` 再 `up`，数据还在、服务还可用。

**逐款**

- [ ] **953.** 在 `backend-plan` 运行 `docker compose down`
- [ ] **954.** 等 5 秒，运行 `docker compose up -d`
- [ ] **955.** 等 `docker compose ps` 里 db 变 healthy（api、redis Up）
- [ ] **956.** 打开 `http://127.0.0.1:8000/docs`，不带 token 调 `GET /todos`，**看到** 401（服务活着，只是没登录）
- [ ] **957.** 若 api 报 `Connection refused` 或 `Can't connect to MySQL`：确认 `depends_on` 的 `condition: service_healthy` 生效，`docker compose logs api --tail 30` 看具体报错
- [ ] **958.** 用 119 注册的 `dock1` 登录一次，**确认**登录成功、数据还在（compose 的 `db_data` 卷保住了）
- [ ] **959.** 在笔记写 1 句：「`docker compose up -d` 即可一键起三服务」
- [ ] **960.** 把 `docker compose ps` 输出贴进 `study\成果\Day42_120.txt`

**易错点**

- `docker compose down` 默认不删卷（`-v` 才会删）；别顺手加 `-v`，否则数据没了。
- api 容器重启后镜像用的还是旧代码：改了代码要 `docker compose up -d --build`。

## 第 43 天（02-18）README 与清理

#### 节 121　README 八节（25 分钟）

**本节目标**：把 README 补成八节，别人照它就能跑起来。

**逐款**

- [ ] **961.** 在 `README.md` 写 `## 项目简介`（2–3 句：做什么、给谁用）
- [ ] **962.** 写 `## 架构图`（ASCII 框：客户端 → FastAPI 路由 → service → MySQL / Redis）
- [ ] **963.** 写 `## 数据流`（3–4 句：请求怎么走、token 怎么验、缓存怎么命中）
- [ ] **964.** 写 `## 目录结构`（贴 `tree -L 2` 或手写简化版）
- [ ] **965.** 写 `## 环境变量`（列表：`DATABASE_URL`、`REDIS_URL`、`SECRET_KEY`、`ACCESS_TOKEN_MINUTES`）
- [ ] **966.** 写 `## API 列表`（表格：方法 | 路径 | 说明 | 是否需要登录），至少覆盖 8 个接口：

| 方法 | 路径 | 说明 | 登录 |
| --- | --- | --- | --- |
| POST | /users | 注册 | 否 |
| POST | /auth/login | 登录拿 token | 否 |
| GET | /auth/me | 当前用户 | 是 |
| POST | /auth/logout | 登出（黑名单） | 是 |
| GET | /todos | 列表（分页/搜索） | 是 |
| POST | /todos | 新建 | 是 |
| GET | /todos/{id} | 单条（走缓存） | 是 |
| PATCH | /todos/{id} | 修改 | 是 |
| DELETE | /todos/{id} | 删除 | 是 |

- [ ] **967.** 检查 116 写的「本地启动」「运行测试」「查看文档」三节还在
- [ ] **968.** 保存，数一遍 `## ` 一级小节一共 8 节

**易错点**

- 八节 = 简介 / 架构图 / 数据流 / 目录结构 / 本地启动+测试+查看文档（算一节还是三节？按总计划：把 116 的三小节视为「快速开始」合并说明即可）。**验收口径**：README 里包含这 8 个主题即可，标题不必死抠。
- API 列表别漏 `/todos/{id}` 那三个方法。

#### 节 122　按 README 从零复核（25 分钟）

**本节目标**：复制一份干净目录，只照 README 抄命令，把 README 里缺漏的地方补出来。

**逐款**

- [ ] **969.** 复制 `backend-plan` 到临时目录 `C:\Temp\backend-check`（不带 `.venv`）：

```powershell
robocopy backend-plan C:\Temp\backend-check /E /XD .venv __pycache__ .pytest_cache
```

- [ ] **970.** 新开一个 PowerShell 窗口，`cd C:\Temp\backend-check`
- [ ] **971.** 只照 README 抄命令，**不凭记忆**；抄一条看一条
- [ ] **972.** 建 venv → 装依赖 → 起服务，三条命令依次来
- [ ] **973.** 打开 `http://127.0.0.1:8000/docs`，能打开即过第一步
- [ ] **974.** 若某条命令不工作：记下现象，回 `backend-plan\README.md` 补一句说明
- [ ] **975.** 把补出的缺漏列成 ≤3 条清单
- [ ] **976.** 清单贴进 `study\成果\Day43_122.txt`，临时目录可留到最后删

**易错点**

- 这一步**最容易发现漏写「激活后要 `pip install` 什么」或「要建 `.env`」**；发现就补 README，别只记心里。
- 如果 README 让你 `pip install -r requirements.txt` 但文件里混进了本机路径包，复制目录后可能装不上——提前检查。

#### 节 123　清理（20 分钟）

**本节目标**：删调试痕迹与残留代码，整理 `.gitignore`，确认测试仍绿。

**逐款**

- [ ] **977.** 在 `backend-plan` 全局搜 `TODO` 与 `print(`：`Get-ChildItem -Recurse app -Include *.py | Select-String "TODO|print\("`
- [ ] **978.** 删掉或注释掉调试用的 `print`、临时 `TODO` 占位
- [ ] **979.** 删掉注释掉的大段旧代码（如内存版 `_TODOS` 残留整段）
- [ ] **980.** 打开 `.gitignore` 确认含 `.env`、`.venv/`、`__pycache__/`，再补 `.pytest_cache/`、`*.db`、`.env.test`
- [ ] **981.** 运行 `git status` 看有没有不该提交的文件（如 `dev.db`、截图）
- [ ] **982.** 运行 `python -m pytest -q`，**确认**清理没弄坏测试、仍全 passed
- [ ] **983.** 把清理掉的内容写 1–2 句进 `notes\W4-test-docker.md`
- [ ] **984.** 保存

**易错点**

- 删 `print` 时别把日志 `logger.warning` 一起删了。
- 清理后没跑测试 = 白清理（可能删错行）。

#### 节 124　证据归档（20 分钟）

**本节目标**：把三张验收截图归到 `study\成果`，命名规范可追溯。

**逐款**

- [ ] **985.** 截一张 `/docs` 首页的图（能看到全部接口分组），存 `study\成果\`，命名 `Day20_验收_docs.png`
- [ ] **986.** 截一张 `docker compose ps` 三服务 Up/healthy 的图，存 `study\成果\Day20_验收_compose.png`
- [ ] **987.** 截一张 `pytest -q` 全绿的终端图，存 `study\成果\Day20_验收_pytest.png`
- [ ] **988.** 检查 119 的 `Day42_119.png` 在 `study\成果\` 里
- [ ] **989.** 打开 `study\成果\` 列一遍文件：`Get-ChildItem study\成果 | Select-Object Name`（在仓库根运行）
- [ ] **990.** 缺哪张补哪张（截图可以直接用 `Win + Shift + S`）
- [ ] **991.** 确认三张图里至少都能看清字
- [ ] **992.** 保存收工

**易错点**

- 截图别只截浏览器标签，要把 `/docs` 接口列表、`compose ps` 状态、`passed` 行截进去。
- 文件名按规范写，后面结业报告要引用。

## 第 44 天（02-19）第 8 章总验收（缓冲日 02-22）

#### 节 125　验收一：一键启动（20 分钟）

**本节目标**：从零 `down` 再 `up -d`，2 分钟内 `/docs` 可访问、接口可用。

**逐款**

- [ ] **993.** 在 `backend-plan` 运行 `docker compose down`
- [ ] **994.** 运行 `docker compose up -d`
- [ ] **995.** 等 `docker compose ps` 里 db 变 healthy（`docker compose ps` 可重复执行）
- [ ] **996.** 浏览器打开 `http://127.0.0.1:8000/docs`
- [ ] **997.** 调一个接口（登录拿 token 后调 `GET /todos`）确认可用
- [ ] **998.** 若 2 分钟内没起来：`docker compose logs api --tail 30` 看原因（常见：db 未健康 api 已启动、端口占用）
- [ ] **999.** 在 `notes\问题表.md` 记录「验收一 通过/不通过 + 原因」
- [ ] **1000.** 保存

**易错点**

- 验收前别用本机 `uvicorn --reload` 占着 8000，会与 api 容器冲突。
- 如果 db 一直 `unhealthy`：进容器看 `docker logs <db容器名>`（`docker compose ps` 能查到容器名）。

#### 节 126　验收二：测试全绿（20 分钟）

**本节目标**：`pytest -q` 全 passed、0 failed，记下用例数与覆盖率。

**逐款**

- [ ] **1001.** 在 `backend-plan` 运行 `python -m pytest -q`
- [ ] **1002.** **确认**全部 passed、0 failed / 0 error
- [ ] **1003.** 数总用例数，记到 `study\成果\Day44_126.txt`
- [ ] **1004.** 运行 `python -m pytest --cov=app -q`，记下 TOTAL 覆盖率数字
- [ ] **1005.** 与 114 的基线数字对比（应不低），差距写进笔记
- [ ] **1006.** 若失败：看第一个失败断言并修（十有八九是 113 的隔离没生效连到正式库了）
- [ ] **1007.** 在 `notes\问题表.md` 顶部给 125 到 128 打勾
- [ ] **1008.** 保存

**易错点**

- 测试依赖 pg-mysql / pg-redis 容器时，先确认它们还在跑（119 停过）；pytest 连的 `appdb_test` 在 `pg-mysql` 里。
- 如果 119 之后一直用 compose 的 db 容器，`appdb_test` 建在 compose 的 db 里，connect 地址仍是 127.0.0.1:3306（端口映射一致），一样能连。

#### 节 127　验收三：60 秒架构口述（20 分钟）

**本节目标**：不背稿，看着 3 行骨架讲 60 秒，讲清接入层/业务层/存储层与缓存读写路径。

**逐款**

- [ ] **1009.** 写 3 行骨架：接入层（路由 + 认证依赖）、业务层（service）、存储层（MySQL + Redis）
- [ ] **1010.** 补一句：缓存读路径（先 Redis，未命中查库回填）
- [ ] **1011.** 补一句：写路径（写库后删缓存）
- [ ] **1012.** 看着骨架，开手机录音说 60 秒
- [ ] **1013.** 回听一次，记最多 2 处说不顺的地方
- [ ] **1014.** 再说一遍（第二遍通常就顺了）
- [ ] **1015.** 把录音要点（或文字稿 ≤200 字）存进 `study\成果\Day44_127.txt`
- [ ] **1016.** 收尾

**易错点**

- 只说结构不报流水账；「60 秒」别拖成 3 分钟。
- 说完检查自己有没有把 JWT 说成加密、把 Redis 说成数据库。

#### 节 128　寒假结业（25 分钟）

**本节目标**：写结业报告并做第2编最后一次提交，给寒假画句号。

**逐款**

- [ ] **1017.** 新建 `study\成果\寒假结业报告.md`
- [ ] **1018.** 写「做了什么」：3–5 条（项目名、接口数、测试数、覆盖率、Docker 三服务）
- [ ] **1019.** 写「数字」：用例数 / 覆盖率 / 接口数 / 一次全新启动耗时（用手机秒表从 `up -d` 到 `/docs` 打开）
- [ ] **1020.** 写「3 个坑」：每坑一句现象 + 一句怎么修的（从 `notes\问题表.md` 里已解决条目挑）
- [ ] **1021.** 写「还没解决的」：问题表剩余条目（≤3 条）
- [ ] **1022.** 在仓库根运行 `git add backend-plan notes study` 并 `git commit -m "backend: 寒假冲刺结业（作品一）"`
- [ ] **1023.** 运行 `git log --oneline -1` 确认本次提交在
- [ ] **1024.** 在 `notes\问题表.md` 顶部写「第2编完成 2027-02-19」，第2编结束

**易错点**

- `git add` 时 `study\成果\` 里的截图可以提交（证据），但 `.env`、`.venv` 不能。
- 结业报告里的数字必须来自实际输出，别凭印象写。

---

# 附录 A　第2编成果清单（节128 结业时逐项对勾）

- [ ] `backend-plan\` 整个项目：`app/`（main、db、routers、services、schemas、models、core）、`tests/`、`sql/`、`Dockerfile`、`docker-compose.yml`、`requirements.txt`、`README.md`、`.env.example`
- [ ] 接口 ≥ 10 个：`POST /users`、`POST /auth/login`、`GET /auth/me`、`POST /auth/logout`、`GET /todos`、`POST /todos`、`GET /todos/{id}`、`PATCH /todos/{id}`、`DELETE /todos/{id}`、`GET /todos/db-ping`（调试可删）
- [ ] 测试 ≥ 8 个用例且全绿，覆盖率记了数字
- [ ] `docker compose up -d` 一键起 api + db + redis，`/docs` 可访问
- [ ] `README.md` 含 8 个主题：简介 / 架构图 / 数据流 / 目录结构 / 快速开始 / 环境变量 / API 列表 / 测试命令
- [ ] `notes\问题表.md` 顶部有「第2编完成 2027-02-19」
- [ ] `study\成果\` 里有 `Day44_验收_docs.png`、`Day44_验收_compose.png`、`Day44_验收_pytest.png`、`寒假结业报告.md`
- [ ] 最后一次 git 提交信息为「backend: 寒假冲刺结业（作品一）」

# 附录 B　第2编常见报错速查（按错过的次数排）

| 报错 | 多半原因 | 去哪看 |
| --- | --- | --- |
| `VARCHAR requires a length` | SQLAlchemy 写了 `Mapped[str]` 没给 `String(100)` | 77 |
| `ModuleNotFoundError: No module named 'app'` | 运行目录不对 / 脚本 sys.path 没加 `backend-plan` | 79 |
| `Access denied for user 'root'` | 密码不对 / 容器没起来 / compose 里连了旧容器 | 73、118 |
| `Can't connect to MySQL server` | db 还没 healthy，api 先起来了 | 118、120 |
| `Table 'appdb.todos' doesn't exist` | 容器启动没建表（main.py 没调 create_all） | 119 |
| `InvalidSignatureError` | token 被改 / SECRET_KEY 不一致 | 94 |
| `ExpiredSignatureError` | token 过期了（ACCESS_TOKEN_MINUTES 到了） | 94、95 |
| 401「登录已失效」 | 同上；或登录后 SECRET_KEY 变了（重启换了 .env） | 95 |
| 429「尝试太频繁」 | `login:fail:{username}` 计数 ≥ 5 | 102 |
| `ValueError: not enough values to unpack` | 旧用户密码哈希是占位 `TODO`，拆 `$` 失败 | 110 |
| `RuntimeError: Event loop is closed` | Windows 上 httpx 异步测试的已知问题，改用 TestClient 同步测 | 109 |
| `port is already allocated` | 3306/6379/8000 被本机或旧容器占 | 73 |
| compose 起不来 `api` 一直重启 | `docker compose logs api --tail 30` 看 Traceback | 119 |
| 中文乱码 | 客户端没加 `--default-character-set=utf8mb4` | 75 |
| `ServiceUnavailable` 类缓存异常 | Redis 不在跑 | 98、103 |

# 附录 C　和总计划、旧计划的关系

| 文件 | 作用 |
| --- | --- |
| `Python后端开发学习计划_重启版.md` | 总计划（3 编 12 章 224 节 1792 款），节号与本文件一一对应；本文件是第2编（第 5–8 章，节 49–128）的展开 |
| `Python后端开发学习计划_第2编_详细版.md`（本文件） | 第2编详细版：每款给命令、代码、验收判据 |
| `Python后端开发学习计划_第1编_详细版.md` | 第1编 Python 基础详细版（节 1–48） |
| `Python后端开发学习计划_第3编`（暂未出详细版） | 第 9–12 章按总计划逐款执行 |
| `Python後端開發學習總計劃.md` | 旧计划（已归档，仅查术语对照，不再按它排期） |
| `00_总路线图_学完能做什么.md` | 学习资料索引，含本文件入口 |

**时间不够怎么办（第2编专用规则）**

- 某节 20–25 分钟做不完：只做款 1–6，款 7–8（存档/打勾）留到当天最后统一补；仍做不完就记进问题表，第二天从断点继续，不从头重做。
- 某天整块没空：把这一天 4 节整体挪到 `02-22` 缓冲日；缓冲日也不够就跳过「易错点复查类」的节（85、105、123），直接进下一章，**不要**跳过代码类节。
- 任何一节超过 40 分钟没搞定：停下来记下「卡在哪一款」和报错原文，发给 AI 只问这一款，别让一个卡点吃掉整天。

> 第2编详细版 · 全文完（共 4 章 80 节 640 款，节 49–128，款 385–1024，已与 `Python后端开发学习计划_重启版.md` 第2编逐节对齐）
