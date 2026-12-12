# Elan 本地工具链管理

工程根目录运行 `make` 后，`build/elan/elan` 支持本地工具链安装、链接、列举、卸载、未使用工具链回收、状态显示、默认设置、目录覆盖、命令定位和启动。程序由手写 GNU 汇编构建，直接使用 Linux x86-64 系统调用。固定版本的 `.tar.zst`、`.tar.gz` 和 `.tar` 可通过 `ELAN_DIST_ARCHIVE_DIR` 安装。[从本地发行包安装 Lean](INSTALL.md)

```sh
build/elan/elan toolchain link my-build /opt/lean
build/elan/elan toolchain list
build/elan/elan default my-build
build/elan/elan show
build/elan/elan dump-state --no-net
ELAN_TOOLCHAIN=my-build build/elan/elan which lean
build/elan/elan run my-build lean --version
build/elan/lean +my-build --version
build/elan/lake +my-build build
```

## 离线安装管理器

从工程根目录运行以下命令，可在独立目录安装汇编管理器，并将已有的 Lean 发行目录注册为本地工具链。示例中的 `/opt/lean` 需要指向含有 `bin/lean` 的目录。

```sh
export ELAN_HOME="$HOME/elan-asm"
build/elan/elan-init -y --no-modify-path --default-toolchain none
. "$ELAN_HOME/env"
elan toolchain link local /opt/lean
elan default local
lean --version
lake --version
```

安装器识别以 `elan-init` 或 `elan-setup` 开头的文件名，支持非交互参数 `-y --no-modify-path`。未指定 `ELAN_HOME` 时使用 `$HOME/.elan`。它读取 `/proc/self/exe`，在主目录的 `bin` 中安装一份独立的可执行文件 `elan`，并为六个标准命令创建硬链接。文件系统不允许硬链接时，尝试相对符号链接。安装后的程序不需要原来的构建目录。安装会替换同名的普通文件或符号链接，保留链接指向的外部文件。请选用单独的 `ELAN_HOME`，以免更换已有的官方程序。

| 选项 | 对默认设置的影响 |
| --- | --- |
| `--default-toolchain none` | 保留已有设置，首次安装时不创建设置文件。 |
| `--default-toolchain 4.19.0` | 验证名称后将原始拼写写入 `settings.toml`。此步骤不会下载 Lean。也可指定有效的本地工具链路径。 |
| 省略工具链选项 | 使用 `stable`。离线时需要已有可解析的本机安装。 |

管理器和代理先安装，默认选择验证成功后才写入设置及 `env`。如果默认选择无效，安装器返回 1，已安装的程序仍可用。程序按目录加锁，并使用临时文件和重命名逐个发布。整个安装过程分多次写入，中途失败可能保留已完成的步骤。安装器拒绝将符号链接用作 `bin` 目录，或用程序替换目录和特殊文件。

`env` 为当前 shell 提供 PATH 设置，使用自定义主目录时需保留 `ELAN_HOME`。汇编版会转义目录名中的双引号、美元符号、反引号和反斜杠。当前未实现交互安装、自动修改 shell 启动文件、系统用户数据库检查、清理旧格式工具链和自更新。帮助和版本标识对应兼容目标 Elan 4.2.4，参数出错时使用简化提示。上游参考为 [安装入口](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-cli/setup_mode.rs) 和 [安装流程](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-cli/self_update.rs)。

```sh
make -C elan test-setup
make -C elan test-setup-oracle ELAN_ORACLE=/absolute/path/to/elan
make -C elan test-setup-lean LEAN_DIST=/absolute/path/to/lean-4.19.0-linux
```

在隔离主目录中，22 次调用的退出码、标准输出、标准错误、环境脚本及设置和项目登记文件与官方 4.2.4 一致。测试还核对每次安装得到的二进制内容及硬链接关系，检查六个并发安装进程、写入中断、路径冲突、配置文件链接和 shell 转义。另一次测试在空 PATH 下用已安装的管理器链接官方 Lean 4.19.0，核对 Lake 版本，编译导入 `Std` 的加零定理，再解除链接。代理编译与直接编译得到的 19,896 字节 `.olean` 逐字节一致。

## 直接运行 Lean 和 Lake

构建目录中的 `lean`、`lake`、`leanc`、`leanchecker`、`leanmake` 和 `leanpkg` 都是指向同目录 `elan` 的相对符号链接。管理器根据启动时的文件名选择要执行的工具。把该目录加入 `PATH` 后，即可在有 `lean-toolchain` 的项目里直接运行 `lean --version` 或 `lake build`。使用自己的 Elan 主目录时，也可将管理器及这六个链接一起放在 `$ELAN_HOME/bin`，供工具链里的子进程通过 `PATH` 调用。

首个参数按 UTF-8 读取，以 `+` 开头时选用指定工具链，其余情况将它交给子进程。后续参数逐字节传递，包括空字符串、带空格的路径、加号参数和非 UTF-8 字节。未指定工具链时按环境、目录覆盖、项目文件、安装目录和全局默认值选择。首次读取配置可创建设置文件，读到有效的 `lean-toolchain` 时登记项目。使用目录覆盖时会提示覆盖所在目录，设置 `ELAN_NO_OVERRIDE_NOTICE` 可关闭提示。找不到工具链内的命令时，代理会按更新后的 `PATH` 查找，并使用与 `elan run` 相同的递归上限。

当前可直接启动已安装的固定版本、已链接的本地名称和含 `bin/lean` 的目录。编译、检查和构建工作由所选工具链中的程序执行。缺失发行版的下载、在线频道查询和自更新仍待移植。如果代理在启动前因其他原因失败，且后续参数含无效 UTF-8，汇编程序返回原错误，官方错误报告器在部分情况下会发生 Rust panic 并退出 101。

## 离线查询工具链状态

`elan dump-state --no-net` 将当前目录的工具链选择结果写为 JSON。可以在调用 Lean 或 Lake 之前检查 `toolchains.active_override` 的来源，以及 `toolchains.resolved_active.cached` 中实际解析到的本地选择。命令不运行工具链里的程序。首次读取设置和登记包含 `lean-toolchain` 的项目沿用管理器已有逻辑。

| 字段 | 含义 |
| --- | --- |
| `elan_version` | 兼容的 Elan 版本和禁用网络后的最新版本查询结果 |
| `toolchains.installed` | 按上游规则排序的已安装描述符和安装路径 |
| `toolchains.default` | 默认设置对应的描述符及解析结果，未配置时为 `null` |
| `toolchains.active_override` | 环境变量、目录覆盖、项目文件、旧式项目清单或所在安装目录提供的选择及来源 |
| `toolchains.resolved_active` | 优先采用覆盖项，其次采用默认值。两者皆无时为 `null` |

对固定版本、链接和路径，`live.Ok` 与 `cached` 都给出解析后的名称。缺少对应的安装时，固定版本也能解析，因此要用 `installed` 判断是否已安装。对浮动频道，`live.Err` 显示离线原因，`cached` 按本机安装列表给出可选版本或 `null`。自定义仓库的 `beta` 频道沿用上游的专用错误。选择时可用相对路径、显式仓库及多个频道，已解析的目录覆盖按记录的描述符输出。

汇编版目前要求显式使用 `--no-net`。省略它需要在线查询最新版本。引用其他仓库的 `owner/repo:lean-toolchain` 需要下载远程文件，遇到这种描述符会直接报错。路径包含无效 UTF-8 时，汇编程序在写出 JSON 前报错。

`make -C elan test-dump-state-oracle ELAN_ORACLE=/absolute/path/to/elan` 对照官方 4.2.4。64 次调用的标准输出、标准错误、退出状态、设置文件和项目登记字节均相同，覆盖五种覆盖来源、无可用版本、不同频道、特殊字符、无效参数和 256 个安装条目。另有本地输出失败和无效路径测试。[上游状态格式](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-cli/json_dump.rs)

## 链接已有编译器

`toolchain link NAME PATH` 先检查 `PATH/bin` 是目录、`PATH/bin/lean` 是普通文件，两个检查都跟随符号链接。Elan 允许链接尚未设置执行权限的普通文件。命令将工具链目录的绝对路径写入新符号链接。相对路径以实际工作目录为基准，并保留输入中的符号链接、`./` 和尾部斜杠。

目标位于 `$ELAN_HOME/toolchains`，名称中的 `/` 编码为 `--`，`:` 编码为 `---`。例如 `leanprover/lean4:v4.19.0` 对应 `leanprover--lean4---v4.19.0`。源目录验证先于目标冲突检查。重复链接已有目录、已有链接或悬空链接会失败。使用一次不可覆盖的 `symlink` 系统调用创建条目，并发创建同名链接时仅一个请求成功。预先存在的文件也会保留。成功时输出为空。

与上游相同，链接命令直接使用给定名称。某些名称可以写入磁盘，但目录名解码后不符合工具链描述符语法，会使后续列举失败。以 `-` 起首的参数可使用 `toolchain link -- NAME PATH`。

## 列举工具链

`toolchain list` 读取同一个安装目录。目录、符号链接（包括悬空链接）和其他特殊文件参与列举。普通文件和含无效 UTF-8 的目录名会被跳过。目录项类型未知时，通过已打开的目录描述符查询类型。任何参与列举的目录名无法解析时，命令报告该名称并退出，标准输出为空。

显示名称来自本项目已有的目录名解码与描述符解析。排序依据上游的语义版本键，依次比较主、次、修订版本以及预发布标识。例如 `1.2.0` 在 `1.10.0` 之前。以 `stable`、`beta`、`nightly` 起首的名称和其他非版本名称分别按上游的四种特殊预发布键排序。输出一行一个名称，空目录、缺少安装目录或安装位置为普通文件时输出 `no installed toolchains`。链接和列举命令都不读取项目文件或全局默认设置。

## 卸载工具链

`elan toolchain uninstall TOOLCHAIN...`、`elan toolchain remove TOOLCHAIN...` 和 `elan uninstall TOOLCHAIN...` 均按参数顺序卸载。每个参数在处理时解析。例如，依次指定两次同一个本地链接，第一次移除链接，第二次会按默认发行仓库重新解析该名称。遇到无效名称、路径工具链或文件系统错误时命令退出，此前已成功卸载的条目保持已卸载状态。以 `-` 起首的名称可放在 `--` 后。

已链接的编译器只移除安装目录中的符号链接，链接指向的编译器继续可用。固定发行版本会删除其安装目录。例如 `elan toolchain uninstall 4.19.0` 删除 `$ELAN_HOME/toolchains/leanprover--lean4---v4.19.0`。目录遍历使用打开的目录描述符和 `O_NOFOLLOW`，逐个处理文件、子目录及符号链接，支持深层目录和非 UTF-8 文件名。直接传入包含 `bin/lean` 的目录时，依照 4.2.4 报错并保留整个目录。不存在的条目会报告未安装，退出码为 0。卸载不会改写默认工具链、目录覆盖或项目登记。

浮动频道优先选择同名链接，也支持卸载按本地发行版解析得到的工具链。一次卸载多个名称时，每个频道都按前一次删除后的目录重新选择。嵌套命名管道作为叶子直接解除链接，官方 4.2.4 在没有对端时可阻塞。遇到权限错误时，上游和汇编实现都可能已移除同一工具链中的部分文件。

## 查找和回收未使用的工具链

`elan toolchain gc` 列出可回收的工具链，再逐条显示使用者和选定的版本。使用者依次来自 `$ELAN_HOME/known-projects` 中仍可读取的项目、全局默认值、`ELAN_TOOLCHAIN` 及设置文件中的目录覆盖。登记了多次的项目或选择同一工具链的多个使用者，在报告中各占一行。普通项目只检查该目录自身的 `lean-toolchain` 文件。

`elan toolchain gc --json` 输出 `unused_toolchains` 和 `used_toolchains` 两个数组，后者逐项给出 `user` 和 `toolchain`。`elan toolchain gc --delete` 按安装列表顺序删除可回收项，复用按目录描述符卸载的汇编实现。按 4.2.4 的命令语义，同时指定 `--json --delete` 只输出 JSON。已链接的本地自定义名称（包括悬空链接）和显式目录工具链均保留；指向本地目录却以远程发行描述符命名的符号链接，可以作为该发行版的安装条目回收，链接目标继续保留。

已登记项目、默认工具链和环境变量使用浮动频道时，GC 复用同一份安装列表。它按版本选择 `stable` 的正式版、`beta` 的预发布版，并按上游的标签排序选择 `nightly`。缺少匹配的本地发行版时，默认值或环境使用者会被跳过。如果已登记项目的频道无从解析，GC 会在删除前退出。

快照、报告和删除均由汇编实现。项目登记损坏、超出受支持的读取范围，或项目所需频道在本地无从解析时，程序会在删除前退出并报告错误。注册表、设置和安装目录分开读取，报告反映本次扫描观察到的状态。复验使用临时的 Elan 主目录。27 次可复跑的调用与官方 4.2.4 对照退出码、输出及文件状态，覆盖实际 `which lean` 登记项目后执行回收、三个浮动频道、目录覆盖、符号链接和 JSON 转义。另对 26 组安装目录进行了 234 次离线频道选择对照，含不同来源、重复版本、预发布标识和数字边界。错误用例检查回收失败时已安装目录全部保留。

```sh
make -C elan test-gc
make -C elan test-gc-oracle ELAN_ORACLE=/absolute/path/to/elan
```

[上游使用者与回收候选的判定](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan/gc.rs) · [命令选项与输出](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-cli/elan_mode.rs)

## 在离线环境选择已安装的频道

`build/elan/lean +stable --version` 会先识别有效的路径或同名本地链接。若需解析频道，管理器直接检查 `$ELAN_HOME/toolchains` 中的安装条目。官方 Elan 4.2.4 在查询远端失败时使用同一选择规则。[固定版本的上游实现](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan/toolchain.rs#L108-L195)

| 输入 | 本地选择规则 |
| --- | --- |
| `stable` | 取语义版本最高的正式版。 |
| `beta` | 取语义版本最高的预发布版。支持默认及官方来源。 |
| `nightly` | 在以 `nightly-` 开头的标签中按字典序取最大项。 |

三个频道按上游规则搜索所有已安装的远程发行描述符，结果保留实际安装条目的来源。例如，`example/custom:stable` 可以选中另一来源的正式发行版。自定义来源的 `beta` 或需要读取远端 HEAD 文件的 `origin:lean-toolchain` 在本地无从解析。没有匹配版本时，常规命令给出离线诊断。

这一选择适用于命令名代理、`which`、`run`、`show`、`override set`、安装、卸载与已登记项目回收。项目选择可来自 `lean-toolchain` 或旧式 `leanpkg.toml`。安装或卸载命令逐个处理参数，后面的频道可以选中刚安装的更高版本，或转向仍然存在的较低版本。

`make -C elan test-cached-channels` 在临时目录中执行。追加 `-oracle ELAN_ORACLE=/absolute/path/to/elan` 可与官方 4.2.4 对照。测试将官方查询所用的 HTTPS 代理指向无服务的回环端口。89 次调用的退出码、标准输出、标准错误、设置、登记和安装条目均一致，包括跨多个内存分配区的目录枚举。另有 8 次离线失败检查，以及固定版本本地归档插入多参数安装命令后重选频道的检查。

还使用只含 `stable` 的项目文件选中实际安装的 Lean 4.19.0。两种 Elan 启动器编译同一份含 `import Lean` 和 `Iff.symm` 证明的源码，得到逐字节相同的 18,672 字节 `.olean`。经同一项目启动的 Lake 均报告 5.0.0-6caaee8。

## 查看当前工具链

`elan show` 显示当前工作目录使用的工具链、选择它的原因，以及执行该工具链的 `bin/lean --version` 得到的首行输出。例如，设置了 `ELAN_TOOLCHAIN=my-build` 时，第一行为 `my-build (environment override by ELAN_TOOLCHAIN)`。选择还可以来自目录覆盖、项目文件、工具链安装目录或全局默认设置。版本查询继承当前环境和工作目录，标准输入为空，十秒超时。工具链未安装、缺少编译器、版本命令失败和超时分别使用上游的提示。

有两个及以上已安装条目时，输出分为 `installed toolchains` 和 `active toolchain` 两节。前一节按安装列表顺序显示链接目标和发行版默认标记。默认值使用简写时会显示原始拼写，例如 `leanprover/lean4:v4.19.0 (resolved from default '4.19.0')`。普通管道和文件输出使用纯文本，在受支持的终端上用 terminfo 的粗体与复原控制串显示节标题。

首次查看可以创建默认设置文件，从 `lean-toolchain` 选中工具链时还会登记该项目。尚未安装的固定默认版本可显示为 `(toolchain will be installed on first use)`。覆盖项触发的缺失工具链安装、缺少本地候选时所需的在线发行元数据仍待移植，这些情形会给出离线限制提示。自定义 terminfo 支持 65,536 字节以内的传统或 32 位数值记录以及常用的无参数属性串。4.2.4 的 `show` 没有 `active-toolchain` 子命令。

## 设置默认工具链

`elan default TOOLCHAIN` 检查输入是有效工具链名称，或指向含普通文件 `bin/lean` 的目录，再将原始拼写写入 `$ELAN_HOME/settings.toml`。例如，`elan default 4.19.0` 保存 `4.19.0`，`elan default stable` 可在离线且尚未安装任何工具链时完成。设置时无需解析频道或安装 Lean。后续的 `which` 和 `run` 仍有各自的工具链解析和安装要求。显式相对路径在使用默认值时仍以当时的工作目录为基准。

保存会按照上游 TOML 格式重写文件，保留版本、遥测开关和按目录名排序的覆盖项。支持当前解析器可读的 2、12 版模式，读写上限均为 65,536 字节。无效描述符或当前解析器不支持的设置使操作失败，原文件保持完整。详情见 [SELECTION.md](SELECTION.md)。

更新在目标文件所在目录上加锁，使用同目录临时文件和 `renameat` 一次性替换内容。相对和绝对符号链接仍指向原目标路径。已有文件的所有者、组、权限位和扩展属性会复制到新文件。原文件有其他硬链接时，那些名字继续引用原 inode 的内容。该行为与上游原位改写有差异。

## 目录工具链覆盖

`elan override set TOOLCHAIN` 为当前工作目录设置工具链，`add` 是其别名。子目录可继承该选择。例如，项目根目录执行 `elan override set 4.19.0` 会写入 `leanprover/lean4:v4.19.0`。设置覆盖本身不要求安装固定发行版。命令也支持已链接名称和含 `bin/lean` 的工具链目录。当前移植可在本地解析这些输入。浮动频道可使用下述离线回退，写入当时选中的具体发行描述符。

`elan override list` 按路径排序，显示每个目录及其覆盖值。当前不是目录的条目带有 `(not a directory)` 标记。`elan override unset` 删除当前目录的覆盖。`unset --path PATH` 删除指定路径的覆盖，对于现存路径会解析符号链接，对于已不存在的路径则使用输入拼写。`unset --nonexistent` 批量处理所有已不是目录的键，包含普通文件与悬空符号链接。`remove` 是 `unset` 的别名。两个选项同时出现时，采用 `--nonexistent`。

这些命令使用与 `default` 相同的设置文件和事务，保留默认工具链、版本、遥测及其他覆盖项。列举已有文件只需读权限，首次访问会写入上游的初始设置。现存路径的规范化通过 Linux `/proc/self/fd` 完成。为工具链本身指定相对路径时，4.2.4 会存下如 `./../build` 的字面拼写，之后读取设置时会报告无效描述符。此处保留了该版本的行为。绝对工具链目录和链接名称可正常往返。

## 定位和运行命令

`elan which COMMAND` 按环境、目录覆盖、项目文件、安装目录和全局默认设置选择工具链，返回相应文件的路径。目录查找顺序和设置格式见 [SELECTION.md](SELECTION.md)。Elan 4.2.4 的 `which` 没有 `--toolchain` 选项。可用 `ELAN_TOOLCHAIN=my-build elan which lean` 指定工具链。返回的路径保留符号链接和原有的相对路径分量，文件只需是普通文件。命令缺失时输出相关路径，返回 1。

对于目录覆盖，`which` 按管理器规则静默选择。首次需要读取默认设置时，程序会建立 `settings.toml`。从 `lean-toolchain` 找到有效描述符后，也会将该文件所在目录登记到 `$ELAN_HOME/known-projects`。同一个项目只登记一次。来自环境、`leanpkg.toml` 或全局默认的选择不会添加登记。

`elan run [--install] TOOLCHAIN COMMAND [ARG ...]` 使用显式工具链并配置环境。对于已经安装或链接的工具链，加上 `--install` 的效果与官方程序一致。命令支持绝对路径、含斜杠的相对路径和普通名称。若文件名末段带扩展名，保留整个输入拼写。末段无扩展名时，对整个命令路径执行 Unicode 17.0 默认小写转换，包括希腊大写 Sigma 的上下文规则和 `İ` 的多字符映射。

程序先尝试工具链的 `bin` 目录。候选路径对应普通文件时直接执行，文件不可执行会报告权限错误。若候选文件缺失，`run` 使用原始命令拼写，通过更新后的 `PATH` 查找外部程序或直接执行含斜杠的路径。它将 `$ELAN_HOME/bin` 加到环境路径开头，设置 `ELAN_TOOLCHAIN`、`ELAN_HOME` 并更新 `LEAN_RECURSION_COUNT`。递归计数已到 5 时，命令缺失会触发上游的递归保护。成功启动由 `execve` 替换进程，子进程的参数、标准流、工作目录和退出状态均可直接使用。

## 范围与验证

设置 `ELAN_HOME` 时可使用绝对或相对目录，未设置时使用 `$HOME/.elan`。管理器会按需创建缺失的主目录，链接命令还可创建 `toolchains` 子目录。文件系统错误返回 1。路径缓冲区上限为 4095 字节。本阶段支持 `toolchain uninstall`、`show`、`default`、`which`、`run` 及 `override` 系列的子命令帮助。其余管理器子命令、通用 Clap 接口和全局选项仍待实现。程序也不查询系统用户数据库来补全缺失的 `HOME`。管理器和命令名代理均支持已安装频道回退。查询远程频道元数据和下载缺失工具链仍待实现。部分命令行、配置和系统错误使用简化的诊断。对于缺少默认工具链的 `which` 及无效 UTF-8 命令参数，保留官方程序的退出码 101，输出简短错误。

`make -C elan test` 在临时目录中验证链接、列举和代理实际启动，覆盖并发竞争、文件类型、错误诊断、权限和语义版本排序。具有写保护特权的 root 运行测试时会跳过权限拒绝用例。另有可复跑的官方程序对照目标。参数指向名为 `elan` 的 4.2.4 官方程序。

```sh
make -C elan test-multicall-oracle test-manager-oracle test-commands-oracle test-default-oracle test-override-oracle test-show-oracle test-show-terminal-oracle test-uninstall-oracle ELAN_ORACLE=/absolute/path/to/elan
```

`test-multicall-oracle` 逐字节对照 31 次代理调用的输出、诊断和退出状态，覆盖六个命令名、子进程再次调用代理、目录覆盖、项目登记、安装目录、回退查找及递归保护。首个参数为无效 UTF-8 时另核对退出码 101。另用本地链接的官方 Lean 4.19.0 实际运行 `lake build` 和 `lean -o`，两种方式都为同一份含定理的源码生成了 19,536 字节的 `.olean`。

`test-uninstall-oracle` 在临时目录中对照 31 个场景（root 运行时跳过 3 个权限场景），检查退出状态、诊断、目录条目、配置文件以及外部目标内容。树形测试超过单个目录读取缓冲区，并包含完整路径超过 4095 字节的后代。日常测试另验证嵌套命名管道可以及时卸载。三种命令拼写的另 90 个组合也与官方程序一致。

`test-show-oracle` 对照 32 个状态显示场景的退出码、输出、设置文件和项目登记。另一个可选目标 `test-show-terminal-oracle` 使用 util-linux 的 `script` 建立伪终端，并用 `tic` 编译终端描述，对照 8 个场景，包括自定义 terminfo、十六进制目录和重定向输出。另有 198 个离线组合与官方输出及退出码逐字节一致，覆盖选择优先级、项目错误、工具链标签、15 种终端名称和 CLI 参数。分别以休眠、写满标准输出和写满标准错误的编译器测试十秒时限，两边均如期给出超时提示。

`test-override-oracle` 通过 22 个目录覆盖场景，核对退出状态、输出和设置文件内容。本地测试还覆盖多个目录与默认工具链同时更新，以及写保护。另有 330 个额外运行场景与官方 Elan 的输出、状态和设置字节逐项一致。

`test-default-oracle` 用官方 Elan 检查 30 个默认工具链场景，包括设置文件的原始字节和命令诊断。本地测试另检查并发写入和符号链接目标。还对 234 个额外输入比较了两边的结果。

`test-commands-oracle` 在临时目录中执行 50 个 `which` 和 `run` 场景，逐项核对退出状态、标准输出和标准错误，并检查生成的设置和项目登记内容。日常 `make test` 会用相同的固定样例和独立期望值验证，无需安装 Elan。本阶段另用 150 个输入比较官方程序，并通过 `run` 调用官方 Lean 4.19.0 编译了一份定理文件。

此前用固定版本的官方 Linux 二进制完成了链接和列举的 65 个场景对照，两边的退出状态、标准输出、标准错误和测试目录状态相同。排序场景含 1548 个不同名称，覆盖无符号 64 位边界、预发布混合标识和跨多次目录读取的输入。

[上游子命令](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-cli/elan_mode.rs) · [安装目录列举](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan/config.rs) · [本地安装验证](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan/toolchain.rs) · [排序规则](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-utils/src/utils.rs)
