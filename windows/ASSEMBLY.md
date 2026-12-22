# 从 Windows 汇编库链接 Lean 程序

这一组可执行文件面向现代 Windows x64。已在 Windows 11 上测试。它们导入 UCRT 及 `api-ms-win-core-synch-l1-2-0.dll` 等系统组件，**不属于 Windows 7 自测包**。要测试旧系统，使用[便携版](README.md#先运行便携包)。

[构建脚本](link_assembly.py)从 [Windows 静态库](../tools/README.md#静态库)选取 Lean 模块。编译入口时保留 `.lean`、`.c`、`.s`、`.o` 和带重定位的反汇编，核对去掉 COFF 时间戳后的两个目标。链接使用 LLD 和同版本 SDK 的 C++ 内核、运行时、CaDiCaL，以及 MinGW-w64 的静态依赖。链接命令中没有 `libLean.a`、`libStd.a`、`libInit.a` 或 Lean DLL 导入库。这里用到的工具链是 4.39.0-nightly-2026-12-19，提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。实际输入头文件指纹写入了 `NATIVE.json`。该 Windows SDK 的 `lean.h` 已包含本地兼容修改，给 C++ 声明了 C 链接的 `free`，Windows 路径用 `free` 释放带大小前缀的分配块。换工具链时要重新生成对应库。

## 重建与复验

在仓库根目录打开 PowerShell，使用 Python 3.10 以上。以下路径都指向独立副本。`tc` 是 Lean SDK，`ml` 含已构建的 Mathlib 与各依赖，`clang64` 是完整的 Clang/MinGW-w64 环境，包含 LLVM 的命令行工具、LLD、libc++、GMP、libuv、ICU 和 OpenSSL。使用短路径，输出目录与输入目录分开。只对可信源码、库和模块缓存运行这些命令。编译期间的 Lean 元程序和模块初始化可能执行代码。

```powershell
$tc = '..\copy\tc'
$ml = '..\copy\ml'
$dest = '..\examples39'
$common = @('--native', '..\example\Windows\Native', '--toolchain', $tc,
            '--clang-dir', '..\copy\clang64\bin', '--mathlib', $ml)
python -B windows/link_assembly.py @common --out "$dest\frontend" --frontend
python -B windows/link_assembly.py @common --out "$dest\probe" --source tests/export/Probe.lean
python -B windows/link_assembly.py @common --out "$dest\everything" --source tests/export/Everything.lean
python -B windows/link_assembly.py @common --out "$dest\lake" --program LakeMain
$front = "$dest\frontend\asm-lean.exe"
python -B windows/link_assembly.py @common --out "$dest\self" --compiler $front --frontend
python -B windows/link_assembly.py @common --out "$dest\repeat" --compiler $front --source tests/export/Everything.lean
python -B tests/export/windows_native.py --build $dest --toolchain $tc --mathlib $ml --report "$dest\TESTS.json"
& "$dest\everything\Everything.exe" 48 65 97 255 18446744073709551615
```

[Probe.lean](../tests/export/Probe.lean) 使用两个 Mathlib 子模块。[Everything.lean](../tests/export/Everything.lean) 使用 `import Mathlib`。两个 EXE 不需要 Lean 环境变量即可运行。每行按顺序输出 UInt64、低八位、是否 ASCII 字母、是否 ASCII 数字、三位进位和三位异或。非法参数返回 2。

[精简前端](AsmFrontend.lean)封装 `Lean.Shell`，支持 `--help`、版本、`--githash`、`--stdin`、`--run` 和 `-c -o -i -R`。前端运行时需要匹配的模块数据。以下命令只临时改变当前 PowerShell 会话的搜索路径。

```powershell
$oldRoot = $env:LEAN_SYSROOT
$oldPath = $env:LEAN_PATH
try {
    $env:LEAN_SYSROOT = (Resolve-Path -LiteralPath $tc).Path
    $projects = @((Get-Item -LiteralPath $ml)) + @(Get-ChildItem -LiteralPath "$ml\.lake\packages" -Directory)
    $dirs = foreach ($p in $projects) {
        $lib = Join-Path $p.FullName '.lake\build\lib\lean'
        if (Test-Path -LiteralPath $lib) { $lib }
    }
    $env:LEAN_PATH = (@($dirs) + "$env:LEAN_SYSROOT\lib\lean") -join ';'
    & $front --version
    & $front --run tests/export/Probe.lean 65 97
} finally {
    $env:LEAN_SYSROOT = $oldRoot
    $env:LEAN_PATH = $oldPath
}
```

## 此次结果

| 程序 | 导入可达的模块 | 链接图中的初始化模块 | 其中 Mathlib |
| --- | ---: | ---: | ---: |
| `asm-lean.exe` | 1,902 | 2,701 | 0 |
| `Probe.exe` | 2,751 | 3,483 | 486 |
| `Everything.exe` | 11,542 | 11,937 | 8,803 |
| `LakeMain.exe` | 2,865 | 2,865 | 0 |

`LINKED.tsv` 汇总 LLD 实际保留的普通、运行时或元编程初始化符号。导入可达集合必须全部出现。其余符号可能来自 C++ 库或显式导出。`LINK.json` 记录摘要与数量，`IMPORTS.txt` 保存 PE 导入项。初始化符号的存在不能证明所有函数或定理都经过执行。

为在 PE 导出表容量内支持解释器查询，前端对 Init、Std、Lean 请求导出 55,098 个名字，优先使用装箱包装器，省略部分特化符号。尚未验证所有解释器调用与插件。此处复验了 25 次进程调用，包括接受正确证明、拒绝错误证明、生成元数据、导出 C、运行程序、报错退出和 Lake 版本。对照官方 Lean、精简前端和两种原生程序，每种验证了 264 个输入，覆盖全部字节值、UInt64 边界、溢出和大自然数。还用新前端重编了自身入口和完整导入示例，两次构建的 C、汇编、目标及 EXE 摘要一致。构建仍复用已有模块数据和编译器工具，并未从零重建上游全套工程。
