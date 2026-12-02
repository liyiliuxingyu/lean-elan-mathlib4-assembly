/- A block comment may contain /- another comment -/ and then resume. -/
theorem commentProof (p : Prop) : p /- here -/ -> p :=
  -- The body starts on the next line.
  fun h => h
