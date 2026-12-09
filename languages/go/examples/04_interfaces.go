// Interfaces and Polymorphism
// Implicit interfaces, structs instead of classes, dynamic dispatch and type switches
package main

import (
	"fmt"
	"math"
)

// An interface lists behaviour only. Any type that has these methods
// satisfies it automatically: there is no "implements" keyword.
type Shape interface {
	Area() float64
	Name() string
}

// Go has no classes or inheritance. Data lives in structs,
// and methods are attached to them separately.
type Rectangle struct {
	Width, Height float64
}

type Circle struct {
	Radius float64
}

func (r Rectangle) Area() float64 { return r.Width * r.Height }
func (r Rectangle) Name() string  { return "rectangle" }

func (c Circle) Area() float64 { return math.Pi * c.Radius * c.Radius }
func (c Circle) Name() string  { return "circle" }

// Square reuses Rectangle by embedding it (composition, not inheritance).
// It gets Area() for free and overrides Name().
type Square struct {
	Rectangle
}

func (s Square) Name() string { return "square" }

func describe(s Shape) {
	// Which Area() runs is decided at run time from the value's real type.
	fmt.Printf("%-9s area = %6.2f\n", s.Name(), s.Area())
}

func main() {
	fmt.Println("== One function, many shapes (dynamic dispatch) ==")
	shapes := []Shape{
		Rectangle{Width: 3, Height: 4},
		Circle{Radius: 1},
		Square{Rectangle{Width: 2, Height: 2}},
	}
	total := 0.0
	for _, s := range shapes {
		describe(s)
		total += s.Area()
	}
	fmt.Printf("Total area of all shapes = %.2f\n", total)

	fmt.Println("\n== Checking the real type behind an interface ==")
	for _, s := range shapes {
		switch v := s.(type) {
		case Circle:
			fmt.Printf("circle with radius %.1f\n", v.Radius)
		case Square:
			fmt.Printf("square with side %.1f\n", v.Width)
		case Rectangle:
			fmt.Printf("rectangle %.1f x %.1f\n", v.Width, v.Height)
		}
	}

	fmt.Println("\n== Satisfied implicitly, checked at compile time ==")
	var _ Shape = Circle{} // compiles: Circle has both methods
	fmt.Println("Circle satisfies Shape without declaring it.")
	fmt.Println("A type missing Area() would be rejected by the compiler here.")
}
