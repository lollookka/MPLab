// Data Types and Type Checking
// Static typing, type inference, explicit conversions and compile-time type checks
//
// Optional input: a whole number (default 7).
package main

import (
	"fmt"
	"strconv"
)

// Named types: both are float64 underneath, but different types to the compiler.
type Celsius float64
type Fahrenheit float64

func toFahrenheit(c Celsius) Fahrenheit {
	return Fahrenheit(c*9/5 + 32)
}

func main() {
	fmt.Println("== Every variable has one type, fixed at compile time ==")
	var count int = 10 // declared type
	ratio := 2.5       // inferred as float64
	name := "MPLab"    // inferred as string
	ready := true      // inferred as bool
	fmt.Printf("count = %v (%T)\n", count, count)
	fmt.Printf("ratio = %v (%T)\n", ratio, ratio)
	fmt.Printf("name  = %v (%T)\n", name, name)
	fmt.Printf("ready = %v (%T)\n", ready, ready)

	fmt.Println("\n== No automatic conversions: you must convert explicitly ==")
	// total := count * ratio   // compile error: mismatched types int and float64
	total := float64(count) * ratio
	fmt.Printf("float64(count) * ratio = %v\n", total)
	price := 7.9
	fmt.Printf("int(price) = %d (price was %v; conversion cuts off the fraction)\n", int(price), price)
	// int(7.9) on a constant would not even compile: the compiler sees the fraction is lost
	fmt.Printf("7 / 2 = %d, 7.0 / 2 = %v\n", 7/2, 7.0/2)

	fmt.Println("\n== Named types are checked too ==")
	var t Celsius = 30
	fmt.Printf("%.1f C = %.1f F\n", t, toFahrenheit(t))
	// toFahrenheit(Fahrenheit(86)) // compile error: cannot use Fahrenheit as Celsius
	fmt.Println("Passing a Fahrenheit where Celsius is expected will not compile.")

	fmt.Println("\n== Text from input must be converted before doing maths ==")
	var input string
	if _, err := fmt.Scan(&input); err != nil {
		input = "7"
	}
	n, err := strconv.Atoi(input) // string -> int, may fail at run time
	if err != nil {
		fmt.Printf("%q is not a whole number: %v\n", input, err)
		return
	}
	fmt.Printf("You typed %q (string). As an int: %d, doubled: %d\n", input, n, n*2)
}
