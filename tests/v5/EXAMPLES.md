# 用同一批模块测试 Windows 和 Linux

第 128 阶段重新编译的[八个样例](#样例清单)合计有 125 条定理。两套手写汇编检查器读取相同的 Lean 4.39 模块，分别把逐条结果与包内的参考报告作字节比较。运行离线包只需要对应的 x64 系统和自带的命令行工具。

第 109 阶段的 Windows 套件仍固定使用原来的 7 个模块和对应程序。它有 114 条定理，94 条通过，20 条暂不支持。请把新版样例解压到新目录，保留原包内的参考报告。

## 解压后运行

在 Windows 上双击 [Test-Examples.cmd](Test-Examples.cmd)。在脚本中调用时可使用 `Test-Examples.cmd --batch`。第 109 阶段的脚本会保留已有报告，连续启动时最多另试 32 个目录名。Linux 上在解压目录运行 `sh Test-Examples.sh`。如果解压时丢失了文件权限，先执行 `chmod +x bin/lean-v5-check`。

成功时最后一行为

```text
PASS - 8 named proofs and 125 verdicts, 104 checked, 21 unsupported, 0 rejected
```

脚本先在每个模块检查一条定理，再检查该模块的全部定理。8 条指定的定理已计入总数。输出目录会显示在第一行，里面是本次实际生成的 TSV 文件。参考报告保存在 `reports`。Windows 7 x64 仍需实机验证。

第 110 阶段保留原始结果，103 条通过、22 条暂不支持。第 128 阶段将同样的八份源码重新编译，使用第 125 阶段的两套检查器。`Scoped.far` 由超出内核检查限额变为通过，`Scoped.farDeep` 仍记为暂不支持。其余 124 条结果保持一致。

## 样例清单

| 源码 | 单独检查 | 通过 | 暂不支持 | 用途 |
|---|---|---:|---:|---|
| [SmallNat](SmallNat.lean) | `SmallNat.t` | 12 | 1 | 区分自然数 64 与 65 |
| [Heterogeneous](Heterogeneous.lean) | `Heterogeneous.add` | 13 | 3 | 二元运算的输入和输出可有不同类型 |
| [DataFields](DataFields.lean) | `DataFields.cast` | 14 | 3 | 固定类型出现在不同的参数位置 |
| [Bounded](Bounded.lean) | `Bounded.value` | 22 | 6 | 带边界证据的记录 |
| [Indexed](Indexed.lean) | `Indexed.enter` | 11 | 5 | 构造器与命题索引 |
| [Rigid](Rigid.lean) | `Rigid.long` | 9 | 2 | 重复引用和深度边界 |
| [Shared](Shared.lean) | `Shared.depth10` | 13 | 0 | 复用[封闭表达式的类型](INFERRED.md) |
| [Scoped](Scoped.lean) | `Scoped.four` | 10 | 1 | 复用[依赖绑定环境的类型](SCOPED.md) |

可以在 Windows 包的解压目录单独查看 [引用深度测试](RIGID.md)。

```bat
set "LEAN_PATH=examples"
bin\lean-v5-check.exe --explain examples\Rigid.olean Rigid.limitOk --lean-path
echo %ERRORLEVEL%
bin\lean-v5-check.exe --explain examples\Rigid.olean Rigid.afterShort --lean-path
echo %ERRORLEVEL%
```

第一条返回 0，第二条返回 1，报告中含有 `reference-limit`。第 108 阶段的 `Shared` 模块全部通过，使用 `--all` 返回 0。其余 7 个模块含有暂不支持的边界情形，预期返回 1。脚本同时核对退出码和每条定理的报告。改动 `.lean` 后，需要重新生成 `.olean` 及其分片才能看到新的判断。

## 从源代码制作离线包

在仓库根目录运行 [pack_examples.py](pack_examples.py)。准备 Python 3.12、此版本的 Windows 和 Linux 发布包，以及 Lean 4.39 工具链副本。请把下面的示例路径换成本机的实际副本和发布包所在目录。

```bat
set "LEAN_COPY=D:\LeanCopy"
set "DIST=D:\LeanAsmPackages"
if not exist build\scratch mkdir build\scratch
python -B tests/v5/pack_examples.py build/windows/bin/lean-v5-check.exe ^
  --windows "%DIST%\LeanAsm-Windows-x64.zip" ^
  --linux "%DIST%\LeanAsm-Linux-x64.tar.gz" ^
  --toolchain "%LEAN_COPY%" --scratch build/scratch ^
  --output "%DIST%\LeanAsm-Examples-125.zip"
```

脚本核对工具链的提交号 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`，在临时目录编译全部样例，保留编译模块、源码、用于检查的 Init.Prelude 分片、许可、报告和两个检查器。用来生成参考报告的程序必须与包内同平台程序逐字节相同。临时目录和新 ZIP 都要放在工具链副本之外，已有 ZIP 不会被覆盖。ZIP 里有 `SHA256SUMS.txt`，可以在 Linux 解压目录运行 `sha256sum -c SHA256SUMS.txt`。
