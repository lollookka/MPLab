// Parameter Passing
// Go always passes by value; pointers, slices and maps let a function change the caller's data
package main

import "fmt"

type Point struct {
	X, Y int
}

func addOneValue(n int)         { n++ }
func addOnePointer(n *int)      { *n++ }
func moveValue(p Point)         { p.X += 10 }
func movePointer(p *Point)      { p.X += 10 }
func doubleArray(a [3]int)      { a[0] *= 2 }
func doubleSlice(s []int)       { s[0] *= 2 }
func setScore(m map[string]int) { m["go"] = 100 }

// Multiple return values instead of output parameters.
func divide(a, b int) (quotient, remainder int) {
	return a / b, a % b
}

func main() {
	fmt.Println("== Basic values are copied ==")
	n := 5
	addOneValue(n)
	fmt.Println("after addOneValue(n):    n =", n, "(copy changed, original not)")
	addOnePointer(&n)
	fmt.Println("after addOnePointer(&n): n =", n, "(pointer to the original)")

	fmt.Println("\n== Structs and arrays are copied too ==")
	p := Point{1, 2}
	moveValue(p)
	fmt.Println("after moveValue(p):    p =", p)
	movePointer(&p)
	fmt.Println("after movePointer(&p): p =", p)
	arr := [3]int{1, 2, 3}
	doubleArray(arr)
	fmt.Println("after doubleArray(arr): arr =", arr, "(whole array copied)")

	fmt.Println("\n== Slices and maps: the header is copied, the data is shared ==")
	sl := []int{1, 2, 3}
	doubleSlice(sl)
	fmt.Println("after doubleSlice(sl): sl =", sl, "(same underlying array)")
	scores := map[string]int{"go": 0}
	setScore(scores)
	fmt.Println("after setScore(scores): scores =", scores)

	fmt.Println("\n== Several results come back as return values ==")
	q, r := divide(17, 5)
	fmt.Printf("divide(17, 5) -> quotient %d, remainder %d\n", q, r)
}
