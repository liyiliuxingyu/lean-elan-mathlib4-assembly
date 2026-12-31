# 第 152 阶段 · 从字段汇编链接程序

[测试结果和文件摘要](../tests/fieldlink/results.json) · [Windows 完整包说明](../windows/Bootstrap-Fields.txt) · [两平台自测说明](../tests/fieldlink/README.txt) · [单字节实验](../tests/fieldlink/branch/README.txt)

## 选用哪个包

发布记录中的文件名和大小可用于核对本地交付物。Git 仓库保留源代码、构建配方和验收数据。完整包在本地构建，使用固定版本的上游资料。先独立核对 ZIP 的 SHA-256，再将整个包解压到本地可写短路径。只处理可信源码和工具。

| 文件 | 用途 | 入口 |
| --- | --- | --- |
| LeanAsm-Fields-Test.zip | 小规模试跑，检查 28 个样例模块、3 个 musl 启动对象和 32 份 Windows 链接输入 | Windows 运行 `Win7-Test.cmd`，Linux 运行 `sh Linux.sh` |
| LeanAsm-Fields-Complete-Windows-x64.zip | 现代 Windows，解压后另留约 22 GB | `Build.cmd --batch`，看新建的 Boot 目录下的 MATCH.txt |
| LeanAsm-Fields-Complete-Linux-x64.zip | 生成七个 Linux 程序，解压后另留约 20 GiB | 在 Windows 运行 `Full.cmd --batch`，在 Linux 运行 `sh Full.sh` |
| LeanAsm-CMove.zip | 修改一条条件传送指令，校验完整对象并运行八组布尔输入 | `Flip.cmd --batch` 或 `sh Flip.sh` |

Windows 7 SP1 x64 目前有 PE 静态检查结果。请在目标机记录系统版本，运行小包的 Win7-Test.cmd，保存新建的 Fields 目录中的 Report.txt。六行 PASS 和退出码 0 代表该机完成这次自测。起始程序和新生成的七个 PE 工具分别有 11 和 55 个不同导入。完整 Lean 和编译工具仍使用现代 Windows 接口。

Linux 使用 x86-64。解压软件丢失执行权限时，在包内运行 `chmod +x Linux/lean-*`。Full.sh 完成后，用 `sh Smoke.sh 结果目录 MUSL根目录` 试运行。Shared.sha256 固定了 musl 加载器和十份动态库，Names.txt 记录运行时文件名。结果目录和 sysroot 要分别提供。程序内的 Lean 和 Mathlib 代码取自汇编，目标系统的动态依赖仍要匹配。

## 从模块到可执行文件

1. [lean-fieldpack](../linux/lean-pack.s) 从 12,120 个模块组装索引库、程序入口和验证文件。Windows 和 Linux 都能还原两种格式，也能从结果导回原始汇编。每个平台的库和配套文件共 22 份。
2. [lean-fieldlib](../linux/lean-reloc.s) 读取 29 个库和 3 个启动对象的文本。普通对象有 3,041 个代码成员和 589 个数据成员。另有 10,371 个短导入成员使用 `.import`。共 66,062,337 字节的链接输入经过独立核对。
3. [Windows 驱动](../windows/Bootstrap-Fields.cmd) 先从两个起始程序生成 46 个对象和 10 个工具。第二代重建得到完全相同的结果。再链接 25 份 Lean 输出和 179 份 Elan 输出。数量含库、对象和程序。Elan 的 785 个输入来自 Rust。保留的 LakeMain.exe 和 lake.exe 内容相同。
4. Windows 上对同一命题使用两个证明，检查公开模块、检查表、C 与 IR 相同，私有和编辑器分片变化。错误证明必须失败。Linux 和 Windows 上都核对 264 组 Mathlib 结果并拒绝非法参数。Linux 检查生成的 C 与固定参考一致并拒绝错误证明。
5. 本机的[离线入口模板](../tests/fieldlink/Start.html)包含两种对象格式的布尔实验。将文件放在本地交付目录根部即可使用相对链接。只有模板的源码副本也能离线切换输入和查看计算过程，包、旧版页面及实测记录的链接需要完整本地目录。

## 复建工具

先按[Windows](../windows/README.md)或[Linux](../linux/README.md)配置 GNU binutils 和 Python。以下各输出目录都使用尚不存在的新名字。在仓库根目录执行。

```powershell
python -B windows/build_fixed.py --fields --out win-pack
python -B windows/build_reloc.py --fieldlib --out win-lib
python -B windows/build_reloc.py --fields --out win-seed
python -B tests/fieldlink/check_link.py win-pack/lean-fieldpack.exe win-lib/lean-fieldlib.exe
```

```sh
make -C linux -j2 fields field-link
make -C linux test-field-link
```

包的上游输入分别取自[第 151 阶段的两套汇编](FIELDS.md)、[第 148 阶段 Windows 完整包](../windows/LIBRARY.md)和[第 147 阶段 Linux 完整包](REPACK.md)。保留各自目录中的索引、计划、许可和摘要清单。下例中 Fields-151/Windows 和 Fields-151/Linux 分别是含 Catalog.tsv 的目标目录。LeanAsm-Library 与 LeanAsm-Repack-Linux-x64 是两套旧版完整包的根目录。编译 Windows 驱动时要能使用前述 GNU 工具。

```powershell
python -B tools/field_inputs.py Fields-151/Windows LeanAsm-Library win-inputs
python -B tools/field_inputs.py Fields-151/Linux LeanAsm-Repack-Linux-x64 linux-inputs
python -B windows/bootstrap_fields.py --old LeanAsm-Library --inputs win-inputs --seed win-seed --packer win-pack --library win-lib --output LeanAsm-WinFields
python -B tools/repack_zip.py LeanAsm-WinFields LeanAsm-Fields-Complete-Windows-x64.zip --fields
```

制作双平台样例时，先把 win-pack 和 win-lib 中的 fieldpack.o、fieldlib.o、lean-fieldpack.exe 和 lean-fieldlib.exe 放进同一个新目录 win-tools。Linux 生成的对应程序和两个对象放在 linux-tools，lean-fields 和 fields.o 放在 linux-seed。Frames.html 是第 151 阶段随包的栈展开页。

```powershell
python -B tools/field_tools.py --old LeanAsm-Repack-Linux-x64 --seed-windows win-seed --seed-linux linux-seed --windows win-tools --linux linux-tools --output tool-inputs
python -B tools/field_kit.py --old LeanAsm-Repack-Linux-x64 --tools tool-inputs --windows win-inputs --linux linux-inputs --frames Frames.html --licenses LeanAsm-Library/Inputs/Lean-Rebuild/LICENSES --output LeanAsm-Fields-Test.zip
python -B tools/field_kit.py --full --old LeanAsm-Repack-Linux-x64 --tools tool-inputs --windows win-inputs --linux linux-inputs --frames Frames.html --licenses LeanAsm-Library/Inputs/Lean-Rebuild/LICENSES --output LeanAsm-Fields-Complete-Linux-x64.zip
python -B tools/branch_example.py LeanAsm-Fields-Test LeanAsm-Slice VerifyAssembly.exe LeanAsm-CMove.zip
```

最后一条命令需要解压的小包、第 145 阶段的 LeanAsm-Slice 及第 143 阶段的校验器。生成的程序只在各自系统实际运行。测试将调用位置和目标地址固定，只改变 `cmove eax, edx` 的一个字节。两个完整目标文件的变化都为 `44 → 45`。Windows EXE 还会更新 PE 校验和。原版退出码 150，实验版 40，均是八个返回位组成的数。

## 还原的范围

Lean 4 编译器主体用 Lean 编写，内核与运行时包含 C++。选择 C 后端时，可执行定义经过 IR 生成 C。用 C 编译器的 `-S` 先输出汇编，或用 `-c` 生成目标文件再反汇编，入口不同。两个过程可得到相同机器码。这里还保留符号、重定位、数据字段、展开记录和填充。普通反汇编列表无法单独提供这些信息。

`.field64` 是本项目的文本格式，使用 lean-fields 或相应的打包工具。原始宏、注释、源码变量名和 Lean 的证明项通常无法从目标文件恢复。固定布局和参考摘要来自已验证版本。按这些布局重建程序还保留上游实现，没有宣称手写内核已覆盖全部 Lean 语义。
