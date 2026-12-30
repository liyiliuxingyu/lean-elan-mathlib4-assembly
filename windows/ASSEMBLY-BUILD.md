# 从 Intel 汇编生成 Windows 程序

这里重建仓库的小型便携工具。需要进一步重建上游 Lean、Lake、Elan 时，可查看[第 118 阶段说明](BOOTSTRAP.md)。两组程序的系统要求不同。

## 在 Windows x64 上运行

1. 用独立渠道提供的摘要核对 `LeanAsm-Assembly-Build.zip`，将可信的包完整解压到较短的可写路径。
2. 进入 `LeanAsm-Assembly-Build`，双击 `Win7-Test.cmd`。也可以在命令提示符运行 `Win7-Test.cmd --batch` 并检查退出码。脚本会执行包里的程序和新生成的程序。无需管理员权限、网络、Python、GNU 工具或官方 Lean。
3. 打开新建的 `Build-数字-数字` 目录。`Build.log` 记录每一步，`MATCH.txt` 在两轮和运行测试全部成功后生成。Windows 7 x64 还需实际运行此测试。`Win7-PE.txt` 覆盖随包提供的三个工具，`Win7-Outputs.txt` 覆盖生成的 45 个 PE 文件。

每轮先用 `lean-assemble.exe` 将 157 份 `.image64 COFF` 汇编组装成 AMD64 目标文件，再用 `lean-object.exe --image` 读回，按字节和原文比较。手写的 [lean-link.s](lean-link.s) 依次解析节与符号，构造导入、重定位和 PE 头，生成 38 个程序。七个 Elan 别名各复制一份新程序。第二轮使用第一轮新生成的三个工具。两轮的 157 个目标文件和 45 个程序文件必须分别相同，三个工具还须与包内的起始文件相同。

最后用第二轮的简化版 Lean 编译器分别编译 `Mix.lean` 与 `Mix5.lean`。一个使用乘数 3，另一个使用 5。每例各走一次输出汇编和一次直接输出的路线，比较两份目标文件和两份程序。输入 `7 2` 应得到 22 和 32。独立的 Fibonacci 示例输入 10 应得到 55。

## 单独重建链接器

从解压目录运行以下命令，输出文件名须空闲。在目录含空格时为路径加上双引号。

```bat
bin\lean-assemble.exe Sources\windows-lean-link.s linker.o
bin\lean-assemble.exe Sources\mathlib4-sha256.s hash.o
bin\lean-link.exe --entry win_start again.exe linker.o hash.o
fc.exe /b again.exe bin\lean-link.exe
again.exe --help
```

`--entry` 适用于自己编写的受信任输入。复现固定程序时用 `--expect SHA256 ENTRY NEW.exe IN1.o IN2.o`，从 `PROGRAMS.txt` 取出对应的 64 位小写十六进制摘要。程序先在内存中完成链接、计算 PE 校验和与全文件摘要，匹配后才创建新文件。已有文件会保留。汇编器的 `--expect` 同样在创建前核验，输入摘要见 `OBJECTS.tsv`。整包的链接命令见 `Link-All.cmd`，输入次序见 `LINKS.tsv`。

## 在开发机独立复验

以下命令从仓库根目录启动，需要 Python 3.10+ 与 [MinGW-w64 x64 的 GNU binutils](README.md)。GNU 对照使用的链接器和导入库版本会影响文件布局、API 提示编号与摘要。每次实验使用新的输出目录。

```bat
python -B windows/build.py --tests --with-linker --jobs 2 --out build/reference
python -B tests/export/self_link_check.py build/reference/bin/lean-link.exe --scratch build --reference build/reference
python -B windows/self_link.py --build build/reference --scratch build --out build/LeanAsm-Assembly-Build.zip
python -m zipfile -e build/LeanAsm-Assembly-Build.zip build/kit
build\kit\LeanAsm-Assembly-Build\Win7-Test.cmd --batch
python -B windows/build.py --tests --native-link build/kit/LeanAsm-Assembly-Build --out build/native
python -B windows/check.py --out build/native
```

可在 `self_link_check.py` 命令末尾加上 `--ld` 和 GNU ld 的完整路径，额外核对两个乱序相对重定位与指令改动。完整测试还覆盖截断的目标文件、错误节区间、符号冲突、错误摘要、覆盖保护和包含 113,005 个 ADDR64 修补项的扩展重定位表。重新生成汇编包时先编辑仓库中原始的手写汇编，从第一条命令开始生成新的对照。

## 支持范围

- [第 115 阶段](SELF-REBUILD.md)的 160 份目标文件中有四份部分链接中间文件。这里移除这四份，新增链接器本身的目标文件，共 157 份。链接 `bin/lean.exe` 用 41 份原始目标文件，以 `--group prop ... --end` 和 `--group u64 ... --end` 区分两组同名符号。系统导入仍按原名解析。
- 输入为保留文件布局的 Intel 汇编。指令可以阅读，头、数据、填充、符号和重定位信息按字节保存。包里不含原始目标文件、导入库或输出程序模板。三个起始程序来自独立的 GNU 构建。读写文件、执行命令和比较文件仍使用 Windows。
- 链接器处理本项目使用的 AMD64 COFF 节、符号、系统导入、ADDR64、ADDR32NB 和 REL32，生成 PE32+ 控制台程序。输入合计与输出文件各限 8 MiB，输出映像限 512 MiB。文件名和分组参数共限 64 个，合计至多 512 个输入节、16,384 个符号记录、2,048 个全局符号和 262,144 项重定位。
- 仅用于本项目受信任的工具和测试。任意 C/C++ 目标文件、静态库搜索、官方 Lean 与 Elan 的完整工具链及完整 Mathlib4 的构建不在此实验范围内。上游套件另见[离线套件](SUITE.md)。
