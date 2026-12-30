# Lean216 · x86-64 多函数链接与单步查看器

[操作说明](../tests/uint64/scalar/Shelf.txt)列出独立包的命令和边界。每个平台只有一份主程序，调度和数值计算不需要子进程、动态脚本或官方 Lean 环境。解压后可运行以下命令。

```console
Windows\Lean216.exe --list Bool
Windows\Lean216.exe --info 100
Windows\Lean216.exe 100 1 0 1
Windows\Lean216.exe lp_mathlib_Bool_xor3 1 0 1
Windows\Lean216.exe --batch Examples.txt
Windows\Lean216.exe --test
```

Linux 用 `./Linux/Lean216`。前两条分别查找和查看签名，中间两条都返回 0。最后两条分别执行示例文件和内置测试。Windows 版大小为 163,840 字节，Linux 版为 149,016 字节。

## 范围

编号是 [LIBRARY.tsv](../tests/uint64/scalar/LIBRARY.tsv) 的零起始数据行号。这组固定清单覆盖 86 个模块，只有整数参数或无参数，不能代表所有 Lean 定义。可计算的 212 项分布在 83 个模块。其中 162 项位于 62 个 Mathlib 命名空间模块中。

| 编号 | 行为 |
| --- | --- |
| 3 | 依赖文件系统。使用单独的 [RootProbe](EXTERN.md) 判断工作目录中是否有 Mathlib |
| 9、55、203 | 无合法输入，查阅签名或源码，拒绝调度 |
| 204、205 | 首参必须非零，分别按 64 位和 32 位计数 |
| 其余 210 项 | 按 C ABI 的无符号整数宽度检查参数，再调用目标 |

[调度器源码](../tests/uint64/scalar/Shelf.s)读取 20 字节的固定表项。编译脚本从已核对的清单和原始 C 中生成 Registry.inc，表项里的文本引用采用相对偏移。分派只使用固定分支。最多三个参数，Windows 在 RCX、RDX、R8 中传值，Linux 在 RDI、RSI、RDX 中传值。每项通过独立组名消除同名导出冲突。大批量模式先验证文件和每行参数，在内存中保留全部结果，任何输入错误均无部分数值输出。

两个链接器通过构建时的 `LIBRARY_LINK` 启用大组模式。Windows 同时启用 `SCALAR_LINK`，上限为 1024 个输入节和 1024 个输入参数。Linux 最多 256 组，严格核对 PLT32 重定位的直接调用或尾跳转、加数和目标。每端还通过 GNU objcopy 对每个导出单独更名，用 ld 独立链接，逐字节对比成品。

## 构建

构建需要 Python 3 和对应平台的 GNU binutils。在仓库根目录运行。沿用 [Lean 固定版本和验证清单](../verification/inventory/README.md)。`IR` 是按模块路径摆放、有原始 C 的目录，可以是独立包里的 C 子目录。也可从固定的 Mathlib 源码副本、包依赖和配套 SDK 重新生成。下面的可选命令写入新的输出目录，需要 SDK 的库中已包含相应的 Mathlib 和包依赖。

```console
python -B tests/uint64/scalar/shelf_modules.py --mathlib MATHLIB --core LEAN_SOURCE --sdk SDK --out IR
```

Windows PowerShell 先生成常规工具，再构建五个编译器。变体分别用于标量与标签、双模块调用、字符集合、闭包特例和尾零特例。

```powershell
python -B windows/build.py --tests --with-linker --out Win
foreach ($v in "tags","pair","chars","ctz","closed") {
    python -B windows/build_c_u64.py --out "Part-$v" --tools Win/bin "--$v"
    Copy-Item -LiteralPath "Part-$v/lean-c-$v.exe" -Destination Win/bin
}
python -B tests/uint64/scalar/build_shelf.py --ir IR --driver Win/bin/lean.exe --tools Win/bin --out PE
python -B tests/uint64/scalar/link_shelf.py --units PE --tools Win/bin
.\PE\Lean216.exe --test
```

Linux 使用 System V 入口和静态 ELF 链接器。

```sh
make -C linux -j2 all c-tags c-pair c-ctz c-chars c-closed scalar-images
python3 -B tests/uint64/scalar/build_shelf.py --ir IR --driver build/lean4/lean --tools build/lean4 --out ELF
python3 -B tests/uint64/scalar/link_shelf.py --units ELF --tools build/lean4
./ELF/Lean216 --test
```

## 独立对照

在 Windows 上，下面的 [C 对照生成器](../tests/uint64/scalar/shelf_control.py)从同一批模块中原样提取 212 个待测函数和必要依赖。用官方开发版 Lean 的头文件、导入库和运行库构建对照程序。这里的重定向在 cmd.exe 里执行。TC 是实际开发工具链目录。

```bat
python -B tests/uint64/scalar/shelf_control.py --ir IR --out Control
cd Control
set "PATH=%TC%\bin;%PATH%"
clang -O2 -fno-ident -I "%TC%\include" Control.c -L "%TC%\lib\lean" -lInit_shared -lleanshared -lleanshared_1 -lleanshared_2 -lleanshared_3 -o Control.exe
Control.exe <Inputs.txt >Raw.txt
python -B -c "from pathlib import Path as P; P('Golden.txt').write_bytes(P('Raw.txt').read_bytes().replace(b'\r\n',b'\n'))"
cd ..
python -B tests/uint64/scalar/check_shelf.py --units PE --control Control
```

两平台可直接使用独立包中的 Control。Linux 在包含 ELF 输出的目录运行 `python3 -B tests/uint64/scalar/check_shelf.py --units ELF --control Control`。测试固定了 C、输入、期望结果三个 SHA-256，覆盖 16,324 行。还测试非法重定位、缺项、重复组、交换两个真实函数、参数越界、整批拒绝、禁止覆盖和 1 MiB 输入边界。

[打包脚本](../tests/uint64/scalar/package_shelf.py)收集通过验收的输入。使用 `--help` 查看参数。Linux 汇总目录需将 build/lean4 下的 lean、lean-assemble-scalar 和五个 lean-c 编译器复制到 ELF 输出目录。另需第 135 阶段外部调用包的 RootProbe。打包时校验已知的驱动与程序散列，独立包自测脚本从源码模板生成。

现代浏览器可离线打开包中的 Index.html。[解释器](../tests/uint64/scalar/shelf/engine.js)只处理包内生成记录中的指令和地址形式，用 BigInt 保留 64 位低位。以符号返回位置和模拟栈展示每条已执行的指令，不能把显示的地址当作实际进程地址。两平台各 16,324 次模拟与原 C 对照一致。Windows 7 x64 仍待实际系统验收，浏览器功能与正式 SDK 不属于 Win7 便携测试。
