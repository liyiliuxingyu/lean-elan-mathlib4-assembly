# 为四个入口生成可链接的目标文件

[lean-c-extern](lean-c-extern.s) 是一个手写 x86-64 汇编工具，本机 Windows 或 Linux 版本都能输出 COFF 和 ELF64。它只接受四个已核对的 C 模块、指定导出及受限的路径改动。目标保留外部依赖，不生成具有任意返回值的独立程序。

## 用法

在独立包目录执行以下命令。Linux 使用 `./Linux/lean-c-extern` 和正斜线。输出文件必须是新路径。

```console
Windows\lean-c-extern.exe --coff lp_mathlib_Cache_IO_isMathlibRoot Cache\IO.c First.o
Windows\lean-c-extern.exe --elf lp_mathlib_Cache_IO_isMathlibRoot Cache\IO.c Second.o
Windows\lean-c-extern.exe --recover Second.o Restored.s
Windows\lean-c-extern.exe --assemble Restored.s Again.o
Windows\lean-c-extern.exe --asm-coff lp_mathlib_Cache_IO_isMathlibRoot Cache\IO.c
```

最后一条指令打印 Intel 语法汇编。用 `--asm-elf` 查看另一个平台。简写 `--object` 和 `--asm` 选择当前平台。恢复和组装只接受该工具的精确布局。完整的 Lean 模块仍用对应平台的整模块工具。对照时请保留未链接的 .o 文件。GNU as 的版本、配置、节对齐与 ELF 属性注记都会影响能否逐字节匹配。

## 原始行为

| 模块 | 生成的入口所做的工作 | 如何验证 |
| --- | --- | --- |
| Cache.IO | 传递静态 Lean 字符串并尾调用 `l_System_FilePath_pathExists` | 实际切换工作目录，与原 C、官方运行库及 Lean 程序对照 |
| Mathlib.CategoryTheory.PEmpty | 空范畴中没有可传入的对象 | `Discrete PEmpty` 的空性 |
| Mathlib.Algebra.Group.Semigroup | 无法传入 `PEmpty` 上的乘法参数 | 消去第一个参数 |
| Batteries.Data.Fin.Coding | 从 `Fin 0` 解码到 `Empty` | 自然数不可能小于零 |

后三个入口均保留 `lean_internal_panic_unreachable`。在[验证空输入域](../tests/uint64/scalar/extern/Domains.lean)后，使用单独链接的[测试宿主](../tests/uint64/scalar/extern/Host.s)拦截错误调用。退出码 91、92、93 说明进程已从对应的测试处理函数退出。官方运行库测试只调用有正常输入的路径入口。

原始 `Mathlib` 的字节数为 7，允许把该字符串改成由 7 个 ASCII 字母、数字、下划线或连字符组成的名字。文件上限是 1 MiB，校验时去掉可选的 UTF-8 BOM，将 CRLF 统一为 LF。仅路径内容从输入取出，其余内容都须匹配相应的 SHA-256。符号、数据结构、重定位和机器码由[已审阅布局](c-extern-layout.inc)产生。

## 从仓库重跑

在配置了 GNU as、ld 和 Python 的 Windows x64 上运行

```console
python -B windows/build_c_extern.py --out build/extern
python -B tests/uint64/scalar/check_extern.py build/extern/lean-c-extern.exe --linker build/extern/lean-link-wide.exe --ir ir --out build/check-extern
python -B windows/check_wide.py build/extern/lean-link-wide.exe --out build/check-wide
```

`ir` 是包含四个原始 C 模块的目录，可用独立包的根目录，也可多次指定 `--ir`。用 `--windows-sdk` 给出官方 SDK，配合 `--cc` 指定 Clang，可复核两个路径版本的运行时行为。Linux 运行 `make -C linux test-c-extern EXTERN_DIR=ir EXTERN_OUT=build/check-extern`。原始对照使用 Alpine 上的 GNU as 2.44 和固定的 MinGW 工具。具体便携自测见[随包说明](../tests/uint64/scalar/extern/Guide.txt)。

### Windows 长符号

原版汇编链接器仍保留 63 字节的限制。可选的 `WIDE_SYMBOLS` 构建将符号和入口上限扩展到 4031 字节，节名上限不变。组名前缀计入总长度。与原版相比，每个内部符号记录使用 4096 字节，链接器为 16384 个符号保留 64 MiB 空间。生成程序不需要这一符号表。

[长符号测试](../windows/check_wide.py)可加 `--index Functions.tsv` 使用第 132 阶段全量表。517,741 条标签记录中有 517,723 个不同名称，282,460 条记录超过 63 字节，最长 2236 字节。按 507 组把这些名字分配给测试用数据，再通过重定位读回序号。每个生成的程序都和 GNU ld 的输出逐字节比较，并执行序号检查。这项测试检查名称、解析和重定位，完整 Lean 函数的语义另行验收。
