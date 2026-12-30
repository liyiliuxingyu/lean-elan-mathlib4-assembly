# 手写的 Windows x64 COFF 链接器

第 136 阶段为[合并程序](../lean4/SHELF.md)增加可选的 `LIBRARY_LINK` 模式。它依赖 `SCALAR_LINK`。指定 212 个有独立组名的函数对象后，输出与 GNU ld 对照一致。

第 135 阶段可选的[长名称版本](../lean4/EXTERN.md)用于较长的 Lean 导出和跨目标引用。它沿用相同的调用方式，符号与入口名支持 4031 字节，节名保留 63 字节上限。

[Lean-Rebuild](LEAN-REBUILD.md)  自第 87 阶段起在独立版中把链接器编入 `LeanRebuild.exe`。[第 89 阶段](LINK-SOURCES.md)还从文本重建全部 32 个配套输入。解压后双击 `Build-Lean.cmd`，也可以运行以下命令。工作区建议使用短路径，预留 10 GB 空间。面向现代 Windows x64。Windows 7 的自测请使用[独立便携版](README.md)。

```powershell
.\LeanRebuild.exe --check
.\LeanRebuild.exe --all
```

进入新建的 `Run-xxxxxxxx-xxxxxxxx` 目录后查看 `MATCH.txt`。文件中应有 25 个匹配的摘要。运行 `.\lean.exe --version` 可验证编译器能启动，运行 `.\Everything.exe 65 42 0` 可验证已链接的 Mathlib 程序。要编译或检查新项目，还需要同一份 SDK、依赖和 `.olean`，可用[整合包](COMPLETE.md)。

## 哪些工作由汇编执行

包中只有两个可执行工具，均由本项目的 x64 汇编生成。两者直接导入的系统 DLL 均为 `KERNEL32.dll` 和 `SHELL32.dll`。启动时不需要安装 Python、Clang 或 Lean，不调用 LLVM 链接器。包中保留了相关许可证。

1. [lean-pack](../tools/PACK.md) 重新组装 12,120 个模块和 174 个支持单元，构造 4 个带索引的库和 12 个独立目标文件。
2. [驱动](rebuild.s)以只读方式使用全部 48 个输入。除上述 16 个文件外，第 87 阶段映射 32 份随包的启动对象和依赖库，第 89 阶段直接使用[从文本组装的只读内存](load-inputs.inc)。各个输入都要通过 SHA-256 核对。
3. [汇编链接器](coff-link.inc) 读取归档成员的 COFF 节表、符号表及字符串表。它按选中的节生成符号定义，对外部符号按名称进行查找，遇到哈希冲突时逐字节比较。解析结果只在当前成员内按符号序号缓存。特殊的 `__ImageBase` 由链接器提供。
4. 链接器复制选中的代码和数据，读取原始 COFF 重定位项。它使用输入中的加数，计算 `ADDR64`、`ADDR32NB`、`REL32`、`SECREL` 以及本配置中的绝对常量 `ADDR32`。只有带映像基址的 64 位地址才进入 PE 基址重定位表。
5. 链接器从 IAT 目标地址生成 `FF 25` 跳转，写入 TLS 对齐信息，按起始地址稳定排序异常展开目录，按 4 KiB 页组装基址重定位块。普通 COFF 符号的名称、类型、存储类和节内值来自本次输入。链接器按布局重建长名表，保留重叠的公共后缀。
6. 结果在内存中匹配历史参考值后才用 `CREATE_NEW` 写出。随后驱动再次读回并比较文件。所有请求都完成后才写报告。驱动不会运行刚生成的 EXE。

## 固定布局的依据和边界

目标是独立复现[九个已验收的程序](lean-rebuild.json)。开发时仍用固定的 LLVM 链接器生成参考 EXE 和映射表。`--gc-sections` 的取舍、输入节的位置、符号表次序、导入与导出目录、PE 头、调试标识和部分合成符号来自这一次参考链接。包里的 `Plan/*.layout` 记录这些信息。映射表中的同名成员或同长跳转表还要结合源节字节及本地 COFF 引用消歧。

布局中没有选中函数的机器码，也没有逐条保存修正后的指令操作数。布局生成器检查每一段 `.text` 空隙，只接受 `0xcc` 填充和指向 IAT 的间接跳转。每个跳转只记录所在位置和目标。非代码补充数据仅允许指向 `.rdata` 和 `.buildid`。启动对象、依赖库、程序集和布局都绑定到固定的摘要。换一批对象、工具链或源码须重新生成并审核相应布局。这里不提供任意输入文件的通用链接接口。

| 布局位置 | 内容 |
|---|---|
| 前 64 字节 | `LAYOUT87` 和 14 个小端 uint32 字段，含长度、数量及各段偏移 |
| 随后 1,024 字节 | 固定参考 PE 的头部和节表 |
| 成员表 | 文件编号、成员起点、节数及每节 RVA。零表示丢弃。编号按 [48 个键的 ASCII 顺序](lean_rebuild.py)生成 |
| 符号表描述 | 成员编号、源符号序号、长名偏移。合成符号用 `0xffffffff` 标记，另带值、属性和名称 |
| 特殊数据与跳转 | 只读区的位置、长度及元数据，随后每个导入跳转一对 RVA |

[九份布局和生成统计](lean-layout.json)合计 97,683,198 字节。下列计数按九次独立链接相加，同一输入在不同程序中会重复计数。

| 对照项 | 结果 |
|---|---:|
| 选中非空节 | 5,935,232 |
| 来自输入的代码字节 | 1,451,087,643 |
| COFF 重定位 | 64,750,512 |
| 输出符号 | 3,892,783 |
| 异常处理记录 | 1,187,477 |
| PE 基址重定位 | 1,694,878 |
| 生成的导入跳转 | 1,574 |
| 九个 EXE 逐字节相同 | 2,284,812,288 字节 |
| 加上四个库和十二个目标文件 | 3,344,277,058 字节 |

## 从已审核的输入复现

本节重做第 87 阶段版本。需要 32 份文本输入时，在得到布局后转到[新版打包步骤](LINK-SOURCES.md#从工作副本制作)。在仓库根目录用 Python 3.11 或更高版本和 Windows x64 GNU 工具。先用第 85 阶段[参考包](LEAN-REBUILD.md)生成一个核验过的完整 Run 目录。将以下示例路径换成实际的独立工作区，指定的输出目录要与参考包分开。

```powershell
$ref = 'E:\work\reference\Lean-Rebuild'
$run = Get-ChildItem -LiteralPath $ref -Directory -Filter 'Run-*' | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/lean_rebuild_check.py --run $run.FullName
python -B windows/lean_layout.py --kit $ref --objects $run.FullName --output ..\layouts
python -B tests/export/lean_layout_check.py --layouts ..\layouts
python -B windows/lean_rebuild.py --create ..\native\Lean-Rebuild `
  --modules ..\assembly\LeanAsm-Windows-x64-PortableRecovery.zip `
  --support ..\assembly\Windows-Runtime-Images.zip `
  --builder ..\drop\Lean-Builder --layouts ..\layouts `
  --packer ..\reference\Lean-Rebuild\bin\lean-pack.exe --zip ..\Lean-Rebuild-Windows-x64.zip
python -B tests/export/lean_layout_check.py --kit ..\native\Lean-Rebuild
..\native\Lean-Rebuild\Build-Lean.cmd --batch
$r = Get-ChildItem -Directory ..\native\Lean-Rebuild\Run-* | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/lean_rebuild_check.py --run $r.FullName
```

[开发工具](lean_layout.py)也可以通过 `--maps` 使用已有的九对 `.map`、`.exe`，或用 `--program Solver` 单独生成一份布局。只接受固定摘要的输入、参考程序和输出布局。出现不匹配时请检查版本与映射表，不要用待验证结果覆盖参考值。

[独立测试](../tests/export/lean_layout_check.py)核对成员边界、符号、元数据范围及跳转目标，并测试越界字段、未知重定位和额外代码的拒绝。整包测试在含中文、空格和特殊字符的新路径中完成。七次分别修改布局、启动对象、工具、清单及模块输入的测试全部在建立输出目录前被拒绝。
