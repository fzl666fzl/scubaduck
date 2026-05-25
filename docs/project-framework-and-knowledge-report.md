# ScubaDuck Local 项目整体框架与知识点报告

本文面向刚接触 Web 开发、数据库和 Python 项目的同学。目标不是只列目录，而是把这个项目“为什么这样拆”“每个文件负责什么”“请求从浏览器到数据库再回到页面发生了什么”“需要掌握哪些知识点”讲清楚。

项目路径：

```text
D:\creat\ScubaDuck
```

核心结论：ScubaDuck Local 是一个本地数据浏览器。用户指定一个 DuckDB 或 Parquet 数据文件，启动 Flask 服务后，就可以在浏览器中查看表结构、预览数据、执行只读 SQL、做简单聚合分析和时间序列图表。

## 1. 项目一句话介绍

ScubaDuck Local 是一个用 Python、Flask、DuckDB 和原生 HTML/CSS/JavaScript 写成的小型本地数据探索工具。

更直白地说：

1. 你有一个本地数据文件，比如 `examples/events.parquet`。
2. 你把这个文件路径放到环境变量 `SCUBADUCK_DB` 里。
3. 你启动 Flask 服务。
4. 浏览器打开 `http://127.0.0.1:5000`。
5. 页面会显示数据表、字段、样例行。
6. 你可以运行查询、聚合统计、时间序列分析。

它不是一个复杂的商业系统，也不是多人在线平台，而是一个适合学习和面试展示的本地数据工具。

## 2. 这个项目能做什么

根据当前代码，项目已经支持以下功能：

| 功能 | 用户看到的效果 | 背后涉及的模块 |
| --- | --- | --- |
| 读取数据源 | 加载 `.duckdb`、`.ddb`、`.parquet`、`.pq` 文件 | `data.py` |
| 查看表结构 | 左侧显示表名和字段名、字段类型 | `data.py`、`server.py`、`app.js` |
| 预览样例数据 | 页面展示前 100 行左右的数据表格 | `data.py`、`server.py`、`app.js` |
| 执行只读 SQL | 用户在 SQL 框里写 `select` 查询 | `safety.py`、`data.py`、`server.py` |
| 聚合分析 | 选择 count、sum、avg、min、max 等聚合函数 | `query.py`、`server.py` |
| 时间序列分析 | 按 minute/hour/day/week/month 对时间字段分桶 | `query.py`、`app.js` |
| SVG 折线图 | 时间序列结果会被画成简单折线图 | `app.js` |
| 错误提示 | 数据源缺失、SQL 不安全、查询失败时返回 JSON 错误 | `server.py` |
| 自动化测试 | 使用 pytest 验证核心逻辑 | `tests/` |

## 3. 技术栈总览

这个项目技术栈很克制，适合学习：

| 技术 | 在项目中的用途 | 小白理解 |
| --- | --- | --- |
| Python 3.10+ | 后端语言 | 写服务器逻辑、调用数据库、处理数据 |
| Flask | Web 框架 | 接收浏览器请求，返回页面或 JSON |
| DuckDB | 分析型数据库引擎 | 读取 DuckDB/Parquet 文件并执行 SQL |
| sqlparse | SQL 解析辅助库 | 帮助判断 SQL 是否安全 |
| pytest | 测试框架 | 自动验证功能是否正确 |
| HTML | 页面结构 | 定义页面有哪些区域和表单 |
| CSS | 页面样式 | 控制布局、颜色、响应式显示 |
| JavaScript | 前端交互 | 调 API、渲染表格、画 SVG 图 |
| SVG | 矢量图形 | 不依赖图表库，直接画折线图 |

## 4. 项目目录结构

当前主要文件结构如下：

```text
D:\creat\ScubaDuck
├── README.md
├── pyproject.toml
├── docs\
│   ├── project-framework-and-knowledge-report.md
│   └── superpowers\
│       ├── plans\
│       └── specs\
├── examples\
│   ├── create_example_data.py
│   └── events.parquet
├── scubaduck_local\
│   ├── __init__.py
│   ├── data.py
│   ├── query.py
│   ├── safety.py
│   ├── server.py
│   ├── static\
│   │   ├── app.js
│   │   └── styles.css
│   └── templates\
│       └── index.html
├── tests\
│   ├── conftest.py
│   ├── test_data.py
│   ├── test_examples.py
│   ├── test_package.py
│   ├── test_query.py
│   ├── test_safety.py
│   └── test_server.py
└── upstream\
```

各目录作用：

| 路径 | 作用 |
| --- | --- |
| `README.md` | 给使用者看的快速说明，包含安装、运行、测试命令 |
| `pyproject.toml` | Python 项目配置，声明包名、依赖、测试路径 |
| `docs/` | 文档、设计说明、实现计划和本报告 |
| `examples/` | 示例数据生成脚本和生成后的 Parquet 数据 |
| `scubaduck_local/` | 项目的真正业务代码 |
| `scubaduck_local/static/` | 浏览器加载的 CSS 和 JavaScript |
| `scubaduck_local/templates/` | Flask 渲染的 HTML 模板 |
| `tests/` | 自动化测试代码 |
| `upstream/` | 上游 ScubaDuck 项目的参考代码，本项目不直接依赖它 |

## 5. 运行方式

第一次使用，先安装依赖并生成示例数据：

```powershell
Set-Location D:\creat\ScubaDuck
python -m pip install -e ".[dev]"
python .\examples\create_example_data.py
```

启动本地 Web 服务：

```powershell
Set-Location D:\creat\ScubaDuck
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
python -m flask --app scubaduck_local.server run --debug
```

浏览器打开：

```text
http://127.0.0.1:5000
```

运行测试：

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

为什么推荐 `python -m flask` 和 `python -m pytest`：

有些电脑上可能同时装了多个 Python，比如系统 Python、Anaconda、虚拟环境 Python。直接敲 `flask` 或 `pytest` 可能会调用到另一个环境里的命令。`python -m flask` 的好处是明确用当前这个 `python` 对应的环境来运行 Flask。

## 6. 整体架构图

下面是项目的请求流：

```mermaid
flowchart LR
    User["用户浏览器"] --> HTML["Flask 返回 index.html"]
    HTML --> JS["浏览器加载 app.js"]
    JS --> SchemaAPI["GET /api/schema"]
    JS --> SampleAPI["GET /api/sample"]
    JS --> QueryAPI["POST /api/query"]
    JS --> AggAPI["POST /api/aggregate"]
    JS --> TsAPI["POST /api/timeseries"]

    SchemaAPI --> Server["server.py"]
    SampleAPI --> Server
    QueryAPI --> Server
    AggAPI --> Server
    TsAPI --> Server

    Server --> Data["data.py 数据访问层"]
    Server --> Safety["safety.py SQL 安全检查"]
    Server --> QueryBuilder["query.py 查询构造器"]

    Safety --> Data
    QueryBuilder --> Data
    Data --> DuckDB["DuckDB 引擎"]
    DuckDB --> Source["DuckDB 文件或 Parquet 文件"]
    Source --> DuckDB
    DuckDB --> Data
    Data --> Server
    Server --> JS
    JS --> Page["渲染表格和 SVG 图表"]
```

这张图可以这样理解：

1. 浏览器先访问 `/`，拿到 HTML 页面。
2. HTML 页面加载 `app.js`。
3. `app.js` 用 `fetch` 请求后端 API。
4. Flask 的 `server.py` 接收请求。
5. 如果是自由 SQL，请先经过 `safety.py` 安全检查。
6. 如果是聚合或时间序列，请由 `query.py` 生成 SQL。
7. `data.py` 负责连接 DuckDB 并执行 SQL。
8. DuckDB 读取本地数据文件。
9. 查询结果转成 JSON 返回给浏览器。
10. 前端把 JSON 渲染成表格或 SVG 折线图。

## 7. 后端分层设计

后端主要分成四层：

| 层级 | 文件 | 职责 |
| --- | --- | --- |
| Web 接口层 | `server.py` | 定义 Flask 路由、读取请求、返回 JSON、处理错误 |
| 数据访问层 | `data.py` | 判断数据源类型、连接 DuckDB、读取 schema、执行查询 |
| 查询构造层 | `query.py` | 根据表单参数生成聚合 SQL 和时间序列 SQL |
| 安全检查层 | `safety.py` | 限制自由 SQL，只允许安全的只读查询 |

这种拆分的好处：

1. `server.py` 不需要知道 DuckDB 细节。
2. `data.py` 不需要知道页面按钮怎么设计。
3. `query.py` 可以单独测试 SQL 拼接是否正确。
4. `safety.py` 可以单独测试危险 SQL 是否被拦截。
5. 每个文件职责单一，适合小项目学习。

## 8. `pyproject.toml` 说明

文件路径：

```text
D:\creat\ScubaDuck\pyproject.toml
```

它是 Python 项目的配置文件，主要定义：

```toml
[project]
name = "scubaduck-local"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
  "duckdb>=1.1",
  "Flask>=3.0",
  "sqlparse>=0.5",
]
```

含义：

| 配置 | 含义 |
| --- | --- |
| `name` | Python 包名 |
| `version` | 当前版本号 |
| `requires-python` | Python 版本要求 |
| `dependencies` | 运行项目必须安装的依赖 |
| `dev` | 开发和测试时额外需要的依赖 |
| `testpaths` | pytest 默认从 `tests` 目录找测试 |
| `pythonpath` | 让测试可以直接导入当前项目源码 |

## 9. `__init__.py` 说明

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\__init__.py
```

内容很简单：

```python
"""Local ScubaDuck-inspired data explorer."""

__version__ = "0.1.0"
```

它有两个作用：

1. 告诉 Python：`scubaduck_local` 是一个可以导入的包。
2. 提供 `__version__`，方便测试和之后发布版本。

对应测试在：

```text
D:\creat\ScubaDuck\tests\test_package.py
```

测试会验证：

1. 能不能成功 `import scubaduck_local`。
2. `__version__` 是否是非空字符串。

## 10. `server.py`：Flask Web 接口层

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\server.py
```

这是后端入口。运行命令：

```powershell
python -m flask --app scubaduck_local.server run --debug
```

Flask 会导入 `scubaduck_local.server`，找到里面的 `app` 对象：

```python
app = create_app()
```

### 10.1 应用工厂 `create_app`

`create_app(config=None)` 是 Flask 常见写法，叫应用工厂。

为什么不用直接全局写死配置？

因为测试时可以传入不同配置：

```python
app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
```

这样测试不依赖真实环境变量，也不会污染本机配置。

### 10.2 数据源配置

`server.py` 通过下面逻辑找数据源：

1. 优先看 Flask 配置里的 `SCUBADUCK_DB`。
2. 如果没有，再看系统环境变量 `SCUBADUCK_DB`。
3. 如果都没有，就返回错误。

这就是为什么运行前要设置：

```powershell
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
```

### 10.3 每个请求一个数据仓库对象

`get_store()` 会把 `ScubaDuckDataStore` 放到 Flask 的 `g` 对象里。

小白理解：

`g` 可以看成“当前这一次请求的小背包”。请求开始时放入数据库连接，请求结束时关闭连接。

对应关闭逻辑：

```python
@app.teardown_appcontext
def close_store(...)
```

好处：

1. 不把连接永久挂在全局变量里。
2. 请求结束后自动释放资源。
3. 测试时可以验证连接确实关闭。

### 10.4 API 路由

当前后端 API：

| 路由 | 方法 | 作用 |
| --- | --- | --- |
| `/` | GET | 返回主页面 |
| `/api/schema` | GET | 返回数据源、表、字段信息 |
| `/api/sample?table=data&limit=100` | GET | 返回某张表的样例行 |
| `/api/query` | POST | 执行用户输入的只读 SQL |
| `/api/aggregate` | POST | 根据表单参数执行聚合查询 |
| `/api/timeseries` | POST | 根据表单参数执行时间序列查询 |

### 10.5 错误处理

`server.py` 定义了统一的 JSON 错误处理：

```json
{
  "error": "短错误信息",
  "detail": "更具体的原因"
}
```

例如：

| 异常 | 返回含义 |
| --- | --- |
| `ApiError` | 参数缺失、环境变量没设置 |
| `DataSourceError` | 数据源文件不存在或类型不支持 |
| `ReadOnlySqlError` | SQL 不安全 |
| `QueryBuildError` | 聚合或时间序列参数不合法 |
| `duckdb.Error` | DuckDB 执行 SQL 失败 |

这比直接把 Python 报错堆栈丢给浏览器更友好。

## 11. `data.py`：数据访问层

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\data.py
```

这是项目连接 DuckDB、读取数据、执行查询的核心文件。

### 11.1 支持的数据类型

代码定义：

```python
_DUCKDB_SUFFIXES = {".duckdb", ".ddb"}
_PARQUET_SUFFIXES = {".parquet", ".pq"}
```

也就是说：

| 文件后缀 | 处理方式 |
| --- | --- |
| `.duckdb` | 作为 DuckDB 数据库文件打开 |
| `.ddb` | 作为 DuckDB 数据库文件打开 |
| `.parquet` | 注册为 DuckDB 内存视图 |
| `.pq` | 注册为 DuckDB 内存视图 |

### 11.2 数据源检测

`_detect_kind(path)` 负责根据后缀判断类型。

如果文件后缀不在支持列表中，会抛出：

```python
DataSourceError
```

这样可以让用户明确知道：不是所有文件都能直接打开。

### 11.3 DuckDB 文件连接

如果是 DuckDB 文件：

```python
duckdb.connect(str(self.source_path), read_only=True)
```

注意 `read_only=True`。

含义：

1. 后端以只读方式打开 DuckDB 文件。
2. 即使后续出现错误，也更不容易修改原始数据库文件。
3. 这和项目定位一致：本项目是数据浏览器，不是数据编辑器。

### 11.4 Parquet 文件连接

如果是 Parquet 文件：

```python
con = duckdb.connect(":memory:")
con.execute('create view "data" as select * from read_parquet(...)')
```

小白理解：

1. DuckDB 启动一个内存数据库。
2. 它不把 Parquet 文件复制进来。
3. 它创建一个叫 `data` 的视图。
4. 用户写 SQL 时可以把 Parquet 当成一张表：

```sql
select * from data
```

为什么表名叫 `data`：

单个 Parquet 文件本身没有“表名”这个概念。项目统一把它注册成 `data`，这样前端和用户都好理解。

### 11.5 表结构读取

`schema()` 返回结构类似：

```json
{
  "source": {
    "path": "D:\\creat\\ScubaDuck\\examples\\events.parquet",
    "kind": "parquet"
  },
  "tables": [
    {
      "name": "data",
      "columns": [
        {"name": "id", "type": "BIGINT", "is_time": false},
        {"name": "created_at", "type": "TIMESTAMP", "is_time": true}
      ]
    }
  ]
}
```

其中 `is_time` 是给前端用的。前端的时间序列表单只应该列出日期或时间字段。

### 11.6 样例数据

`sample_table(table, limit=100)` 会生成：

```sql
select * from "data" limit 100
```

这里表名被双引号包住，是为了防止表名里有特殊字符，也能降低 SQL 注入风险。

### 11.7 自由 SQL 执行

`run_sql(sql, limit=500)` 不会直接执行用户 SQL，而是先调用：

```python
bounded_select(sql, limit=...)
```

它会检查 SQL 是否只读，再套一层限制：

```sql
select * from (
  用户的 select 查询
) as "scubaduck_limited"
limit 500
```

这样即使用户忘记写 `limit`，后端也会限制最多返回 500 行。

### 11.8 JSON 安全转换

数据库里有些类型不能直接变成 JSON，比如：

| Python/DuckDB 类型 | 转换方式 |
| --- | --- |
| `datetime` | 转成 ISO 字符串 |
| `date` | 转成 ISO 字符串 |
| `time` | 转成 ISO 字符串 |
| `timedelta` | 转成字符串 |
| `Decimal` | 转成浮点数 |
| `bytes` | 转成十六进制字符串 |

对应函数：

```python
_json_safe(value)
```

如果没有这个转换，Flask 在 `jsonify` 时可能报错。

## 12. `safety.py`：SQL 安全检查层

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\safety.py
```

这是非常关键的文件。因为用户可以在浏览器里输入 SQL，所以项目必须限制危险语句。

### 12.1 为什么需要 SQL 安全检查

如果完全信任用户输入，用户可能写：

```sql
drop table data
```

或者：

```sql
copy data to 'C:/somewhere/out.parquet'
```

这些语句可能修改数据、导出数据、读取外部文件。对本地工具来说也有风险。

所以项目只允许：

```sql
select ...
```

和：

```sql
with ... select ...
```

### 12.2 只允许单条语句

项目拒绝多语句：

```sql
select * from data; drop table data;
```

判断逻辑使用 `sqlparse.parse` 分析语句数量。

### 12.3 只允许 SELECT 或 WITH 开头

允许开头：

```text
select
with
```

拒绝开头：

```text
insert
update
delete
drop
create
copy
attach
pragma
```

### 12.4 危险关键词黑名单

`_DANGEROUS_WORDS` 包含：

```text
alter, attach, call, copy, create, delete, detach, drop, export,
import, insert, install, load, pragma, replace, truncate, update, vacuum
```

小白理解：

这些词大多代表“修改数据库”“导入导出文件”“加载扩展”“改变环境”。项目定位是浏览数据，所以统一拒绝。

### 12.5 不误伤字符串和注释

比如这个 SQL 是安全的：

```sql
select 'drop table users' as harmless_text
```

虽然字符串里有 `drop table`，但它只是文本，不是命令。

所以 `safety.py` 会先去掉注释和字符串内容，再搜索危险关键词。

### 12.6 阻止外部文件读取

DuckDB 很强，可以直接读本地文件，比如：

```sql
select * from read_csv_auto('C:/secret.csv')
select * from read_parquet('C:/secret.parquet')
select * from 'C:/secret.csv'
```

项目会拒绝这些外部读取函数和路径表字面量。

这点很重要：只允许 `SELECT` 并不等于完全安全。因为有些 `SELECT` 也可能读取不该读的本地文件。

### 12.7 `bounded_select`

`bounded_select(sql, limit)` 的作用是：

1. 调用 `assert_read_only_sql(sql)` 检查安全。
2. 去掉尾部多余分号。
3. 用子查询包起来。
4. 加上后端强制 `limit`。

示例：

输入：

```sql
select * from events
```

输出：

```sql
select * from (select * from events) as "scubaduck_limited" limit 25
```

## 13. `query.py`：结构化查询构造层

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\query.py
```

这个文件不执行 SQL，只负责“拼出安全可控的 SQL”。

为什么要单独写这个文件？

因为前端的聚合查询和时间序列查询不是用户直接写 SQL，而是用户选表单：

1. 表名
2. 聚合函数
3. 指标列
4. 分组列
5. 时间列
6. 时间粒度

后端再把这些参数变成 SQL。

### 13.1 标识符引用 `quote_identifier`

SQL 里表名、列名叫 identifier，也就是标识符。

比如：

```sql
select "duration_ms" from "events"
```

项目用双引号包住表名和列名：

```python
quote_identifier("duration_ms")
```

得到：

```sql
"duration_ms"
```

如果列名里本身有双引号：

```python
quote_identifier('a"b')
```

得到：

```sql
"a""b"
```

这样可以避免用户把表名伪装成 SQL 片段。

### 13.2 支持的聚合函数

当前支持：

```text
count, sum, avg, min, max
```

含义：

| 聚合函数 | 含义 |
| --- | --- |
| `count` | 统计行数 |
| `sum` | 求和 |
| `avg` | 求平均值 |
| `min` | 求最小值 |
| `max` | 求最大值 |

注意：

`count` 可以不需要指标列，因为它可以写：

```sql
count(*)
```

但 `sum`、`avg`、`min`、`max` 需要指标列，比如：

```sql
avg("duration_ms")
```

### 13.3 聚合 SQL 示例

用户选择：

```text
table = events
aggregate = count
group_by = kind
limit = 50
```

生成：

```sql
select "kind", count(*) as "value"
from "events"
group by "kind"
order by "value" desc
limit 50
```

意思是：按 `kind` 分组，统计每组有多少行，按数量从大到小排序。

### 13.4 时间序列 SQL 示例

用户选择：

```text
table = events
time_column = created_at
metric = duration_ms
aggregate = avg
bucket = day
group_by = kind
limit = 100
```

生成：

```sql
select date_trunc('day', "created_at") as "time",
       "kind",
       avg("duration_ms") as "value"
from "events"
group by "time", "kind"
order by "time" asc
limit 100
```

`date_trunc('day', created_at)` 的作用是把时间切到“天”这个粒度。例如：

```text
2026-01-01 10:23:45
```

会归到：

```text
2026-01-01 00:00:00
```

这样才能按天统计。

### 13.5 支持的时间粒度

当前支持：

```text
minute, hour, day, week, month
```

如果用户传入 `decade`，会抛出 `QueryBuildError`。

## 14. `server.py`、`data.py`、`safety.py`、`query.py` 的协作关系

以自由 SQL 查询为例：

```mermaid
sequenceDiagram
    participant Browser as 浏览器
    participant Server as server.py
    participant Safety as safety.py
    participant Data as data.py
    participant DuckDB as DuckDB

    Browser->>Server: POST /api/query {sql, limit}
    Server->>Data: run_sql(sql, limit)
    Data->>Safety: bounded_select(sql, limit)
    Safety-->>Data: 安全 SQL
    Data->>DuckDB: execute(sql)
    DuckDB-->>Data: rows + columns
    Data-->>Server: JSON-safe payload
    Server-->>Browser: JSON
```

以聚合查询为例：

```mermaid
sequenceDiagram
    participant Browser as 浏览器
    participant Server as server.py
    participant Query as query.py
    participant Data as data.py
    participant DuckDB as DuckDB

    Browser->>Server: POST /api/aggregate {table, metric, aggregate, group_by}
    Server->>Query: build_aggregate_sql(...)
    Query-->>Server: 结构化生成的 SQL
    Server->>Data: run_trusted_sql(sql)
    Data->>DuckDB: execute(sql)
    DuckDB-->>Data: rows + columns
    Data-->>Server: payload
    Server-->>Browser: JSON
```

为什么聚合查询用 `run_trusted_sql`：

因为聚合 SQL 不是用户手写的，而是后端从受控参数生成的。参数里的表名和列名经过 `quote_identifier`，聚合函数和时间粒度也有白名单。

## 15. 前端整体结构

前端由三个文件组成：

| 文件 | 作用 |
| --- | --- |
| `templates/index.html` | 页面骨架 |
| `static/styles.css` | 页面样式 |
| `static/app.js` | 页面交互逻辑 |

项目没有使用 React、Vue、ECharts 等大型框架。好处是依赖少，学习成本低，所有流程都能直接在源码里看见。

## 16. `index.html`：页面骨架

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\templates\index.html
```

页面分成两大区域：

1. 左侧 `sidebar`
2. 右侧 `workspace`

左侧显示：

1. 项目名 ScubaDuck
2. 当前数据源路径
3. 表列表
4. 字段列表

右侧显示：

1. 当前选中的表
2. 模式按钮：Sample、SQL、Aggregate、Time series
3. 错误提示框
4. 查询控制区
5. 时间序列 SVG 图
6. 查询结果表格

HTML 中有很多 `id`，例如：

```html
<div id="tables" class="list"></div>
<div id="columns" class="columns"></div>
<textarea id="sql-input"></textarea>
<svg id="chart"></svg>
<div id="results"></div>
```

这些 `id` 是给 `app.js` 找元素用的。

## 17. `styles.css`：页面样式

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\static\styles.css
```

这个 CSS 的设计目标是“本地数据工具”，不是营销官网。

特点：

1. 左右分栏布局。
2. 信息密度较高。
3. 表格可滚动。
4. 表头 sticky 固定。
5. 小屏幕时自动变成单列布局。
6. 使用 CSS 变量管理颜色。

核心布局：

```css
.app-shell {
  display: grid;
  grid-template-columns: minmax(240px, 290px) minmax(0, 1fr);
  min-height: 100vh;
}
```

小白理解：

页面外壳是一个 CSS Grid，左边宽度在 240 到 290 像素之间，右边占剩余空间。

响应式布局：

```css
@media (max-width: 980px) {
  .app-shell {
    grid-template-columns: 1fr;
  }
}
```

意思是屏幕宽度小于 980 像素时，不再左右分栏，而是上下排列。

## 18. `app.js`：前端交互逻辑

文件路径：

```text
D:\creat\ScubaDuck\scubaduck_local\static\app.js
```

这是前端最核心的文件。

### 18.1 前端状态 `state`

```javascript
const state = {
  schema: null,
  selectedTable: null,
  mode: "sample",
};
```

含义：

| 字段 | 作用 |
| --- | --- |
| `schema` | 后端返回的数据源、表、字段信息 |
| `selectedTable` | 当前用户选中的表 |
| `mode` | 当前模式：sample/sql/aggregate/timeseries |

小白理解：

`state` 就是页面当前记住的“状态”。用户点哪个表、处于哪个模式，都存在这里。

### 18.2 请求 JSON

`requestJson(url, options)` 封装了 `fetch`。

它做了几件事：

1. 发 HTTP 请求。
2. 检查返回是不是 JSON。
3. 如果 HTTP 状态码不是 2xx，就把后端错误转成 JavaScript Error。
4. 如果成功，就返回 JSON 对象。

这样其他函数不用重复写错误处理。

### 18.3 初始化流程

页面加载后调用：

```javascript
init();
```

它会：

1. 请求 `/api/schema`。
2. 把返回结果保存到 `state.schema`。
3. 默认选中第一张表。
4. 渲染左侧表和字段。
5. 加载样例数据。

### 18.4 表选择流程

用户点击某个表按钮时：

```javascript
selectTable(table.name)
```

执行：

1. 更新 `state.selectedTable`。
2. 清空错误提示。
3. 重新渲染表列表和字段列表。
4. 如果 SQL 输入框是空的，自动填入：

```sql
select * from "data"
```

5. 加载样例数据。

### 18.5 渲染结果表格

后端返回结构：

```json
{
  "columns": ["id", "kind", "created_at"],
  "rows": [
    {"id": 1, "kind": "build", "created_at": "2026-01-01T00:00:00"}
  ]
}
```

`renderTable(payload)` 会：

1. 创建 `<table>`。
2. 用 `columns` 创建表头。
3. 用 `rows` 创建每一行。
4. 把结果放到 `#results`。

### 18.6 模式切换

页面有四种模式：

| 模式 | 作用 |
| --- | --- |
| `sample` | 显示样例行 |
| `sql` | 显示 SQL 输入框 |
| `aggregate` | 显示聚合表单 |
| `timeseries` | 显示时间序列表单 |

`setMode(mode)` 会隐藏所有表单，再显示当前模式对应的表单。

### 18.7 渲染 SVG 折线图

`renderChart(payload)` 只支持结果中包含：

```text
time
value
```

两列的数据。

它会：

1. 把 `value` 转成数字。
2. 找最小值和最大值。
3. 根据 SVG 宽高计算每个点的 `x, y` 坐标。
4. 画坐标轴。
5. 用 `<polyline>` 画折线。
6. 用 `<circle>` 画点。

这部分没有用图表库，所以非常适合理解“图表本质上就是把数据映射成坐标”。

## 19. 示例数据

文件路径：

```text
D:\creat\ScubaDuck\examples\create_example_data.py
```

它会生成：

```text
D:\creat\ScubaDuck\examples\events.parquet
```

示例数据字段：

| 字段 | 含义 |
| --- | --- |
| `id` | 行编号 |
| `kind` | 事件类型，比如 build、test、deploy |
| `created_at` | 事件发生时间 |
| `duration_ms` | 持续时间，单位毫秒 |
| `status` | 状态，比如 ok、failed |

示例数据是通过 DuckDB 创建表，再导出为 Parquet：

```sql
copy events to ? (format parquet)
```

这个脚本的价值：

1. 用户不需要自己找数据。
2. 测试和演示有稳定数据源。
3. 项目可以快速跑起来。

## 20. 测试体系

测试目录：

```text
D:\creat\ScubaDuck\tests
```

当前测试覆盖了项目关键层：

| 测试文件 | 测试对象 |
| --- | --- |
| `test_package.py` | 包能否导入，版本号是否存在 |
| `test_examples.py` | 示例数据脚本能否重复生成 Parquet |
| `test_safety.py` | SQL 安全检查是否正确 |
| `test_query.py` | 聚合和时间序列 SQL 生成是否正确 |
| `test_data.py` | 数据源加载、schema、样例行、JSON 转换 |
| `test_server.py` | Flask 页面和 API 是否正常 |
| `conftest.py` | pytest 共享测试夹具 |

### 20.1 pytest fixture

`conftest.py` 定义了：

```python
@pytest.fixture
def parquet_source(tmp_path: Path) -> Path:
```

和：

```python
@pytest.fixture
def duckdb_source(tmp_path: Path) -> Path:
```

小白理解：

fixture 是测试用的“准备材料”。测试需要一个 Parquet 文件时，不用手动准备，pytest 会自动创建一个临时文件。

### 20.2 为什么测试用临时目录

`tmp_path` 是 pytest 提供的临时目录。

好处：

1. 不污染项目目录。
2. 每次测试环境独立。
3. 测完可以自动清理。
4. 测试结果更稳定。

### 20.3 测试设计亮点

项目测试不是只测“能不能跑”，而是按风险点拆开：

1. SQL 安全风险：危险语句必须拒绝。
2. 文件读取风险：`read_csv`、`read_parquet` 等外部读取必须拒绝。
3. 查询构造风险：表名列名要正确加引号。
4. 数据类型风险：时间、二进制、Decimal 要能转 JSON。
5. Web API 风险：错误时返回稳定 JSON。

这对面试很有价值，因为你可以说明自己不是只写了功能，还考虑了安全和可测性。

## 21. 项目中的关键知识点

下面按学习顺序整理。

## 21.1 Python 包结构

知识点：

1. 什么是 Python package。
2. `__init__.py` 的作用。
3. `pyproject.toml` 如何声明依赖。
4. `python -m pip install -e ".[dev]"` 是什么。

`-e` 表示 editable install，也就是“可编辑安装”。修改源码后不用重新安装包，Python 会直接使用当前目录里的代码。

## 21.2 Flask 基础

需要掌握：

1. Flask 应用对象。
2. 路由装饰器。
3. GET 和 POST。
4. `request.args` 读取 URL 参数。
5. `request.get_json()` 读取 JSON 请求体。
6. `jsonify()` 返回 JSON。
7. `render_template()` 返回 HTML。
8. `app.errorhandler()` 统一处理异常。
9. `g` 对象保存请求级资源。
10. `teardown_appcontext` 请求结束后清理资源。

项目中的例子：

```python
@app.get("/api/schema")
def schema():
    return jsonify(get_store().schema())
```

## 21.3 HTTP 与 JSON

前后端交互都通过 HTTP 和 JSON。

浏览器请求：

```http
GET /api/schema
```

后端返回：

```json
{
  "source": {"kind": "parquet"},
  "tables": []
}
```

浏览器提交 SQL：

```http
POST /api/query
Content-Type: application/json
```

请求体：

```json
{
  "sql": "select * from data",
  "limit": 500
}
```

## 21.4 DuckDB

DuckDB 是一个适合本地分析的数据库。它和 SQLite 有点像，都是轻量本地数据库，但 DuckDB 更偏分析场景，尤其适合读 Parquet。

项目中用 DuckDB 做：

1. 打开 `.duckdb` 文件。
2. 读取 `.parquet` 文件。
3. 执行 SQL。
4. 获取表结构。
5. 导出示例数据。

常见命令：

```sql
select * from data limit 10
select kind, count(*) from data group by kind
select date_trunc('day', created_at), avg(duration_ms) from data group by 1
```

## 21.5 Parquet

Parquet 是一种列式存储文件格式，常用于数据分析。

小白理解：

1. CSV 是文本表格，简单但大数据时效率低。
2. Parquet 是二进制列式格式，读取某些列时更快。
3. DuckDB 很擅长直接查询 Parquet。

本项目把单个 Parquet 文件注册成表 `data`。

## 21.6 SQL 基础

本项目涉及的 SQL：

### 查询所有列

```sql
select * from data
```

### 限制行数

```sql
select * from data limit 100
```

### 分组统计

```sql
select kind, count(*) as value
from data
group by kind
order by value desc
```

### 平均值

```sql
select avg(duration_ms) as value
from data
```

### 时间分桶

```sql
select date_trunc('day', created_at) as time,
       avg(duration_ms) as value
from data
group by time
order by time asc
```

## 21.7 SQL 注入与标识符转义

SQL 注入是指用户输入被当成 SQL 命令执行。

危险例子：

```text
events"; drop table events; --
```

如果直接拼接，可能变成危险 SQL。

项目使用 `quote_identifier`：

```python
quote_identifier('events"; drop table events; --')
```

结果是：

```sql
"events""; drop table events; --"
```

这时它只是一个奇怪的表名，不会变成 `drop table` 命令。

## 21.8 SQL 安全白名单和黑名单

本项目同时用了几种安全策略：

1. 开头白名单：只允许 `select` 和 `with`。
2. 语句数量限制：只允许一条 SQL。
3. 危险关键词黑名单：拒绝 `drop`、`insert`、`copy` 等。
4. 外部读取函数黑名单：拒绝 `read_csv`、`read_parquet` 等。
5. 结果行数限制：后端强制 `limit`。

这是典型的防御式编程。

## 21.9 JSON 序列化

数据库查出来的结果要返回给浏览器，必须能转成 JSON。

普通类型可以直接转：

| Python 类型 | JSON |
| --- | --- |
| `str` | 字符串 |
| `int` | 数字 |
| `float` | 数字 |
| `None` | `null` |
| `bool` | 布尔值 |

特殊类型要处理：

| 类型 | 处理 |
| --- | --- |
| `datetime` | `.isoformat()` |
| `Decimal` | `float()` |
| `bytes` | `.hex()` |

对应代码在 `data.py` 的 `_json_safe`。

## 21.10 JavaScript DOM 操作

本项目没有用前端框架，而是直接操作 DOM。

常用 API：

```javascript
document.getElementById("results")
document.createElement("table")
node.textContent = "hello"
container.replaceChildren(node)
button.addEventListener("click", handler)
```

理解这些就能看懂 `app.js` 大部分内容。

## 21.11 Fetch API

浏览器用 `fetch` 调后端：

```javascript
const response = await fetch("/api/schema");
const payload = await response.json();
```

POST JSON：

```javascript
await fetch("/api/query", {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({sql: "select * from data", limit: 500}),
});
```

## 21.12 SVG 折线图

SVG 是浏览器原生支持的矢量图形。

项目使用：

| SVG 元素 | 作用 |
| --- | --- |
| `<path>` | 画坐标轴 |
| `<polyline>` | 画折线 |
| `<circle>` | 画数据点 |
| `<text>` | 显示空状态文字 |

图表核心思想：

1. 数据值有最小值和最大值。
2. SVG 画布有宽高。
3. 把数据值映射到画布坐标。
4. 用线把坐标点连接起来。

## 21.13 CSS Grid 和响应式布局

项目用 CSS Grid 做主布局：

```css
display: grid;
grid-template-columns: minmax(240px, 290px) minmax(0, 1fr);
```

用 media query 做移动端适配：

```css
@media (max-width: 640px) {
  .grid-form {
    grid-template-columns: 1fr;
  }
}
```

小白理解：

屏幕宽的时候左右排，屏幕窄的时候上下排。

## 21.14 pytest 单元测试

pytest 的核心知识点：

1. 测试文件一般叫 `test_*.py`。
2. 测试函数一般叫 `test_*`。
3. `assert` 判断结果是否符合预期。
4. `pytest.raises` 判断是否抛出异常。
5. `pytest.mark.parametrize` 一次测试多组输入。
6. fixture 用来准备测试数据。

项目中的例子：

```python
@pytest.mark.parametrize("aggregate", ["median", "delete", ""])
def test_rejects_unknown_aggregate(aggregate):
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", "duration_ms", aggregate, None, 100)
```

意思是：`median`、`delete`、空字符串都不是允许的聚合函数，必须报错。

## 22. 典型用户操作流程

### 22.1 查看数据

1. 启动服务。
2. 浏览器打开页面。
3. 页面自动请求 `/api/schema`。
4. 左侧显示 `data` 表。
5. 默认加载样例行。
6. 右侧结果表格显示数据。

### 22.2 运行 SQL

1. 点击 `SQL`。
2. 输入：

```sql
select kind, count(*) as n
from data
group by kind
order by n desc
```

3. 点击 `Run SQL`。
4. 前端 POST `/api/query`。
5. 后端检查 SQL 是否只读。
6. DuckDB 执行查询。
7. 前端展示结果表。

### 22.3 聚合分析

1. 点击 `Aggregate`。
2. 选择 `count`。
3. `Group by` 选择 `kind`。
4. 点击 `Run Aggregate`。
5. 后端生成 `group by kind` 查询。
6. 页面显示每种事件类型的数量。

### 22.4 时间序列分析

1. 点击 `Time series`。
2. `Time column` 选择 `created_at`。
3. `Bucket` 选择 `day`。
4. `Aggregate` 选择 `avg`。
5. `Metric` 选择 `duration_ms`。
6. 点击 `Run Time Series`。
7. 页面显示结果表和 SVG 折线图。

## 23. 面试讲解模板

如果面试官问“这个项目是干什么的”，可以这样说：

> 这是一个本地数据探索工具，灵感来自 ScubaDuck。我用 Flask 做后端，用 DuckDB 读取 DuckDB 和 Parquet 文件，用原生 JavaScript 做前端交互。用户设置数据源后，可以在浏览器里查看 schema、预览数据、执行只读 SQL、做聚合和时间序列分析。项目重点不只是跑通功能，还做了 SQL 安全限制、结果行数限制、JSON 类型转换和 pytest 自动化测试。

如果问“架构怎么拆的”，可以说：

> 后端分为四块。`server.py` 负责 Flask 路由和错误处理，`data.py` 负责 DuckDB 连接和数据读取，`query.py` 负责从结构化参数生成聚合和时间序列 SQL，`safety.py` 负责自由 SQL 的只读检查。前端由 `index.html`、`styles.css` 和 `app.js` 组成，通过 JSON API 与后端交互。

如果问“安全上做了什么”，可以说：

> 自由 SQL 只允许单条 `SELECT` 或 `WITH` 查询，会拒绝 `DROP`、`INSERT`、`UPDATE`、`COPY`、`ATTACH`、`INSTALL`、`LOAD` 等危险关键词。同时还阻止 DuckDB 的外部文件读取函数，比如 `read_csv`、`read_parquet`、`glob` 等。最后后端会把用户查询包装成子查询并强制加 `limit`，避免一次返回过多数据。

如果问“测试覆盖了什么”，可以说：

> 测试按模块拆分：`test_safety.py` 测 SQL 安全，`test_query.py` 测 SQL 构造，`test_data.py` 测 DuckDB 和 Parquet 数据层，`test_server.py` 测 Flask API，`test_examples.py` 测示例数据生成。测试使用临时 DuckDB 和 Parquet 文件，避免依赖固定本地文件。

## 24. 新手推荐阅读顺序

如果你要从零看懂项目，建议顺序如下：

1. `README.md`：先知道怎么运行。
2. `examples/create_example_data.py`：看示例数据怎么来的。
3. `pyproject.toml`：看项目依赖。
4. `scubaduck_local/server.py`：看有哪些 API。
5. `scubaduck_local/data.py`：看数据怎么加载和查询。
6. `scubaduck_local/safety.py`：看 SQL 怎么限制。
7. `scubaduck_local/query.py`：看聚合 SQL 怎么生成。
8. `scubaduck_local/templates/index.html`：看页面有哪些元素。
9. `scubaduck_local/static/app.js`：看前端怎么请求 API 和渲染。
10. `tests/`：看每个模块如何验证。

不要一上来就从 `app.js` 第一行看到最后一行。先理解整体流程，再看细节，会轻松很多。

## 25. 可以继续扩展的方向

当前项目是第一版，适合学习。后续可以扩展：

| 方向 | 可以做什么 | 涉及知识 |
| --- | --- | --- |
| 分页 | 大结果集分页加载 | SQL limit/offset、前端状态 |
| 排序 | 点击表头排序 | DOM 事件、SQL order by |
| 过滤器 | 给字段添加筛选条件 | 表单设计、where 条件生成 |
| 多图表 | 柱状图、饼图、散点图 | SVG 或图表库 |
| 分组时间序列图 | 支持多条线 | 数据分组、颜色映射 |
| SQLite 支持 | 读取 `.sqlite` 或 `.db` | DuckDB sqlite 扩展 |
| 文件选择 UI | 浏览器选择本地文件 | 上传、安全隔离 |
| 查询历史 | 保存最近 SQL | localStorage 或后端存储 |
| 导出结果 | 下载 CSV | Flask response、CSV 序列化 |
| 认证 | 防止外部访问 | 登录、权限、部署安全 |
| 资源限制 | 限制查询时间和内存 | DuckDB 配置、超时控制 |

推荐优先级：

1. 分页和排序，因为最符合数据浏览器需求。
2. 更好的图表，因为展示效果明显。
3. 查询历史，因为用户体验提升明显。
4. SQLite 支持，因为数据源覆盖面更广。
5. 认证和部署安全，因为本项目目前明确是本地工具。

## 26. 当前项目的限制

需要明确说明：

1. 它是本地开发和学习工具，不是生产级多人服务。
2. 只支持 DuckDB 和 Parquet，不保证 SQLite。
3. 自由 SQL 已经做了安全限制，但不能等同于完整沙箱。
4. 时间序列图目前只支持未分组的单线图。
5. 前端没有大型状态管理框架，复杂功能增加后可能需要进一步组织代码。
6. 查询结果一次性返回 JSON，大数据量时需要分页或流式处理。

## 27. 这个项目的学习价值

这个项目虽然不大，但覆盖面很完整：

1. Python 包管理。
2. Flask Web API。
3. DuckDB 本地分析。
4. Parquet 数据文件。
5. SQL 查询与聚合。
6. SQL 安全防护。
7. 前后端 JSON 交互。
8. 原生 JavaScript DOM 操作。
9. SVG 数据可视化。
10. CSS 响应式布局。
11. pytest 自动化测试。
12. 文档化和可解释项目结构。

对简历和面试来说，它的价值在于：

1. 能运行，有实际界面。
2. 有清晰架构，不是脚本堆砌。
3. 有安全意识。
4. 有测试覆盖。
5. 能讲清楚数据流。
6. 技术栈轻量，适合独立完成和维护。

## 28. 最后总结

ScubaDuck Local 的核心思想是：用很少的技术组件，做一个完整的本地数据探索闭环。

它的闭环包括：

1. 数据源输入：`SCUBADUCK_DB` 指定文件。
2. 数据读取：DuckDB 打开 DuckDB 或 Parquet。
3. 数据描述：读取表名、字段名、字段类型。
4. 数据查询：样例行、自由 SQL、聚合、时间序列。
5. 安全控制：只读 SQL、危险语句拦截、外部文件读取拦截、结果限制。
6. 前端展示：表列表、字段列表、结果表格、SVG 图表。
7. 自动验证：pytest 覆盖核心模块和 API。

如果要用一句更适合答辩的话概括：

> 本项目是一个面向本地分析场景的轻量级数据浏览器，通过 Flask 提供 JSON API，通过 DuckDB 统一读取 DuckDB 和 Parquet 数据源，通过前端原生 JavaScript 实现表结构浏览、查询提交、结果表格和时间序列可视化，并通过 SQL 安全检查和 pytest 测试保证基础可靠性。
