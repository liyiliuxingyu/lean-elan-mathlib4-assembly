def portLocalBase (x : UInt64) : UInt64 := x + 7
def portLocalBranch (x y : UInt64) : UInt64 :=
  let x := portLocalBase x
  let portLocalBase : UInt64 := x * y
  let k : UInt64 := 9
  if portLocalBase > k then
    let x := portLocalBase - k
    x + portLocalBase
  else
    let x : UInt64 := k - portLocalBase
    k + x
