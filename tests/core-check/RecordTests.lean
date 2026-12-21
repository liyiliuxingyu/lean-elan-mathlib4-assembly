-- SPDX-License-Identifier: Apache-2.0
prelude
set_option autoImplicit false
namespace RecordTests

structure Wrap (a : Prop) : Prop where
  witness : a

structure Conj (a b : Prop) : Prop where
  first : a
  second : b

structure Swap (a b : Prop) : Prop where
  fst : b
  snd : a
  again : b

structure Other (a : Prop) : Prop where
  witness : a

theorem make (a : Prop) (h : a) : Wrap a := Wrap.mk h
theorem get (a : Prop) (w : Wrap a) : a := w.witness
theorem beta (a : Prop) (h : a) : a := (Wrap.mk h).witness
theorem via (a : Prop) (h : a) : a := get a (make a h)
theorem pair (a b : Prop) (ha : a) (hb : b) : Conj a b := Conj.mk ha hb
theorem left (a b : Prop) (c : Conj a b) : a := c.first
theorem right (a b : Prop) (c : Conj a b) : b := c.second
theorem swap (a b : Prop) (c : Swap a b) : b := c.again
theorem last (a b : Prop) (hb : b) (ha : a) : a := (Swap.mk hb ha hb).snd
def Alias (p : Prop) : Prop := p
def Hidden (p : Prop) : Prop := Alias p
def keep (p : Prop) (h : p) : p := h
def ident.{u} (α : Sort u) (x : α) := x
theorem unfold (p : Prop) (h : Hidden p) : p := h
theorem fold (p : Prop) (h : p) : Alias p := keep p h
theorem useIdent.{u} (α : Sort u) (x : α) (p : α → Prop) (h : p x) : p (ident α x) := h
axiom unsupported : ∀ p : Prop, p
theorem viaAxiom (p : Prop) : p := unsupported p

end RecordTests
