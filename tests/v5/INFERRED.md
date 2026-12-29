# 第 108 阶段 · 封闭表达式的类型推导

[汇编实现](../../lean4/core-cache.inc) · [原生测试](../../lean4/core-cache-test.inc) · [431 条定理](INFERRED.tsv) · [逐条核对](inferred.py)

以下为第 108 阶段记录。第 110 阶段将封闭表扩展为 128 槽，另设[开放表达式表](SCOPED.md)。可传 `--defsym KC_SLOTS=64 --defsym KO_SLOTS=0` 选用原有槽数并停用开放表。精确复现历史程序需使用对应提交。

## 从一个例子开始

在第 108 阶段的[样例包](EXAMPLES.md)解压目录运行下面的命令。程序先读取 `Shared.olean` 和依赖，再独立检查 `Shared.depth10`。

```bat
set "LEAN_PATH=examples"
bin\lean-v5-check.exe --explain examples\Shared.olean Shared.depth10 --lean-path
echo %ERRORLEVEL%
bin\lean-v5-check.exe --explain examples\Shared.olean --all --lean-path
```

第一条检查成功时没有文本输出，退出码为 0。整组报告的末行应为 `module 13 13 0 0`，字段间用制表符分隔。第 107 阶段的同一份分片中，最后一层会耗尽推导预算。第 108 阶段保留每次内核检查 100,000 次访问的上限和原有的引用深度限制。

在 Linux 上使用相同的模块。

```sh
export LEAN_PATH=examples
bin/lean-v5-check --explain examples/Shared.olean Shared.depth10 --lean-path
bin/lean-v5-check --explain examples/Shared.olean --all --lean-path
```

## 哪些结果可以复用

[第 106 阶段](SHARED.md)记录同一父声明已验证的引用。这次处理的是下一个环节。在[内核检查器](../../lean4/core-check.s)的一次调用中，相同的原生表达式对象有时需要多次推导类型。

* 只有使用编号常量表的内部入口启用复用。每次调用在栈上使用 64 个槽和一个占用位图。返回时释放每个占用槽持有的两个引用，拒绝和超出预算时也会释放。
* 先扣除当前访问，再执行原有表达式检查。输入和已推导的类型都必须没有松散的绑定变量。在不同绑定上下文中有不同含义的子项不能进入表。
* 用表达式哈希的低位选槽。命中还必须是同一个对象，槽里同时保留输入和类型，防止释放后地址被重新使用。不同对象落入同一槽时继续常规推导。嵌套推导先占用的槽保持不变。
* 只保存成功的类型推导。应用的实参和期望类型仍需核对。最终的定义相等检查、声明的通用检查和导入可达性规则均保留。

[原生测试](../../lean4/core-cache-test.inc)用 65 个不同宇宙上的恒等函数找到一对低六位相同的表达式。相同对象重复使用应通过，换成另一对象时应拒绝。另一个测试在两个绑定环境中共用同一棵开放子树。它在第一个环境中类型正确，在第二个环境中类型错误。即使外层函数不用它作为实参，也必须拒绝。测试还核对对象计数是否归零。

GNU as 编译 `core-check.s` 时可传 `--defsym KC_SLOTS=0` 关闭这一层复用，或传 `--defsym KC_SLOTS=1` 让所有候选对象争用同一槽。第 108 阶段只允许零或不超过 64 的二次幂。用[对照脚本](shared.py)的 `--previous` 传入关闭复用的程序，可复验预算边界。

## 为什么按名称查找也需要索引

原来按名称检查时顺序扫描导入声明，批量模式则使用[导入图索引](../../lean4/cache-names.inc)。在以下 431 条定理中，早期原型按名称只能通过 422 条，另有 9 条在解析 `Nat`、`Prod` 等引用时耗尽扫描预算。仅提高实验版线性扫描上限，这 9 条就能通过。

现在找到请求的根声明后，单条查询也准备同一份索引。索引只提供候选位置，仍要核对名称、导入关系和歧义。单模块以及无法建立索引的情形继续使用线性路径。正式版保留原有的 16,777,216 次扫描预算。

## 对照结果

使用 Lean 4.39 副本和同一批 12,120 个模块，逐条配对 585,804 个定理名。完整导入图与单文件检查分开统计。

| 完整导入图 | 第 107 阶段 | 第 108 阶段 |
| --- | ---: | ---: |
| 通过 | 12,738 | 13,169 |
| 其中 Mathlib | 7,682 | 7,902 |
| 暂不支持 | 573,066 | 572,635 |
| 拒绝 | 0 | 0 |

新增 Lean SDK 194 条、Mathlib 220 条、Batteries 16 条、ImportGraph 1 条。它们之前的整库诊断都是 `kernel-limit`。去掉新增的推导复用，单独将测试程序的访问预算调到 800,000，并保留相同的名称索引，这 431 条同样都能通过。单文件检查仍为 97 条通过。六个 Init 模块在单独检查时为 87 / 662，带导入时为 317 / 662。

### 单独复查 431 条

准备含 Mathlib、依赖和 Lean SDK 的 `lib/lean` 副本。使用本机可信的汇编检查器，设置 `CHECKER` 和 `LEAN_COPY` 后，在仓库根目录运行。

```bat
if not exist build\scratch mkdir build\scratch
python -B tests\v5\inferred.py "%CHECKER%" --lib "%LEAN_COPY%\lib\lean" --scratch build\scratch
```

可加 `--previous` 和第 107 阶段的程序路径以同时核对旧结果。脚本使用 Python 3.12，逐一启动汇编程序。根据磁盘和内存情况需要几分钟或更久。清单中值为 `#0` 的数字分量在命令行查询时写作 `0`。脚本校验清单摘要，转换这些数字分量，并要求每个名称单独验证成功。

[逐库摘要](LIBRARY_RESULTS.tsv)和[单文件结果](PROOF_RESULTS.tsv)给出各自的输入范围。证明检查依赖原始 Lean 模块。如何从同一批分片制作顺序输入，见[打包协议与复验流程](PACKED_LIBRARY.md)。
