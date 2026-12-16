# Go Concept Examples (Task D)

Five short Go programs, each showing one programming-language concept from the course. Every file is a complete program that runs in MPLab: select **Go**, paste the file, type the input (if any) in the Input box, and click **Run**.

## Example Programs

Run any example from the `languages/go` directory using `go run examples/<filename>.go`.

| File | Programming Language Concepts Demonstrated |
| :--- | :--- |
| `examples/01_types_type_checking.go` | Basic data types (`int`, `float64`, `bool`, `string`), zero values, type inference (`:=`), composite types (slices, structs), and Go's strict static type checking requiring explicit conversion |
| `examples/02_scope_binding.go` | Package, function, and block-level variable scope, variable shadowing, and static (lexical) scoping |
| `examples/03_parameter_passing.go` | Pass-by-value semantics (copying arguments) versus passing pointers (`*T` / `&x`) to mutate the caller's variable |
| `04_interfaces.go` | Interfaces, implicit satisfaction, composition, dynamic dispatch | – | Areas `12.00`, `3.14`, `4.00`; `Total area of all shapes = 19.14` |
| `05_goroutines_channels.go` | Goroutines and channels | `5` (optional, 1–20) | Squares of 1–5; `Sum of squares = 55` |

All examples finish with status `success`. In `05_goroutines_channels.go` the split of jobs between the three workers can change from run to run; the squares and the sum do not.

## What each example shows

**04 · Interfaces and polymorphism.** Go has no classes or inheritance. `Rectangle` and `Circle` satisfy the `Shape` interface just by having its methods, with no `implements` keyword. `Square` reuses `Rectangle` by embedding it (composition). One function handles every shape, and the method that runs is chosen at run time from the value's real type. A type switch then recovers that real type.

**05 · Goroutines and channels.** Three worker goroutines square numbers at the same time. They share no variables: jobs and answers move through channels, so no locks are needed. A `sync.WaitGroup` closes the results channel once every worker has finished.

## Rules for every example

- One file, `package main` with a `main` function, standard library only.
- Input only from stdin; no files or network (the sandbox blocks them).
- Finishes within 5 seconds and prints well under 64 KB.
- The first two lines are comments: the title, then the concept. The editor's Examples menu reads these two lines.

## Running locally

Run each file on its own:

```bash
go run 04_interfaces.go
echo 8 | go run 05_goroutines_channels.go
```

The files are separate programs that each declare `main`, so `go build` on the whole folder fails by design.
