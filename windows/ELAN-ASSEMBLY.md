# 从 609 份汇编恢复 Windows Elan 4.2.4

已取得可信的 `Elan-Windows-x64-Assembly.zip` 时，只需在现代 Windows x64 上准备 Python、MSYS2 CLANG64 和 MinGW-w64 GCC 的独立副本。默认模式从汇编重新生成 Rust 标准库中参与链接的代码，无需安装 Rust、Cargo、Lean 或 Elan。系统动态库、MinGW 的启动代码、链接器和支撑库仍需使用原工具链。此包的目标是 `x86_64-pc-windows-gnu`，Windows 7 的自测范围见[便携版说明](README.md)。

## 从源码包到 EXE

以下命令从仓库根目录执行，用 PowerShell。按实际位置设置变量。实测用 Python 3.11 以上、Clang/LLVM 23.1.7、GCC 16.2.0。只处理自己信任的源码和工具，先核实 ZIP 校验值。更换构建位置可能改变 Rust 嵌入的路径，重编时请使用同一轮构建的摘要。

```powershell
$src = '..\exports\Windows\Elan\Sources\Elan-Windows-x64-Assembly.zip'
$llvm = '..\copy\clang64\bin'
$gcc = '..\copy\mingw64\bin'
$dest = '..\from-assembly\Elan'
$ref = Get-Content -Raw tests/export/ELAN-ASSEMBLY.json | ConvertFrom-Json
$common = @('--sha256', $ref.archive, '--llvm', $llvm, '--mingw', $gcc, '--jobs', '2')

python -B windows/elan_sources.py check $src --sha256 $ref.archive
python -B windows/elan_sources.py restore $src @common --listings --out "$dest\standalone" `
    --regenerated-sha256 $ref.programs.regenerated.sha256
& "$dest\standalone\regenerated\elan.exe" --version
```

执行完每条命令确认 `$LASTEXITCODE` 为零。程序只在所有对象验收完毕后生成输出目录。可选 `--cache` 指向独立缓存，重复执行会先复查源码和对象摘要。`--listings` 在每个汇编文件旁生成带重定位的反汇编。`check` 只检查归档、源文件和清单，不运行程序。

`Elan-Windows-x64-Inspect.zip` 是另一份便于阅读的归档。从 `UNITS.tsv` 找到单元名，再打开 `objects/<单元名>/` 下的 `module.s`、`module.o`、`module.disasm.txt`。例如 `src/elan_init` 是主入口，`std/u00` 来自标准库，`imports/libprng_a_s00000` 是调用系统 API 的导入跳板。要重新组装，应使用第一份源码 ZIP。

## 输入与比较范围

| 汇编输入 | 数量 | 来源 |
| --- | ---: | --- |
| 项目和依赖的 Rust 代码 | 150 | 148 个 crate、主入口和分配器 |
| 原生依赖 | 161 | 归档内 163 个成员按目标内容去重 |
| Windows 导入 | 275 | 从链接映射筛选 251 个函数和 12 对导入描述、结束记录 |
| 符号锚点 | 1 | 只声明外部符号，不带指令 |
| Rust 运行库 | 18 | 已用标准库成员的位码产生 15 份汇编，追加 3 个底层运算单元 |
| 静态数据别名 | 1 | 36 个外部数据指针 |
| ProcessPrng 导入 | 3 | 函数、描述和结束记录 |

[Windows 导入生成器](elan_imports.py)按名称生成汇编，再从汇编结果读取代码、数据和重定位，按 GNU 的节及符号表顺序写回 COFF。原有库中的指令不作为输入。275 个导入对象分别与参考对象相同。无需携带含两万余个成员的整个导入库。新的 148 个项目库从独立对象和有序符号清单生成，不复制 `.rmeta` 或三个未参与链接的导入桩。

[实测记录](../tests/export/ELAN-ASSEMBLY.json)保留两条路线各自的结果。`reference` 使用前四类共 587 份汇编和校验过的 20 个原始 Rust 运行库，EXE 与同一次 Cargo 产物逐字节相同。`regenerated` 使用全部 609 份汇编，标准库从 LLVM 位码重新生成，机器码和最终 EXE 摘要与 Cargo 版有差异。两者各通过 28 项离线命令和代理测试，测试记录的退出码及输出摘要一致。没有据此推断任意输入都等价。

## 从 COFF 定长汇编重新组装

[定长文本工具](../tools/RECOVERY.md#整份运行时目标文件的回编)也覆盖本次 Windows 构建的全部 609 个 Elan 输入。若已有 `Elan-Windows-Images` 目录，可跳过导出。单文件示例使用其中的 `Images\e473.s`，对应 `src/elan_init`。每次输出都选新的路径。

```powershell
$bin = 'build\windows\bin'
$images = 'build\Elan-Windows-Images'
$inspect = '..\exports\Windows\Elan\Sources\Elan-Windows-x64-Inspect.zip'
python -B windows/elan_images.py export $inspect --reader "$bin\lean-object.exe" `
    --assembler "$bin\lean-assemble.exe" --out $images
& "$bin\lean-assemble.exe" "$images\Images\e473.s" build\entry.o
& "$bin\lean-object.exe" --image build\entry.o build\entry.s
& "$bin\lean-assemble.exe" --check build\entry.s build\entry.o
```

[导出器](elan_images.py)检查原构建清单和目标文件摘要。它在临时目录逐个调用 `lean-object --image`，移走原件后只用 `lean-assemble` 写回，再逐字节核对。`UNITS.tsv` 提供单元名和文件编号的对应关系，`IMAGES.json` 列出每份文本、每个对象的摘要和指令统计。目录还含参考清单、组库规则和许可。只有汇编和元数据，不含 `.o`、`.rlib`、`.a` 或可执行文件。

### 直接用汇编程序组库

第 77 阶段的 `Elan-Windows-Images` 已有 `ELAN.tsv` 和 `link.rsp`。第 76 阶段导出的旧目录可以用 [elan_pack.py](elan_pack.py) 生成一个带清单的新副本。`$images` 原目录保持原样。

```powershell
python -B windows/elan_pack.py prepare $images ..\Elan-Windows-Images
```

使用含清单的可信源码包，在仓库根目录运行。先把 `$bin` 指向便携版的 `bin`，`$gcc` 指向配套 MinGW 的 `bin`，`$kit` 指向对应的 `Lean-4.39`。下面只在 `lean-pack` 成功时才开始链接。参数文件使用相对路径，链接器须从新建的输出目录启动。

```powershell
$src = '..\Elan-Windows-Images'
$out = '..\ElanLink'
$driver = (Resolve-Path "$gcc\x86_64-w64-mingw32-gcc.exe").Path
& "$bin\lean-pack.exe" --elan $src $out
if ($LASTEXITCODE -ne 0) { throw 'Elan library build failed' }
Push-Location $out
try {
    & $driver '@link.rsp'
    if ($LASTEXITCODE -ne 0) { throw 'Elan link failed' }
} finally { Pop-Location }
Get-FileHash "$out\elan.exe" -Algorithm SHA256
python -B tests/export/elan_check.py --exe "$out\elan.exe" --kit $kit --out ..\ElanTests
python -B tests/export/elan_pack_check.py --source $src --result $out --tests ..\ElanTests\TESTS.json
```

[归档实现](../tools/PACK.md#重建-windows-elan-的链接输入)在 Windows 和 Linux 下都从 609 份汇编得到同一套 [167 个文件](../tools/elan-inputs.json)。汇编和组库不需要 Python、Rust、LLVM、GNU as 或 ar。最后的 MinGW 驱动只链接这些文件和工具链里的启动对象、运行库、系统导入库。结果对应 [regenerated](../tests/export/ELAN-IMAGES.json) 的 `executable`，同样保留最初 Cargo 版与标准库重建版的区别。另请保留输入目录中的所有许可。

### 生成新目标文件或链接 EXE

在仓库根目录执行。前一条只生成目标文件与两份 Windows 导入库。后面三条会从头重新组装、链接和测试，使用上文的 `$llvm` 和 `$gcc` 变量，另将 `$kit` 指向相配的 `Lean-4.39`。测试在独立目录运行，不接触用户的 Elan 配置。

```powershell
python -B windows/elan_images.py objects $images --assembler "$bin\lean-assemble.exe" --out build\Elan-Objects
python -B windows/elan_images.py restore $images --assembler "$bin\lean-assemble.exe" `
    --llvm $llvm --mingw $gcc --out build\Elan-Linked
python -B tests/export/elan_check.py --kit $kit --exe build\Elan-Linked\regenerated\elan.exe --out build\Elan-Tests
python -B tests/export/elan_image_check.py $images build\Elan-Linked build\Elan-Tests\TESTS.json
```

[逐项复验](../tests/export/elan_image_check.py)比对全部 609 个对象、160 份 `.rlib`、2 个导入库、4 个独立对象、链接参数、EXE 和 28 项测试的报告。这里的 167 个链接输入包括归档、入口与参数文件，不重复累计归档成员。手写汇编程序直接生成 COFF。Python 负责清单、调度和项目归档，标准库归档使用 `llvm-ar`，最终由 MinGW 链接，`llvm-readobj` 复核 DLL。可执行程序属于 [regenerated](../tests/export/ELAN-ASSEMBLY.json) 路线，与对应参考版逐字节相同，仍有上文所述的 Cargo 差异。完整参考值见[验收清单](../tests/export/ELAN-IMAGES.json)。

## 在工作副本中重建源码 ZIP

从头复现时先按 [Elan 构建步骤](ELAN.md#在隔离的工作目录复现)生成 `$d\native`、`$d\notices` 和 `$d\link.txt`。这里使用 Rust 1.100.1 GNU 工具链的副本。组装已生成的源码包则不需要这些输入。归档包含许可和构建清单。部分汇编的字符串中可能有本地构建路径，分享前应自行核对。

```powershell
$src = "$dest\Elan-Windows-x64-Assembly.zip"
python -B windows/elan_bundle.py --build $d --rust $rust --llvm $llvm --notices "$d\notices" --out $src
$hash = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash.ToLowerInvariant()
$common = @('--sha256', $hash, '--llvm', $llvm, '--mingw', $gcc, '--jobs', '2')
python -B windows/elan_sources.py restore $src @common --mode both --rust $rust --out "$dest\both"
python -B windows/elan_sources.py restore $src @common --listings --out "$dest\independent"

python -B tests/export/elan_archive_check.py
python -B tests/export/elan_check.py --kit $kit --exe "$dest\both\reference\elan.exe" --out "$dest\check-ref"
python -B tests/export/elan_check.py --kit $kit --exe "$dest\independent\regenerated\elan.exe" --out "$dest\check-new"
python -B tests/export/elan_inspect.py --archive $src --sha256 $hash --both "$dest\both" `
    --regenerated "$dest\independent" --reference-tests "$dest\check-ref\TESTS.json" `
    --regenerated-tests "$dest\check-new\TESTS.json" --out "$dest\inspection"
```

`$kit` 指向带 `OFFLINE.json` 的配套 Lean 目录。检查器同时核对两轮的 609 个对象、实际程序和测试摘要。请连同 `LICENSES` 一起保留结果。不要将新的构建目录设为用户默认工具链。
