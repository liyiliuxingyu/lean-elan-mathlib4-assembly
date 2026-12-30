# Windows 离线包

| 使用场景 | 压缩包 | 解压后打开 |
| --- | --- | --- |
| Windows 7 x64 兼容性自测或只试用汇编工具 | `LeanAsm-Win7-x64.zip` | `LeanAsm/Win7-Test.cmd` |
| 现代 Windows x64 离线开发 | `LeanAsm-Windows-Complete-x64.zip` | `LeanAsm/Test-All.cmd` |

第 123 阶段两套包都能从 `LeanAsm/Start.html` 打开离线导航。建议使用短路径。完整包使用 ZIP64，解压并完成一次测试建议预留 35 GB。保留整个目录，避免与旧版混合。各脚本支持 `--batch`，通过退出码 0 报告成功。每次从新目录运行构建，保留失败现场。

解压前用独立[汇编校验器](VERIFY.md)核对 ZIP。解压后也可先用 `--programs` 检查清单里的 EXE 和 DLL，再用默认模式核对所有文件。完整包有 89,103 个文件，便携包有 906 个，均含顶层校验清单。校验器单独分发以避免发布包包含自身的哈希值。

## 从 C 到机器码

三个例子在两套包里都可以单独自测，无需浏览器或联网。以下命令从解压后的 `LeanAsm` 目录运行。

```bat
LeanAsm-From-C\Win7-Test.cmd
LeanAsm-Mathlib-C\Windows\Byte-Table.exe 7
LeanAsm-Add8\Windows\Add8.exe 255 1
```

第一组会改动生成的 C 并验证程序输出。第二条运行六个字节函数，输入和六个结果依次为 `7 0 0 0 0 0 7`。第三条把两个 8 位数相加，输出 `0 1`，低字节为 0，向高位进 1。打开后两个目录里的 `Demo.html` 可以逐步查看输入、代码和结果。加法器自测覆盖含进位输入的全部 131,072 种组合。

## 先用便携部分

1. 打开 `Module-Map.html`，按模块名或定理名定位，查看 Windows COFF 与 Linux ELF64 的大小、指令数和复核记录。浏览器只读本地数据。定理查询和便携自测无需浏览器。
2. 在 `LeanAsm-Theorems` 运行 `Find-Theorem.cmd`，例如输入 `Nat.le_trans`。索引来自第 117 阶段，手写检查器通过 13,739 条，另有 572,065 条暂不支持。用 `LeanAsm-Kernel/Win7-Test.cmd` 重新检查内置样例，观察两版程序的区别。全量模块文件另存，查看[查询与提取](../tests/export/LOOKUP.md)。
3. 用 `Test-UInt64.cmd` 检查改动常数后程序输出如何从 22 变成 32。`Test-Mathlib.cmd` 分别核对两端 `Mathlib.Data.UInt` 的目标文件、汇编和清单。
4. 用 `LeanAsm-Assembly-Build/Win7-Test.cmd` 从三个程序重建 38 个工具和 7 个 Elan 别名，再用第一轮的结果重做一遍。每轮比较 157 个目标文件和 45 个程序。
5. 根目录的 `Win7-Test.cmd` 汇总 14 组测试。检查 `Check-*/Report.txt` 最后一行，包括本机系统版本的完整日志可用于排查。打包时对 69 个 Windows 程序核对 PE32+、系统版本、子系统和调用的系统函数。Windows 7 x64 的真实运行结果仍需在目标机上确认。

## 继续使用完整版

- `Nat-Routes/Rebuild.cmd` 在完整 SDK 上读取 `Init.Data.Nat.Basic` 的真实源码，重新生成 C 和五份编译产物。它检查 `Nat.add_comm`，分别生成两套原生目标，比较直接编译、编译器汇编、由目标文件还原的汇编三条路径。
- `Test-Bootstrap.cmd` 调用[三程序重建](BOOTSTRAP.md)。新生成的 Lean 编译同一定理的两种证明，再运行[六次目标文件比较](proof-code/Compare.cmd)。只改变证明，C 和同一目标平台的机器码不变。改变计算，两个平台的目标文件都变化。错误证明需要在生成 C 前被拒绝。
- `Lean-Builder/LeanAsmStudio.exe` 是带 C 和汇编预览的中文构建窗口。使用随包 Lean 4.39、Mathlib4、Clang 和汇编工具。`LeanAsm-Windows-x64/LeanAsm.exe` 是独立的汇编窗口，支持较小的计算子集。
- 从根目录运行 `LeanAsm-Mathlib-C\Full.cmd .`、`LeanAsm-Add8\Full.cmd .`，分别重建 `Mathlib.Data.UInt` 和 `Mathlib.Data.Bool.Basic`。脚本重新生成 C、汇编和两种平台的目标文件。
- `Test-All.cmd` 的第 1 步执行 14 组便携测试，后面 11 步执行完整测试，合计 25 组。保留 `Full-*/Report.txt` 和 `Check-*/Report.txt`。内核复核为抽样，完整依赖图另有独立的[统计](../tests/v5/LIBRARY_RESULTS.tsv)。

## 在已有发布输入上复现

本仓库保存源码、脚本和小型测试。下面的打包步骤还需要已验证的本地二进制输入，文件名和 SHA-256 见 [distribution.py](distribution.py)。第 112 阶段提供固定发布基线，第 114 阶段提供 Nat 双平台例子，第 117 阶段提供汇编命令、证明检查器、定理查询与模块数据，第 118 阶段提供构建工具和上游重建输入，第 120 到 122 阶段提供[从 C 编译](../lean4/FROM-C.md)、[Mathlib 字节函数](../lean4/SCALAR.md)和[加法器](../lean4/FLOW.md)。保留原始目录名，例如 `outputs/Stage118/LeanAsm-Bootstrap.zip`。先准备空的输出路径。

```console
python -B windows/distribution.py --inputs outputs --output new/LeanAsm-Win7-x64.zip
python -B windows/distribution.py --inputs outputs --output new/LeanAsm-Windows-Complete-x64.zip --full --reserve-mib 8192
```

打包程序核对输入摘要，更新嵌套清单，逐文件重新读取归档。完整包保留日常 SDK，用新的重建目录替代旧的两套独立启动目录。检查器要求重建目录中的 14,095 个文件与第 118 阶段一致，也会核对三件起始工具、SDK 构建器和便携组件中的同名程序。使用 `--reserve-mib` 可以在可用提交内存较低时暂停读写。测试后按清单校验发布文件时，忽略额外产生的输出目录。
