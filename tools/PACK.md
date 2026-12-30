# 从还原的汇编生成静态库

`lean-pack` 读取本项目生成的规范汇编和清单，在同一进程里组装目标文件、建立 GNU 符号索引、核对 SHA-256，再将整套文件写入新目录。Windows 和 Linux 各用本平台的源码包。建库过程只需 [Windows EXE](../windows/lean-pack.s) 或 [Linux 静态程序](../linux/lean-pack.s)。生成的库供链接使用，不能直接运行。

需要在 Windows 或 Linux 上从完整静态库导出 .image64 文本并同时支持两种目标时，使用[第 142 阶段的 lean-fixed](FIXED.md)。两种模块目录的文件命名和汇编格式各有独立要求。运行时、Elan 与单库模式继续共用。

## 先用随包样例

Windows 便携包内可把 `examples\Library` 文件夹拖到 [Build-Library.cmd](../windows/Build-Library.cmd)，或在命令提示符执行下列命令。

```bat
bin\lean-pack.exe --check examples\Library
bin\lean-pack.exe examples\Library NewLibrary
```

在解压好的 Linux 便携包内运行下列命令。

```sh
bin/lean-pack --check examples/Library
bin/lean-pack examples/Library NewLibrary
```

`--check` 在内存中完成全部组装和摘要比较。第二条命令还会创建 `NewLibrary`。成功返回 0，显示库的 SHA-256 和 `MATCH`。每次写入都要使用新目录。写入失败时即便已显示 `MATCH`，也要丢弃不完整的输出，检查退出码和最后一行保存提示。输入与输出分开放置。

## 完整输入

1. 使用[便携还原器](RECOVERY.md#便携版还原与独立验证)导出的 `LeanAsm-Windows-x64-PortableRecovery.zip` 或其 [Linux 对应版本](RECOVERY.md#linux-便携版还原)。先从可信的独立来源核对 ZIP 摘要，可参考下文各平台的 `source_sha256`。清单仅检查一致性，不提供来源认证。只处理可信且稳定的本地目录。
2. 完整解压到短路径，确认根目录含 `ASSEMBLY.json`、`NATIVE.json`、`MODULES.tsv`、`src` 和 `LICENSES`。保留原字节，勿重新格式化 JSON 或改写换行。把命令中的样例路径换成这个目录，输出目录改为未使用的 `Native`。普通 Clang 汇编、通用源码 ZIP 和任意手工修改的汇编不适用。
3. 给全库预留约 2 GiB 可用内存和 2 GiB 输出空间。每 1,024 个库成员会显示一次进度。库内成员名沿用 `m000000.o` 起的编号。五个程序入口写到 `programs`。另外保留两份清单和 14 份许可文件，合计 22 个文件。源码不复制到输出目录。
4. 继续按[运行时和链接步骤](ASSEMBLY.md#windows-x64)使用生成的 `Native`。链接仍需配套运行时、启动文件、系统库和工具链。程序字节相同只能验证构建结果，不能代替证明检查。

## 从运行时汇编直接建库

以下两种模式都能在任一平台处理本项目的 x86-64 COFF 和 ELF64 定长文本。目标格式由输入决定。同一库内不能混用格式。常规 `PortableRecovery` 仍按主机平台选择。

```bat
bin\lean-pack.exe --archive examples\Images NewImages
fc /b examples\ImageExpected.a NewImages\libImages.a
bin\lean-pack.exe --check-images ..\Windows-Runtime-Images
bin\lean-pack.exe --images ..\Windows-Runtime-Images Support
```

```sh
bin/lean-pack --archive examples/Images new-images
cmp examples/ImageExpected.a new-images/libImages.a
bin/lean-pack --check-images ../Linux-Runtime-Images
bin/lean-pack --images ../Linux-Runtime-Images Support
```

前两条只使用便携包。后两条需要单独解压的 [Runtime-Images 目录](RECOVERY.md#整份运行时目标文件的回编)，也能按该页步骤从参考目标文件导出。Windows 可把 `examples\Images` 或含 `TARGET.txt` 的整个输入目录拖到 `Build-Library.cmd`。目录内不需要原始 `.o` 或 `.a` 文件。

- `--archive` 生成一份 `libImages.a`。`MEMBERS.tsv` 每行依次写六字节名称（`u000.o` 到 `u999.o` 或 `s000.o` 到 `s999.o`）、一个制表符、目标文件的 64 位小写十六进制 SHA-256 和 LF。每个名称只用一次。工具读取同名的 `.s` 并按行序建库。若主动修改了一份汇编，先用 `lean-assemble` 单独组装它，复查改动并更新对应摘要，再使用此模式。
- `--check-images` 检查完整组合，不创建目录。`--images` 还会创建 `Support`。`TARGET.txt` 为 `windows` 或 `linux` 加 LF。`Core`、`Runtime`、`Solver` 各有 41、34、92 个成员。`Programs` 目录有 Windows 的 7 个或 Linux 的 5 个独立对象，`Metadata` 提供清单和许可。每个目标文件分组都按自己的 `MEMBERS.tsv` 遍历，元数据文件名另由内置列表指定。`UNITS.tsv` 与 `IMAGES.json` 用于查阅，组装不依赖这两份报告。
- [建库器](../lean4/pack-images.inc)从新组装的符号表重新建立索引，包括 COFF 外部定义及弱别名，ELF 的全局、弱和 GNU 唯一符号。跳过未定义引用。完整模式在写出前还逐项比较[固定名称和摘要](../lean4/pack-profiles.inc)。本版匹配 [Windows 的 18 个文件和 Linux 的 12 个文件](image-inputs.json)。这项检查会拒绝修改过的库、入口、许可或元数据。
- 链接时将 `Support` 与同平台的 `Native` 配对，见 [Windows](ASSEMBLY.md#windows-x64) 和 [Linux](ASSEMBLY.md#linux-x86-64)。打包器不执行输入，也不负责最后的可执行程序链接。

[完整验收](../tests/export/runtime_pack.py)逐一核对成品、库成员、单库模式、已有目录保护和 8 种错误输入。可指定一个或多个已解压的目录。省略所有参数时只核对源码中的两套参考值。

```sh
python -B tests/export/runtime_pack.py --exe build/windows/bin/lean-pack.exe Windows-Runtime-Images Linux-Runtime-Images
```

## 重建 Windows Elan 的链接输入

把带有 `ELAN.tsv` 的 `Elan-Windows-Images` 文件夹拖到 Windows 便携版的 [Build-Library.cmd](../windows/Build-Library.cmd)，或者在命令行运行以下命令。PowerShell 下可用 `bin\lean-pack.exe`，Linux 下用 `bin/lean-pack`。第一对命令只使用四个随包的示例对象，验证空索引、长名称、归档顺序和第二张索引。它们不生成可用的 Elan。第二对使用完整输入。

```sh
bin/lean-pack --check-elan examples/Elan
bin/lean-pack --elan examples/Elan Sample
bin/lean-pack --check-elan ../Elan-Windows-Images
bin/lean-pack --elan ../Elan-Windows-Images ElanLink
```

`--check-elan` 只在内存中重建并比较。`--elan` 确认所有结果都匹配后才新建输出目录。第 77 阶段的 609 份输入在两个宿主系统均输出 Windows AMD64 COFF，含 160 个 Rust 库、两份导入库、四个独立目标文件和 `link.rsp`，共 167 个文件。保留源码包里的 `LICENSES`。重建这些文件只需 `lean-pack`。最终 EXE 的链接和 28 项离线测试见 [Elan 重建步骤](../windows/ELAN-ASSEMBLY.md#直接用汇编程序组库)。

- [归档计划](../lean4/pack-elan.inc)只接受随包小样例、609 份源码及 785 份源码这三种已记录摘要的输入。`G`、`C`、`I` 分别开始项目库、标准库和导入库。`M` 指定成员，`O` 是独立对象，`R` 是参数文件。清单中只有标记、文件名和摘要。609 个对象中两个 C 来源的对象各进两个库，合计组装 611 次。
- [符号目录](../lean4/pack-coff-index.inc)从新生成的 COFF 读取已定义外部符号。148 个项目库中有 29 个没有外部定义。12 个标准库各有大端偏移目录和按名称排序的小端目录，后者的成员号从 1 开始。两个导入库还有 `//` 长名称表。样例独立生成[期望的库字节](elan_fixture.py)，另有 17 组拒绝测试。
- 单个库在此模式下最多 512 个成员、2,048 个符号、32 KiB 长名称。计划同时校验源文件与产物。任何不匹配都应停止。自行编辑单个 `.s` 可使用 `lean-assemble` 和新的输出路径，详见[整文件回编](RECOVERY.md#整份运行时目标文件的回编)。请先核对来源和发布摘要。程序不执行参数文件，也不读取许可和其他说明文件。

### 包含 MinGW 启动文件的输入

同一命令读取含 `ld.rsp` 的第 78 阶段文件夹时，还会重建 `lib/` 中的七份库和四个启动对象。共写出 178 个文件。使用 `ld.rsp` 直接调用 GNU ld，省去了 GCC 驱动和默认库搜索。Windows 和 Linux 均可重建整套链接输入。在 Windows 上也可解压[新版 Elan-Rebuild](../windows/ELAN-LINK.md)，双击 `Build-Elan.cmd`。内置链接器会直接读取重建的归档和独立对象，无需运行 `ld.rsp`。

## 实现边界

- [清单解析](../lean4/pack-manifest.inc)只处理当前导出格式。模块名限 200 个 ASCII 字节，由字母、数字、下划线和单引号组成的非空段以点分隔。输出路径来自固定名称和受限编号。外层文件路径可以有中文或空格。
- [目录摘要](../lean4/pack-catalog.inc)检查源文件、许可文件、元数据和入口摘要。[组装循环](../lean4/pack-modules.inc)检查模块表、每个目标文件和最终库，还要求相应的初始化符号有定义。导入图闭包另由独立复验脚本核对。
- 当前上限包括 4 MiB 的 `ASSEMBLY.json`、64 KiB 的 `NATIVE.json`、8 MiB 的模块表、单份 32 MiB 汇编和 16 MiB 目标文件。目录摘要表最多 32,768 条。归档主体上限 1.5 GiB，索引保留 64 MiB，其中偏移数组最多 1,048,576 项。Windows 按需提交内存，Linux 按需开放写权限。
- [索引生成](../lean4/pack-index.inc)按成员及符号顺序记录定义的外部名称。偏移按大端序指向成员头。驱动目标不进库。独立的 [COFF 和 ELF 解析器](check_exports.py)重新读取每个成员的符号表，逐一比较索引里的原始名称与偏移，不依赖写入器的内存布局。
- [样例测试](../tests/export/pack_check.py)含单成员与双成员库、中文路径、拒绝覆盖，以及 21 项输入变更。[索引测试](../tests/export/pack_index_check.py)还会互换两个合法的成员偏移或符号名，确认检查器能发现错配。

## 全库复验

在源码树运行以下命令。替换所用平台的 `archive`、`Native` 和 `Linked` 路径，保留本次实际运行的打包器文件。先按[两个平台的步骤](ASSEMBLY.md)从 `Native` 生成全部程序及 `LINK.json`。

```powershell
python -B tests/export/pack_index_check.py
python -B tests/export/pack_check.py build/windows/bin/lean-pack.exe
python -B tests/export/pack_report.py --platform windows --archive build/Windows/LeanAsm-Windows-x64-PortableRecovery.zip --exe build/windows/bin/lean-pack.exe --native build/Windows/Native --linked build/Windows/Linked --out build/packed-windows.json
```

```sh
make -C linux test-linux-pack
python3 -B tests/export/pack_index_check.py
python3 -B tests/export/pack_report.py --platform linux --archive build/Linux/LeanAsm-Linux-x64-PortableRecovery.zip --exe build/lean4/lean-pack --native build/Linux/Native --linked build/Linux/Linked --out build/packed-linux.json
```

| 固定构建 | 模块 | 库成员 | 导出符号 | 库字节 | 重新链接后匹配的程序 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Windows x64](../tests/export/PACKED-WINDOWS.json) | 12,120 | 12,115 | 549,439 | 1,051,124,040 | 9 |
| [Linux x86-64](../tests/export/PACKED-LINUX.json) | 12,120 | 12,115 | 540,792 | 1,140,909,628 | 7 |

以上为固定输入的实测。新版本工具链、模块内容及归档格式的变化需要更新参考数据并重新验收。
