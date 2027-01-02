# 独立的 Lean 闭包运行时

第 168 阶段把[第 167 阶段](../tools/C-APPLY.md)的 9,663 个函数接入[独立 x86-64 运行时](boxed-apply.s)。Windows 和 Linux 都能直接执行两条路径。完整 Lean 4.39 只用于对照实验。四个核心程序无需另装 Lean、Elan、Python 或 C 运行库。详细数值和摘要保存在[双平台记录](../tests/nativeapply/results.json)。

## 从一个函数开始

解压 `LeanAsm-Boxed.zip` 到新的可写目录后，双击 Windows 的 `Win7-Test.cmd` 或在 Linux 运行 `sh Linux.sh`。结果保存在新建的 `Check-*` 文件夹中。两边都能直接用十进制编号 0 到 9662。省略编号会检查完整目录。

```powershell
.\Windows\Object.exe 3290
.\Windows\Listing.exe 3290
```

```sh
./Linux/Object 3290
./Linux/Listing 3290
```

3290 对应 Mathlib 的 `lp_mathlib_translate___redArg`。它取出第 2 号字段，增加引用后释放父对象，再调用 `lean_apply_2` 和 `lean_apply_1`。两份程序应各输出一行。

```text
PASS row 3290, 2 trials, 4 callbacks, 14 objects
```

打开 `Index.html`，可切换 COFF 与 ELF，选择调用指令查看回调参数位置。1516 展示 16 个实参加一个捕获值的指针数组，7480 连续调用七次。链接后视图显示 Object 程序中的 PE 相对虚拟地址或静态 ELF 虚拟地址。导出的目标文件保留链接前的重定位。页面内嵌目录和原始字节，浏览器须支持 DecompressionStream。Windows 7 用户可以直接使用命令行程序。

## 运行时如何传递对象

- [平台调用约定](boxed-abi.inc)给出 Win64 和 System V 的寄存器、栈参数及展开信息。Win64 预留 32 字节影子空间。两边都在调用前保持栈 16 字节对齐。
- [闭包调用](boxed-call.inc)实现 `lean_apply_1` 至 `lean_apply_16`、`lean_apply_n`、`lean_apply_m`。函数和每个实参各转交一个拥有的引用，传入向量只读。参数不足时构造新闭包，参数过多时循环应用剩余参数。回调的总参数数包含捕获值，超过 16 时改传指针数组。顶层测试函数最多接收 32 个参数。
- [对象生命周期](boxed-refs.inc)使用 8 字节头，构造器字段从偏移 8 开始，闭包固定参数从偏移 24 开始。最低位为 1 的标记值跳过计数。0 表示持久对象，正数使用单线程计数，负数使用原子计数及 4.39 的饱和阈值。发布共享对象前，由仍持有单线程对象图的线程调用 `lean_mark_mt`。回收和标记都使用显式待处理链。
- [分配器](boxed-memory.inc)以 64 KiB 为一组管理八种槽位。大对象单独映射。Windows 使用 VirtualAlloc 和 VirtualFree，Linux 使用 mmap 和 munmap。只有本分配器创建的对象可以在此释放。持久对象允许没有前缀。计数器供工作线程退出后的检查使用。
- 回调前先保存代码指针，再释放旧闭包持有的引用。早期实现把释放延后到回调结束，虽然最终输出正确，两个平台各有 2,607 条引用轨迹与 4.39 不同。调整后[相同的 C 测试](../tests/nativeapply/Oracle.c)在两个平台分别对比 3,344 条记录，规范化换行后逐字节一致。

范围限于构造器、标记值、闭包及其受支持的操作。输入应遵守对象布局、生命周期和线程发布规则。释放路径不接受其他堆、任意地址或未支持的标签。没有为循环引用加入垃圾回收。通用大整数、字符串、数组、惰性值、任务、文件和 Lean 内核仍需要相应实现。此处沿用既有函数目录，独立转换的定义数保持 328,591 / 517,741。

## 从汇编和目标文件复建

只有从源码复建需要 Python 3.10 以上版本和 GNU as、ld。解压包内运行 `python -B Rebuild.py New-Run`，Linux 用 `python3`。有工具链前缀时可加 `--prefix`。脚本会用汇编编译器再次生成全量目标和汇编，再从源码组装运行时和驱动。不同版本的工具链可能改变文件字节。

在仓库中可先按照[前一阶段的流程](../tools/C-APPLY.md)准备 C 函数和已验证的对象批次。将下列命令的输入路径改成对应目录。输出目录必须是新路径。

```sh
as --64 -I lean4 -o Runtime.o lean4/boxed-apply.s
as --64 --defsym WIN64=1 -I lean4 -o RuntimeWin.o lean4/boxed-apply.s
python -B tests/nativeapply/build.py Inputs Objects New-Build
```

第一行使用 Linux ELF 汇编器，第二行使用 Windows x64 COFF 汇编器。第三行在对应平台构建并运行全套测试，传入 `--view` 指向 `lean-fieldview` 还能验证四个目标文件的字段级恢复。[网页生成脚本](../tests/nativeapply/catalog.py)读取 Inputs、Objects 和两平台的 AuditObject，调用[打包工具](../tools/boxed_kit.py)前须准备两份构建目录、上一阶段自测包目录、已生成的网页和规范化的对照记录。

## 验收范围

1. [驱动](../tests/nativeapply/Run.s)直接复用原版 Lean 对照用过的二进制测试数据。Object 链接原生目标文件归档，Listing 先组装由目标文件恢复的汇编。每份程序执行独占和共享两轮，检查回调顺序、每个实参的指针、返回值、保留引用及每轮结束时的活动对象和映射数。
2. [映像审查](../tests/nativeapply/verify_native.py)根据符号表、链接映射与函数规则，核对入口、内置数据、每个函数全部字节以及 17,197 个相对调用目标。Windows 每个程序另有 9,721 个展开范围，其中 58 个来自驱动和运行时。Linux 核对静态 ELF 和不可执行栈。
3. [极限测试](../tests/nativeapply/Stress.s)覆盖十万层对象、十万次连续应用、65,535 个回调参数、最大构造器、引用计数阈值和 8,192 个槽位的跨页复用。[并发检查](../tests/nativeapply/Shared.s)在 Windows 创建四个线程，在 Linux 使用四个共享地址空间的执行单元，累计调用共享闭包 16,384 次。
4. [拒绝测试](../tests/nativeapply/Invalid.s)覆盖 15 种非法 API 输入。两个程序分别拒绝八种命令行错误。Windows 11 x64 和隔离环境中的 Linux x86-64 都已执行，Windows 7 SP1 x64 仅完成静态检查。整包七个程序共使用两个系统 DLL 的 25 个接口，四个核心程序仅使用 kernel32.dll 的九个接口。

构造的输入覆盖这些闭包调用路径。Mathlib 的真实源程序链接、定理内核检查、独立生成函数的覆盖率分开统计。
