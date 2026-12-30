# 按定理名找到两个平台的汇编模块

[使用说明](Lookup.txt) · [共用汇编](../../lean4/module-proofs.inc) · [Windows 入口](../../windows/lean-module.s) · [Linux 入口](../../linux/lean-module.s)

完整解压 `LeanAsm-Theorems.zip`。进入 `LeanAsm-Theorems` 后，Windows x64 可以双击 `Find-Theorem.cmd`。按回车试一下 `Eq.symm`，输入 `/m` 可改查模块，`/p` 按前缀查找，`/n` 按完整名称查找，`/q` 退出。脚本不需要安装 Lean 或 Python。

```bat
lean-module.exe --theorem Theorems.tsv Eq.symm
lean-module.exe --theorem Theorems.tsv Nat.succ_mul
lean-module.exe --theorem Theorems.tsv Set.ext
lean-module.exe --prefix Theorems.tsv Bool.bne
lean-module.exe --proofs Theorems.tsv m007978
```

Linux x86-64 将 `lean-module.exe` 换成 `./lean-module`。解压程序如未保留执行权限，先运行 `chmod +x lean-module`。在 Linux 上用 `sh Test-Lookup.sh` 自测。在 Windows 上运行 `Win7-Test.cmd`，查看新建目录中的 `Report.txt`。Windows 7 x64 仅做静态检查，仍待实机验证。

| 定理 | 提取编号 | 完整模块名 | 手写汇编检查器的记录 |
| --- | --- | --- | --- |
| `Eq.symm` | `m000655` | `Init.Prelude` | 通过 |
| `Nat.le_trans` | `m000655` | `Init.Prelude` | 第 117 阶段通过 |
| `Nat.succ_lt_succ` | `m000300` | `Init.Data.Nat.Basic` | 第 117 阶段通过 |
| `Nat.pow_pos` | `m000655` | `Init.Prelude` | 第 124 阶段通过 |
| `Nat.add_left_comm` | `m000300` | `Init.Data.Nat.Basic` | 第 124 阶段通过 |
| `Nat.succ_mul` | `m000300` | `Init.Data.Nat.Basic` | 第 125 阶段通过 |
| `Nat.mul_comm` | `m000300` | `Init.Data.Nat.Basic` | 第 125 阶段通过 |
| `Char.ofNat._proof_1` | `m000655` | `Init.Prelude` | 第 125 阶段通过 |
| `Nat.add_comm` | `m000300` | `Init.Data.Nat.Basic` | 第 114 阶段通过 |
| `Set.ext` | `m007893` | `Mathlib.Data.Set.Defs` | 检查证明时遇到暂不支持的商类型 `Quot` |

`unit` 行给出编号、模块全名、Windows 和 Linux 的指令数、Windows 和 Linux 的重定位数。`checked` 和 `unsupported` 行保留[原始诊断](../v5/DIAGNOSTICS.md)。`--proofs` 还会列出 `module` 行，分别给出总数、通过、暂不支持及拒绝的条数。空模块也有行。

命令按 UTF-8 字节区分大小写。`--theorem` 保留同名记录，例如 `Ne.eq_1` 有 67 条。`--prefix` 按报告顺序显示前 50 条，如果还有匹配会提示缩小范围。成功返回 0，输入错误返回 1，未匹配返回 2。每次只读一次索引，核对长度和整份内容的 SHA-256 后才在内存中查询。报告文件须保留 LF 行尾。

## 从查询转到目标文件

在含两个第 102 阶段模块包的目录中，用查询得到的编号[直接提取](EXTRACT.md)。每次使用新的输出目录。

```bat
lean-module.exe --extract LeanAsm-Modules-Windows-x64.zip m000300 WinNat
lean-module.exe --extract LeanAsm-Modules-Linux-x64.zip m000300 LinuxNat
```

这会分别取出模块的 `Code.s`、`Module.o` 和 `Listing.txt`。证明在编译期间通常会被擦除，因此查到所在模块并不保证同名符号还在机器码中。要复核证明，仍应使用原始的 `.olean` 和依赖。参见[证明实验](../../windows/proof-lab/)。

这份索引保留[第 125 阶段完整导入图](../v5/CONGRUENCE.md)的结果，12,120 个模块共 585,804 条定理记录，其中 15,077 条通过、570,727 条暂不支持、0 条拒绝。查询一次只读取既有记录，不能计为一次新的内核复核。

第 125 阶段的程序保留第 113、114、117、124 阶段的原始 `Theorems.tsv` 读取能力。五份表分别绑定文件长度和完整摘要。`Nat.add_comm` 从第 114 阶段开始通过。`Nat.le_trans` 和 `Nat.succ_lt_succ` 在前两份表里都停在 `Nat.LE.below`，第 117 阶段通过。`Nat.succ_mul` 与 `Nat.mul_comm` 在第 125 阶段通过。`UInt8.toUInt64._proof_1` 仍处在内核深度上限。

## 构建与复验

原生程序的构建方式沿用[模块读取器](EXTRACT.md)。Windows 构建脚本为 [module_tools.py](../../windows/module_tools.py)，Linux 为 [build-module.sh](../../linux/build-module.sh)。以下 Python 命令只用于构建和交叉验证。

用固定的 Lean 4.39 依赖和第 125 阶段的 `lean-v5-check --explain --library --lean-path` 生成 `details.tsv`，参考[诊断文档](../v5/DIAGNOSTICS.md)。使用原有模块顺序。为防止把别的快照混入报告，生成器核对固定报告和两份模块索引的摘要。

```sh
python3 -B tests/export/proof_index.py --windows LeanAsm-Modules-Windows-x64.zip --linux LeanAsm-Modules-Linux-x64.zip --report details.tsv --out Theorems.tsv
python3 -B tests/export/proof_lookup.py ./build/linux-module/lean-module Theorems.tsv
python3 -B tests/export/proof_package.py --win lean-module.exe --elf ./build/linux-module/lean-module --catalog Theorems.tsv --modules LeanAsm-Modules-Windows-x64.zip --out LeanAsm-Theorems.zip
```

[索引生成器](proof_index.py)按完整模块名关联三个输入，检查两边编号和模块集合，逐项核对每个模块的统计。`Mathlib.Data.UInt` 在报告中排在从零起算的第 7560 位，提取编号是 `m007978`。五个程序条目使用程序名。按报告顺序或 ZIP 行号直接生成编号会误配。

[跨平台测试](proof_lookup.py)从表中独立生成预期输出，核对中文系统上的 Unicode 名称、空模块、重复名称、两种前缀长度、错误文件及无匹配的退出码。最后一个字节被改动时，查询靠前的定理也必须失败且不输出任何记录。[打包程序](proof_package.py)保留两个平台的程序、上游许可、Win7 静态审计和清单。
