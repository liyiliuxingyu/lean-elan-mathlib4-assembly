# Mathlib 字符清单与专用编译器

解压 LeanAsm-MathChars.zip 后可用现代浏览器打开 `Inspect.html`。页面把 [Lean 结果](../tests/uint64/scalar/chars/Expected.txt) 压缩为 265 段带分类的闭区间，在本机读取文件。命令行程序从汇编及四个独立的目标文件链接而来，运行时无须浏览器、Python 或 Lean。

```console
Windows\MathChars.exe --file Example.lean
Windows\MathChars.exe --all
./Linux/mathchars --text "∀ x : ℕ, x ≥ 0"
```

示例里的中和 🙂 分别在第 2 行第 4、6 列，返回 1。行列从 1 开始，按标量值计算，文件开头可有 UTF-8 BOM，CRLF 只算一次换行。文件大小上限为 8 MiB。扫描全文后显示最多 80 个清单外的位置。字符规则随 Mathlib 版本变化，注释也在扫描范围内，不能根据它判断语法是否正确。组合字符和变体选择符的上下文规则仍需原检查器。命令和返回值见[使用说明](../tests/uint64/scalar/chars/Guide.txt)。

## 输入边界

[汇编编译器](c-chars.inc) 处理固定版本 `Mathlib.Tactic.Linter.TextBased.UnicodeLinter` 的四个 `Char → Bool` 判断。它检查 1,365 个十进制字符常量的形式和范围，排除代理项，再以 SHA-256 绑定除这些常量外的生成 C 结构。对所有允许的码位去重并合并相邻区间，生成平衡的比较树，不调用 C 编译器或 Lean 运行时。不接受任意 C、其它模块或任意数组代码。

| 选择名 | 原函数 | 结果位 |
| --- | --- | --- |
| Space | ASCII.allowedWhitespace | 1 |
| Printable | ASCII.printable | 2 |
| Ascii | ASCII.allowed | 4 |
| Allowed | isAllowedCharacter | 8 |

原清单有 1,461 个字符，最终判断合并为 264 个区间。另一个统计口径是分开计算全部四位结果，空格与其后可打印 ASCII 的掩码不同，故多一段。[Oracle.lean](../tests/uint64/scalar/chars/Oracle.lean) 证明五个数组查询可合并，核实 ASCII 公式，并逐个执行全部 1,112,064 个 Unicode 标量的四项判断。只输出非零项和末行合计。证明涉及 Lean 中的判断，机器码另做穷举核对。

## 复验

- Windows x64 在独立包内运行 `Win7-Test.cmd`。现代 Windows 还可运行 `Full.cmd "完整包解压路径\LeanAsm"`，从第 128 阶段完整包重新生成 C 和 Lean 结果，复建完整模块的 COFF 与 ELF。旧系统只有导入表等静态检查，须在目标机实测。
- Linux x86-64 运行 `sh Test-Chars.sh`。两平台都会重新链接四个对象，验证完整清单，拒绝改动生成代码和错误的函数组合。
- `Modules` 里的 `Direct.o`、经编译器汇编文本生成的 `FromCompiler.o` 和经本项目对象表示恢复的 `Rebuilt.o` 在各自平台内逐字节相同。这里保存完整的符号、数据和重定位信息。仅复制指令列表不足以恢复目标文件。`Selected` 存放专用编译器生成的四对汇编和目标文件，完整模块仍使用随 Lean 分发的 Clang。

在仓库根目录构建，`INPUT` 指向解压后含 `Mathlib/Tactic/Linter/TextBased/UnicodeLinter.c` 的目录。输出目录使用新路径。

```console
python -B windows/build_c_u64.py --chars --out build/chars
python -B tests/uint64/scalar/check_chars.py build/chars/lean-c-chars.exe build/windows/bin/lean.exe --ir INPUT --out build/chars-tests
make -C linux test-c-chars CHARS_DIR=INPUT CHARS_OUT=build/chars-tests
```

[结构和原生对照](../tests/uint64/scalar/check_chars.py) 覆盖原始、修改、分散和重合四组数组，每种输出模式有 28 项非法输入。用 `--cc`、`--include` 和 `--objcopy` 开启 C 对照。测试从生成 C 提取原函数和数组初始化代码，用[有限的数组操作](../tests/uint64/scalar/chars/Arrays.s) 在单线程测试中核对四个结果。Windows 可加 `--windows-sdk` 用官方 Lean 动态库再做一遍。[文件与参数检查](../tests/uint64/scalar/chars/check_scanner.py) 另测编码、路径、行列、文件上限与错误退出码。

Printable 已在此前计入。此次新覆盖 3 项，固定的 216 个候选中累计 210 项，其中 2 项要求非零输入。此计数限定于标量函数样本，不能换算为整个 Mathlib 的移植比例。
