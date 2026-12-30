# 用独立汇编程序核对 Windows 发布文件

`VerifyAssembly.exe` 是和整合包分开放置的 Windows x64 校验工具。把发布压缩包或解压后的目录拖到程序上，即可读取并核对文件。检查完成后按回车关闭。它只读输入，不解压、不运行被检查的程序，也不要求安装 Lean、Elan 或 Python。

## 移动前后怎么检查

先从可信来源取得校验器和[发布清单](verify-packages.json)。建议先查压缩包，再查解压目录。以下命令在放有校验器的目录里执行，请换成自己的路径。

```powershell
.\VerifyAssembly.exe --batch .\LeanAsm-Windows-Complete-x64.zip
.\VerifyAssembly.exe --batch '.\完整版 128\LeanAsm'
.\VerifyAssembly.exe --batch --programs '.\完整版 128\LeanAsm'
.\VerifyAssembly.exe --batch --objects '.\完整版 128\LeanAsm'
.\VerifyAssembly.exe --batch --sources '.\完整版 128\LeanAsm'
```

- **压缩包**按实际长度和整个文件的 SHA-256 识别，文件名可变。与内置记录相同会显示 `PASS - archive matches`。从同一套源码重新打包时，如果压缩设置、工具或输入版本有变化，也可能得到不同的哈希。
- **目录**要指向含校验清单的那一层。程序先核对清单本身的长度与哈希，再检查其中列出的文件。每 4,096 个文件报告一次进度。测试生成的 `Run-*` 等额外文件不在检查范围内。检查失败时可按输出的相对路径定位文件。
- **只看程序**时加 `--programs`，校验清单和其中列出的全部 `.exe`、`.dll`，适用于下表中登记了程序数量的目录。
- **只看目标文件**时加 `--objects`，按扩展名核对 .o 和 .obj，忽略英文字母大小写。可核对 128 便携版 37 个、完整版 48 个、独立 Pairs 包 16 个或 Signs 包 4 个。其他目录缺少固定目标数量时返回 1。每次只读指定类型的文件，完整核对仍需默认模式。
- **只看汇编文件**时加 `--sources`，检查清单和 `.s`。第 91 阶段仅检查 Lean 和 Elan 的重建目录。快速检查都不覆盖其他资源，完整验收仍需默认目录检查。
- **仅计算哈希**时用 `.\VerifyAssembly.exe --batch --sum 路径`。这个选项接受其他普通文件，结果应与独立来源的 SHA-256 对照。成功计算哈希不代表发布版本匹配。

`--batch` 省去回车等待。正常通过返回 0，文件缺失、内容不符、未知版本或读取失败返回 1，参数错误返回 2。PowerShell 可查看 `$LASTEXITCODE`。遇到磁盘断开或程序异常退出，应重新检查。使用稳定的本地路径和可信的输入目录，检查期间请勿编辑或移动文件。

| 发布版本 | 解压目录 | 清单文件 | 记录 | 汇编 | EXE 和 DLL |
| --- | --- | --- | ---: | ---: | ---: |
| Lean 89 | `Lean-Rebuild` | `SHA256SUMS` | 12,417 | 12,326 | — |
| Elan 90 | `Elan-Rebuild` | `SHA256SUMS.txt` | 1,617 | 785 | — |
| Complete 91 | `LeanAsm` | `SHA256SUMS.txt` | 88,374 | 13,111 | — |
| Win7 119 | `LeanAsm` | `SHA256SUMS.txt` | 759 | 185 | 50 |
| Complete 119 | `LeanAsm` | `SHA256SUMS.txt` | 88,956 | 13,347 | 81 |
| LeanAsm-From-C 120 | `LeanAsm-From-C` | `SHA256SUMS.txt` | 24 | 3 | 5 |
| LeanAsm-Mathlib-C 121 | `LeanAsm-Mathlib-C` | `SHA256SUMS.txt` | 63 | 26 | 7 |
| LeanAsm-Add8 122 | `LeanAsm-Add8` | `SHA256SUMS.txt` | 55 | 18 | 7 |
| Win7 123 | `LeanAsm` | `SHA256SUMS.txt` | 905 | 232 | 69 |
| Complete 123 | `LeanAsm` | `SHA256SUMS.txt` | 89,102 | 13,394 | 100 |
| Kernel 125 | `LeanAsm-Kernel` | `SHA256SUMS.txt` | 124 | 4 | 2 |
| Theorems 125 | `LeanAsm-Theorems` | `SHA256SUMS.txt` | 23 | 0 | 1 |
| Pairs 126 | `LeanAsm-Pairs` | `SHA256SUMS.txt` | 94 | 27 | 9 |
| Signs 127 | `LeanAsm-Signs` | `SHA256SUMS.txt` | 55 | 14 | 7 |
| Examples 128 | `LeanAsm-Examples` | `SHA256SUMS.txt` | 51 | 0 | 1 |
| Assembly Build 128 | `LeanAsm-Assembly-Build` | `SHA256SUMS.txt` | 174 | 157 | 3 |
| Win7 128 | `LeanAsm` | `SHA256SUMS.txt` | 1,058 | 274 | 85 |
| Complete 128 | `LeanAsm` | `SHA256SUMS.txt` | 89,255 | 13,436 | 116 |

记录总数不含对应的顶层清单。未包含汇编的目录在 `--sources` 模式下返回 1。短横线表示旧清单未提供该选择方式。给程序传入未解压的 ZIP 时使用默认模式。使用内置的已知哈希检查内容一致性，校验器本身需要来自可信渠道。Windows 7 x64 仍待实机复验。

## 离线重建校验器

解压独立的 `Verify-Assembly.zip`。在 `Verify-Assembly` 目录运行 `Rebuild.cmd "D:\Win7-128\LeanAsm"`，参数可换成可信的第 128 阶段完整版目录。脚本先检查程序清单，再借用包内的三个汇编工具，把两份可重组的汇编恢复成 AMD64 COFF，并与两份输入往返比对。接着重新链接，逐字节比较两个校验器，再对比它们的程序与目标文件检查报告。

## 在开发副本中构建和复验

[校验器](verify.s)直接调用 Windows 文件接口和项目已有的 [SHA-256 汇编实现](../mathlib4/sha256.s)。小文件读入固定缓冲区，大文件用只读文件映射。目录清单最大 16 MiB。支持固定清单中的 UTF-8 相对路径，读取成员时会核对实际打开的路径。工具不会按任意第三方清单遍历本机目录。

在源码根目录使用 Python 3.11 或更新版本，准备 MinGW x64 的 GNU as 和 ld。为 `--out` 指定新文件。

```powershell
python -B windows/verify_build.py --out ..\VerifyAssembly.exe
python -B tests/export/verify_check.py --fixtures
python -B tests/export/verify_check.py --exe ..\VerifyAssembly.exe `
  ..\Stage89\Lean-Rebuild-Windows-x64.zip ..\Stage90\Elan-Rebuild-Windows-x64.zip `
  ..\Stage91\LeanAsm-Windows-Complete-x64.zip
```

[测试程序](../tests/export/verify_check.py)单独编译小型测试清单，检查两种清单文件名、中文路径、空文件、哈希块边界、.o 与 .obj 的选择和损坏测试、读取方式切换、源文件变动以及清单内容和名称错误。正式版只使用发布清单中的记录。更新清单之前，应独立复核发布 ZIP 及其内部记录。复验第 128 阶段整合包还需执行[本机自测](DISTRIBUTION.md)。

在开发副本里复现双路线构建时，先准备三个手写汇编工具。下列命令把两份对象的汇编、校验值和第二次生成的程序保存在新目录。GNU 和项目工具的同一版本输出必须一致。

```powershell
$kit = 'D:\Win7-128\LeanAsm'
python -B windows/verify_build.py --out out\gnu\VerifyAssembly.exe `
  --tools "$kit\LeanAsm-Assembly-Build\bin" --native out\verifier
Copy-Item windows\distribution\Verify-Rebuild.cmd out\verifier\Rebuild.cmd
.\out\verifier\Rebuild.cmd $kit --batch
python -B tests/export/verify_check.py --exe out\verifier\VerifyAssembly.exe $kit
```
