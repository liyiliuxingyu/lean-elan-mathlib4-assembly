# 用独立汇编程序核对 Windows 发布文件

`VerifyAssembly.exe` 是和整合包分开放置的 Windows x64 校验工具。把发布压缩包或解压后的目录拖到程序上，即可读取并核对文件。检查完成后按回车关闭。它只读输入，不解压、不运行被检查的程序，也不要求安装 Lean、Elan 或 Python。

## 移动前后怎么检查

先从可信来源取得校验器和[发布清单](verify-packages.json)。建议先查压缩包，再查解压目录。以下命令在放有校验器的目录里执行，请换成自己的路径。

```powershell
.\VerifyAssembly.exe --batch .\LeanAsm-Windows-Complete-x64.zip
.\VerifyAssembly.exe --batch '.\完整版 91\LeanAsm'
.\VerifyAssembly.exe --batch --sources '.\完整版 91\LeanAsm'
```

- **压缩包**按实际长度和整个文件的 SHA-256 识别，文件名可变。与内置记录相同会显示 `PASS - archive matches`。从同一套源码重新打包时，如果压缩设置、工具或输入版本有变化，也可能得到不同的哈希。
- **目录**要指向含校验清单的那一层。程序先核对清单本身的长度与哈希，再检查其中列出的文件。每 4,096 个文件报告一次进度。测试生成的 `Run-*` 等额外文件不在检查范围内。检查失败时可按输出的相对路径定位文件。
- **只看重建输入**时加 `--sources`。它仍核对清单，但只检查重建目录里的 `.s`。这一步不验证工具、许可和链接布局，完整验收应再执行目录检查。
- **仅计算哈希**时用 `.\VerifyAssembly.exe --batch --sum 路径`。这个选项接受其他普通文件，结果应与独立来源的 SHA-256 对照。成功计算哈希不代表发布版本匹配。

`--batch` 省去回车等待。正常通过返回 0，文件缺失、内容不符、未知版本或读取失败返回 1，参数错误返回 2。PowerShell 可查看 `$LASTEXITCODE`。遇到磁盘断开或程序异常退出，应重新检查。使用稳定的本地路径和可信的输入目录，检查期间请勿编辑或移动文件。

| 支持的解压目录 | 清单文件 | 清单内文件数 | 重建用汇编文件数 |
| --- | --- | ---: | ---: |
| `Lean-Rebuild` 第 89 阶段 | `SHA256SUMS` | 12,417 | 12,326 |
| `Elan-Rebuild` 第 90 阶段 | `SHA256SUMS.txt` | 1,617 | 785 |
| `LeanAsm` 第 91 阶段 | `SHA256SUMS.txt` | 88,374 | 13,111 |

上述文件数不含各自顶层的清单。新版 Windows 整合包实际共 88,375 个文件。便携版只检查第 88 阶段 ZIP，运行测试仍使用整套便携目录下的 [Win7-Test.cmd](Win7-Test.cmd)。Windows 7 x64 尚待实机验证。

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

[测试程序](../tests/export/verify_check.py)单独编译小型测试清单，检查两种清单文件名、中文路径、空文件、哈希块边界、读取方式切换、源文件变动以及清单内容和名称错误。正式版只使用发布清单中的记录。更新清单之前，应独立复核发布 ZIP 及其内部记录。验收新版整合包还需执行[七组功能测试](COMPLETE.md#整合包回归测试)。
