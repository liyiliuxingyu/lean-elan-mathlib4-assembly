theorem s14MissingPartner (p : Prop) (h : False) : p := And.left (False.elim h)
