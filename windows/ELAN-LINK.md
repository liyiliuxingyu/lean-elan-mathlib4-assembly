# 从汇编直接链接 Windows x64 版 Elan

第 90 阶段的 `Elan-Rebuild-Windows-x64.zip` 内有 `ElanRebuild.exe`、`elan.layout` 和 785 份汇编。用现代 Windows x64 完整解压到本地可写的短路径。先核对外部摘要，再双击 `Build-Elan.cmd`。看到 `Elan 4.2.4 matches the reference` 表示新目录里的程序已经写入并读回验证。

在 PowerShell 中可以逐项操作。前两条分别只做内存检查和执行整套构建，完整构建可单独使用。最后两条会查看结果并运行新程序。

```powershell
.\Build-Elan.cmd --check
.\Build-Elan.cmd --batch
$r = Get-ChildItem -Directory -Filter 'Run-*' | Sort-Object LastWriteTime | Select-Object -Last 1
Get-Content "$($r.FullName)\MATCH.txt" -Tail 1
& "$($r.FullName)\elan.exe" --version
```

最后一条应显示 `elan 4.2.4`。构建过程不联网，不注册代理，也不启动新生成的程序。Elan 本身是工具链管理器，其他操作可能使用网络。实际使用见[离线代理说明](ELAN.md)。Windows 7 x64 的检查与自测由[便携包](README.md)提供。

| 文件 | 用途 |
|---|---|
| `Elan-Windows-Images\Images\e000.s` 至 `e784.s` | 609 份 Elan、Rust 和依赖汇编，以及 176 份 MinGW 启动及支持汇编。其中 2 个单元在不同库内复用。 |
| `bin\lean-pack.exe` | [手写建库器](../tools/PACK.md)组装各成员，并在 `Run-*\Inputs` 生成 160 个 `.rlib`、9 个 `.a`、8 个独立目标文件和一份 `ld.rsp`。 |
| `ElanRebuild.exe` | [驱动](rebuild.s)校验源文件、清单、工具、许可和布局，再把核对过的 177 个 COFF 链接输入交给内置链接器。`ld.rsp` 仅供对照。 |
| `bin\lean-object.exe`、`bin\lean-assemble.exe` | 可单独查看目标文件和回编一个成员，参见[包内说明](Elan-Native.txt)。 |
| `Run-*\MATCH.txt` | 179 个摘要，含 178 个配套文件和 `elan.exe`。失败时忽略未完成的目录。 |

## 链接器复现的内容

[通用部分](coff-link.inc)与 [Lean 链接器](COFF-LINK.md)共用。它读取归档和 COFF 节表，在输出符号表中建立名称索引，处理局部符号、外部符号与 `__ImageBase`。这次重定位涉及 `ADDR64`、`ADDR32NB`、`REL32` 和 `SECREL`。导入描述符、导入地址表和跳转来自源成员。

[GNU 格式处理代码](gnu-coff.inc)根据间隙长度生成多字节 NOP，写出两个 CRT 列表的起始标记，处理长节名、源文件记录及辅助符号。异常处理表按起始地址排序。调试节也会修正绝对地址，只有装载时需要调整的地址才进入基址重定位表。

| [布局统计](elan-layout.json) | 数量 |
|---|---:|
| 选中的归档成员及独立对象 | 699 |
| 非空输入节 / 空导入定位标记 | 8,741 / 32 |
| 来自输入的代码字节 / 对齐字节 | 6,383,325 / 3,107 |
| COFF 重定位 / PE 基址重定位 | 281,461 / 21,761 |
| 异常处理记录 / COFF 符号表行 | 10,802 / 36,117 |
| 程序长度 / 含全部链接输入的总长度 | 14,736,064 / 35,809,432 字节 |

开发时用原来的 [GNU 参考版本](ELAN-ASSEMBLY.md)生成 `link.map` 和 `elan.exe`。[布局生成器](elan_layout.py)读取两者以及整套原始对象和库。它确认每个代码节的非重定位字节都来自对应成员。遇到同名同长的 `module.o`，用符号位置及选择次序区分。`.text` 的 201 个间隙只允许指定的对齐指令。

`elan.layout` 共 434,721 字节，包含 64 字节目录、1,024 字节 PE 头、成员和节的位置、符号顺序、辅助记录的修正信息、文件名及对齐位置。没有程序正文、库成员正文或逐条重定位后的值。版本固定，替换源码或工具链需要重新生成并审核参考结果。这一版重建无需附带 GNU ld 或其四个 DLL。手写的是驱动、回编器、建库器和链接器，程序的原始逻辑仍主要来自编译后的 Rust、C 及其依赖。

## 开发和复验

在独立副本中使用 Python 3.11 或更高版本，准备 MinGW x64 的 GNU as 和 ld 以编译引导工具。`$ref` 是[旧版完整构建](ELAN-ASSEMBLY.md#从工作副本准备一键重建包)产生的目录，含 `link.map`、`elan.exe` 和所有链接输入。`$images` 含 785 份汇编及许可，`$bin` 指向第 88 阶段便携包的工具目录。所有生成目录均使用新路径。

```powershell
$ref = 'E:\work\reference\Elan-Rebuild\Elan-123-456'
$images = 'E:\work\reference\Elan-Rebuild\Elan-Windows-Images'
$bin = 'E:\work\LeanAsm-Windows-x64\bin'
$dest = 'E:\work\out\Elan-Rebuild'
python -B windows/elan_layout.py $ref ..\plan
python -B windows/elan_rebuild.py --create $dest --source $images --bin $bin `
  --layout ..\plan\elan.layout --zip ..\Elan-Rebuild-Windows-x64.zip
python -B tests/export/elan_layout_check.py --kit $dest --reference $ref
& "$dest\Build-Elan.cmd" --batch
$r = Get-ChildItem -LiteralPath $dest -Directory -Filter 'Run-*' | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/elan_layout_check.py --layout "$dest\elan.layout" --reference $ref --run $r.FullName
python -B tests/export/elan_check.py --kit ..\Lean-4.39 --exe "$($r.FullName)\elan.exe" --out ..\Elan-Tests
```

`--kit` 用于未产生输出的原始目录。[独立检查](../tests/export/elan_layout_check.py)解析布局和符号描述，并在修改 22 个结构字段后测试拒绝行为。`--reference` 和 `--run` 同时使用时会逐字节比较 179 项结果。[命令行复验](../tests/export/elan_check.py)使用临时用户目录，核对 28 项工具链、代理、执行程序及错误证明测试。

想把这次构建结果用于整合包，在上面命令全部通过后，保留 `$r`、独立的重建 ZIP 和 `..\Elan-Tests\TESTS.json`。按[更新整合包](COMPLETE.md#从已验收的整合包更新)制作一个管理器和两个代理入口。
