theorem badEquivArgument (p : Prop) (hp : p) : True := Iff.mp (Iff.refl hp) hp
