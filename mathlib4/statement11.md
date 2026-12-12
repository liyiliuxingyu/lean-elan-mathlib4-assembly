# 缓存定理的命题类型检查

第二十阶段新增了命题域上的存在量词及算术、关系实例检查。[规则、全库结果与按归档复验方式](statement20.md)

第十八阶段新增了 `Ne`、`Nonempty`、`Subsingleton` 和 `Exists` 的类型检查，并复验了完整语料。[新增规则与全库结果](statement18.md)

汇编检查器从定理记录读取类型和宇宙参数，判断整个类型是否具有类型 `Prop`。例如，固定语料中的 `Function.Fiber.mkSelf._proof_3` 对两个类型 `A`、`B`、函数 `f : A → B` 和元素 `x : A` 量化。检查 `f x = f x` 时，程序先检查 `x` 的类型符合 `f` 的参数，再检查两个端点的类型均为 `B`，并将 `Eq` 的宇宙实参与 `B` 所在的宇宙比较。

除 `True`、`False`、`And`、`Or`、`Iff`、`Not` 和量词外，支持的类型包括绑定的类型载体、以这些载体或 `Prop` 为参数或结果的简单函数，以及以载体或 `Prop` 为类型的两个项之间的等式。局部函数可接收至多三个非函数参数。函数应用按次序检查各个参数。命题的证明变量在类型检查上下文中与数据变量分别记录。

固定的 Init 签名还包括以下数据类型和项。

| 类型或表达式 | 检查内容 |
| --- | --- |
| `Nat`、`Bool`、`Int` | 校验 `Nat.zero`、`Nat.succ`、两个布尔构造器、`Int.ofNat`、`Int.negSucc` 的参数和结果类型。支持这些类型上的部分核心运算，例如 `Nat.add`、`Nat.lt`、`Nat.beq`、`Bool.and`、`Int.neg`。 |
| 自然数字面量 | 接受可表示为 Lean 立即数的 `natVal`。对于 `OfNat.ofNat.{0} Nat n (instOfNatNat n)`，检查载体、宇宙、字典和两个下标。两个下标须引用同一序列化表达式，并具有类型 `Nat`。 |
| `List A`、`Option A` | 从 `A : Type u` 核对构造器的宇宙实参。支持 `List.nil`、`List.cons`、`List.length`、`Option.none` 和 `Option.some`，允许嵌套这些类型。一条声明最多记录 96 个不同的参数化类型。 |
| `id.{u} A` | 校验 `A : Sort u`，再对函数应用的实参检查类型 `A`。 |
| `Decidable P`、`DecidableEq A` | 作为量词的参数类型时，分别检查 `P : Prop` 和 `A : Sort u`。当前规则允许此实例作为未使用的参数。 |

`mathlib_replay_closed_decl(view, type_offset, record_offset)` 校验 `ConstantInfo.thmInfo`、`TheoremVal`、`ConstantVal`、类型偏移和声明的宇宙参数表。支持的宇宙为零、在本声明参数表中出现的参数，以及至多 31 次后继。对参数引用采用已验证的序列化 Name 对象标识，对后继层数按结构比较。参数表允许最多 16 个互异、可打印的名称，每个名称的格式化长度最多 63 字节。旧入口 `mathlib_replay_closed(view, type_offset)` 使用空参数表。两个入口均保留 128 层递归和 4096 次表达式访问预算。

## 复现官方内核对照

从仓库根目录运行下列命令，第二个实参指向包含原始 `Mathlib.olean` 和 `Mathlib/` 的目录。需要 GNU as 和官方 Linux x86-64 Lean 4.19.0 发行版，其中包含 `leanc`。默认清单为本目录的 `catalog-full-corpus.tsv`。可用第三个实参指定子集清单，每行第一列为模块名。

```sh
sh mathlib4/statement11-kernel.sh /path/to/lean-4.19.0-linux/bin/lean /path/to/raw/modules
```

对照程序用官方 `readModuleData` 读取每个声明，按 Lean 的 `Expr`、`Level` 和绑定变量结构独立分类，同时将同一文件的原始字节传给汇编。每个通过分类的类型都会成为一个新定义的右端，定义的声明类型固定为 `Prop`。官方内核以零信任级别在仅导入 `Init` 的环境中检查该定义。该步骤检查声明类型，存储证明的核验由独立的证明重放测试完成。

固定清单包含 6,306 个模块和 319,670 个定理声明。两种分类对每个声明的结果一致。1,334 个模块中的 3,774 个类型通过分类，并全部通过官方内核的 `Prop` 检查。上一版的 2,431 个类型均再次通过。上一版已有 26 个存储证明得到相对验证，其类型在本版首次通过完整检查，包括 `List.decidableChain'._proof_7` 和 `Zsqrtd.decidableNonnegg._proof_49`。
