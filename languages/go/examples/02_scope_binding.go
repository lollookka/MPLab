// Scope and Binding
// Package, function and block scope, shadowing with :=, and closures that keep their variables
package main

import "fmt"

// Package scope: visible to every function in this package.
var level = "package"

func show(where string) {
	fmt.Printf("%-28s level = %s\n", where, level)
}

// counter returns a closure. The variable n is bound to the closure,
// so it lives on after counter() returns.
func counter() func() int {
	n := 0
	return func() int {
		n++
		return n
	}
}

func main() {
	fmt.Println("== Package, function and block scope ==")
	show("inside show():")

	level := "function" // := declares a NEW variable that shadows the package one
	fmt.Printf("%-28s level = %s\n", "in main, after :=", level)
	show("show() still sees:")

	if true {
		level := "block" // another new variable, visible only inside this block
		fmt.Printf("%-28s level = %s\n", "inside the if block:", level)
	}
	fmt.Printf("%-28s level = %s\n", "after the block:", level)

	fmt.Println("\n== = assigns, := declares ==")
	x := 1
	if true {
		x = 2 // assigns to the outer x
	}
	fmt.Println("after x = 2 in a block:  x =", x)
	if true {
		x := 3 // declares a new x; the outer one is unchanged
		_ = x
	}
	fmt.Println("after x := 3 in a block: x =", x)

	fmt.Println("\n== Closures keep their own variables ==")
	a := counter()
	b := counter()
	fmt.Println("a() =", a(), a(), a())
	fmt.Println("b() =", b(), "(b has its own n)")

	fmt.Println("\n== Static (lexical) scope ==")
	fmt.Println("Which variable a name refers to is decided by where the code is written,")
	fmt.Println("so show() always reads the package-level 'level', whoever calls it.")
}
