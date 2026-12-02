theorem innerName (p q : Prop) : p -> q -> q :=
  fun h => fun h => h

theorem closeOverOuter (p q r : Prop) : p -> q -> r -> p :=
  fun hp h h => hp

theorem capturedType (p : Prop) (old : p) (p : Prop) (fresh : p) :
    p -> p :=
  fun old => fresh

theorem groupedCapture (p : Prop) : p -> p -> p :=
  fun (h p : p) => h
