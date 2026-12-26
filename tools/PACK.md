# 从还原的汇编生成静态库

`lean-pack` 读取本项目生成的规范汇编和清单，在同一进程里组装目标文件、建立 GNU 符号索引、核对 SHA-256，再将整套文件写入新目录。Windows 和 Linux 各用本平台的源码包。建库过程只需 [Windows EXE](../windows/lean-pack.s) 或 [Linux 静态程序](../linux/lean-pack.s)。生成的库供链接使用，不能直接运行。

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
