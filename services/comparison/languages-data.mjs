// Comparison data for the ten MPLab languages (API_SPEC.md Section 4, same order and `value` names).
// Plain ES module with no Node imports, so the browser front end can import it directly (no build step).
//
// Each language has "concepts" aligned with the course topics (paradigm, execution, typing, binding/scope,
// parameter passing, error handling ...). A concept is { value, note }:
//   value = short label that is compared between languages (identical text => "same")
//   note  = one-line explanation for a tooltip or detail row
// `ratings` are 1-5 estimates for classroom discussion, not benchmarks (learningCurve: 5 = hardest).

const t = (value, note = "") => ({ value, note });

export const LANGUAGE_DATA = [
  {
    value: "c", name: "C", toolchain: "GCC", firstAppeared: 1972,
    designer: "Dennis Ritchie (Bell Labs)",
    paradigms: ["procedural", "imperative"],
    concepts: {
      execution: t("compiled to native code", "GCC compiles source to a machine-code executable."),
      typing: t("static, explicit", "Types are checked at compile time; implicit conversions and pointer casts are allowed."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("manual", "malloc/free; no garbage collector."),
      scope: t("lexical (block)", "Names are visible inside the enclosing block or file."),
      parameterPassing: t("by value", "Pass a pointer to simulate by-reference."),
      errorHandling: t("return codes", "Functions return error codes or set errno; no exceptions."),
      objectOrientation: t("none (procedural)", "Structs and functions only."),
      concurrency: t("OS threads", "POSIX threads (pthreads) or C11 threads."),
    },
    useCases: ["operating systems", "embedded systems", "device drivers"],
    strengths: ["Very fast with a tiny runtime", "Direct control over memory and hardware"],
    weaknesses: ["Manual memory management causes leaks and overflows", "Small standard library"],
    ratings: { performance: 5, readability: 2, learningCurve: 4, ecosystem: 4, safety: 1 },
    snippets: {
      hello: `#include <stdio.h>

int main(void) {
    printf("Hello, World!\\n");
    return 0;
}`,
      factorial: `unsigned long long factorial(unsigned int n) {
    return n == 0 ? 1 : n * factorial(n - 1);
}`,
    },
  },
  {
    value: "cpp", name: "C++", toolchain: "G++", firstAppeared: 1985,
    designer: "Bjarne Stroustrup",
    paradigms: ["procedural", "object-oriented", "generic"],
    concepts: {
      execution: t("compiled to native code", "G++ compiles source to a machine-code executable."),
      typing: t("static, explicit", "Compile-time checking; 'auto' gives local type inference."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("manual", "new/delete, with RAII and smart pointers to automate cleanup."),
      scope: t("lexical (block)", "Block, function, class and namespace scopes."),
      parameterPassing: t("by value or by reference", "Choose by value, by reference (&) or by pointer."),
      errorHandling: t("exceptions", "try/catch/throw; many APIs also use return codes."),
      objectOrientation: t("class-based", "Classes with multiple inheritance and virtual dispatch."),
      concurrency: t("OS threads", "std::thread, mutexes and std::async since C++11."),
    },
    useCases: ["game engines", "high-performance systems", "desktop software"],
    strengths: ["Native speed with high-level abstractions", "Templates enable generic code"],
    weaknesses: ["Very large and complex language", "Undefined behaviour pitfalls"],
    ratings: { performance: 5, readability: 2, learningCurve: 5, ecosystem: 4, safety: 2 },
    snippets: {
      hello: `#include <iostream>

int main() {
    std::cout << "Hello, World!" << std::endl;
    return 0;
}`,
      factorial: `unsigned long long factorial(unsigned int n) {
    return n == 0 ? 1 : n * factorial(n - 1);
}`,
    },
  },
  {
    value: "java", name: "Java", toolchain: "OpenJDK", firstAppeared: 1995,
    designer: "James Gosling (Sun Microsystems)",
    paradigms: ["object-oriented", "imperative", "generic"],
    concepts: {
      execution: t("bytecode on a virtual machine", "javac produces bytecode; the JVM interprets it and JIT-compiles hot code."),
      typing: t("static, explicit", "Compile-time checking; 'var' allows local inference since Java 10."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("garbage collected", "The JVM reclaims unreachable objects."),
      scope: t("lexical (block)", "Block, method and class scopes."),
      parameterPassing: t("by value", "Object references are copied, so the callee can mutate the same object."),
      errorHandling: t("exceptions", "Checked and unchecked exceptions with try/catch/finally."),
      objectOrientation: t("class-based", "Single class inheritance plus interfaces."),
      concurrency: t("OS threads (plus virtual threads)", "Threads, executors, and virtual threads since Java 21."),
    },
    useCases: ["enterprise backends", "Android apps", "large business systems"],
    strengths: ["Portable bytecode ('write once, run anywhere')", "Mature tools and libraries"],
    weaknesses: ["Verbose syntax", "Higher memory use and slower start-up than native code"],
    ratings: { performance: 4, readability: 3, learningCurve: 3, ecosystem: 5, safety: 4 },
    snippets: {
      hello: `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}`,
      factorial: `static long factorial(int n) {
    return n == 0 ? 1 : n * factorial(n - 1);
}`,
    },
  },
  {
    value: "python", name: "Python", toolchain: "CPython", firstAppeared: 1991,
    designer: "Guido van Rossum",
    paradigms: ["object-oriented", "procedural", "functional", "imperative"],
    concepts: {
      execution: t("bytecode on a virtual machine", "CPython compiles source to bytecode, then the Python Virtual Machine runs it."),
      typing: t("dynamic", "Types belong to values and are checked at run time; type hints are optional."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("reference counting + cycle collector", "Objects are freed when their reference count reaches zero."),
      scope: t("lexical (function)", "LEGB rule: Local, Enclosing, Global, Built-in."),
      parameterPassing: t("by sharing", "Names are bound to the caller's objects; mutable objects can be changed."),
      errorHandling: t("exceptions", "try/except/finally."),
      objectOrientation: t("class-based", "Classes with multiple inheritance."),
      concurrency: t("threads (GIL), asyncio", "Threads are limited by the GIL for CPU-bound work; use multiprocessing or asyncio."),
    },
    useCases: ["data science and AI", "scripting and automation", "web backends"],
    strengths: ["Very readable, beginner-friendly syntax", "Huge library ecosystem"],
    weaknesses: ["Slower than compiled languages", "Type errors appear only at run time"],
    ratings: { performance: 2, readability: 5, learningCurve: 1, ecosystem: 5, safety: 2 },
    snippets: {
      hello: `print("Hello, World!")`,
      factorial: `def factorial(n):
    return 1 if n == 0 else n * factorial(n - 1)`,
    },
  },
  {
    value: "javascript", name: "JavaScript", toolchain: "Node.js", firstAppeared: 1995,
    designer: "Brendan Eich (Netscape)",
    paradigms: ["event-driven", "functional", "object-oriented", "imperative"],
    concepts: {
      execution: t("JIT-compiled at run time", "Engines such as V8 (Node.js) parse to bytecode and JIT-compile hot code."),
      typing: t("dynamic", "Types belong to values; implicit coercion is common (TypeScript adds static types)."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("garbage collected", "The engine reclaims unreachable objects."),
      scope: t("lexical (block)", "let/const are block-scoped; var is function-scoped."),
      parameterPassing: t("by sharing", "Primitives behave like copies; objects are shared references."),
      errorHandling: t("exceptions", "try/catch/finally; async code uses promise rejection."),
      objectOrientation: t("prototype-based", "Objects inherit from prototypes; 'class' is syntax over prototypes."),
      concurrency: t("event loop (single-threaded)", "async/await and promises; Worker threads for parallelism."),
    },
    useCases: ["web front ends", "Node.js servers", "tooling"],
    strengths: ["Runs in every browser", "One language for front end and back end"],
    weaknesses: ["Surprising coercion rules", "Errors surface only at run time"],
    ratings: { performance: 3, readability: 3, learningCurve: 2, ecosystem: 5, safety: 2 },
    snippets: {
      hello: `console.log("Hello, World!");`,
      factorial: `const factorial = (n) => (n <= 1 ? 1 : n * factorial(n - 1));`,
    },
  },
  {
    value: "go", name: "Go", toolchain: "Go toolchain", firstAppeared: 2009,
    designer: "Robert Griesemer, Rob Pike and Ken Thompson (Google)",
    paradigms: ["imperative", "procedural", "concurrent"],
    concepts: {
      execution: t("compiled to native code", "The go tool compiles to a static native executable."),
      typing: t("static, explicit", "Compile-time checking; ':=' infers local variable types."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("garbage collected", "Concurrent garbage collector."),
      scope: t("lexical (block)", "Block, function and package scopes."),
      parameterPassing: t("by value", "Everything is copied; slices, maps and pointers copy a reference."),
      errorHandling: t("error values", "Functions return an error value; panic/recover is for exceptional cases."),
      objectOrientation: t("no classes (structs and interfaces)", "Composition and implicit interfaces instead of inheritance."),
      concurrency: t("goroutines and channels", "Lightweight goroutines communicate over channels."),
    },
    useCases: ["cloud services", "command-line tools", "network servers"],
    strengths: ["Simple language with fast compilation", "Built-in concurrency"],
    weaknesses: ["Fewer abstraction features", "Verbose error handling"],
    ratings: { performance: 4, readability: 4, learningCurve: 2, ecosystem: 4, safety: 4 },
    snippets: {
      hello: `package main

import "fmt"

func main() {
    fmt.Println("Hello, World!")
}`,
      factorial: `func factorial(n uint64) uint64 {
    if n == 0 {
        return 1
    }
    return n * factorial(n-1)
}`,
    },
  },
  {
    value: "ruby", name: "Ruby", toolchain: "Ruby", firstAppeared: 1995,
    designer: "Yukihiro Matsumoto",
    paradigms: ["object-oriented", "imperative", "functional"],
    concepts: {
      execution: t("bytecode on a virtual machine", "The YARV virtual machine runs compiled bytecode."),
      typing: t("dynamic", "Duck typing; types are checked at run time."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("garbage collected", "Mark-and-sweep style garbage collector."),
      scope: t("lexical (function)", "'def' starts a new scope; blocks can see the outer variables."),
      parameterPassing: t("by sharing", "Object references are passed; mutable objects can be changed."),
      errorHandling: t("exceptions", "begin/rescue/ensure."),
      objectOrientation: t("class-based", "Everything is an object; single inheritance plus mixins (modules)."),
      concurrency: t("threads (GVL), fibers", "A global VM lock limits parallel Ruby code; Fibers and Ractors exist."),
    },
    useCases: ["web applications", "scripting", "prototyping"],
    strengths: ["Expressive, human-friendly syntax", "Pure object model"],
    weaknesses: ["Slower than compiled languages", "Run-time type errors"],
    ratings: { performance: 2, readability: 5, learningCurve: 2, ecosystem: 4, safety: 2 },
    snippets: {
      hello: `puts "Hello, World!"`,
      factorial: `def factorial(n)
  n.zero? ? 1 : n * factorial(n - 1)
end`,
    },
  },
  {
    value: "php", name: "PHP", toolchain: "PHP CLI", firstAppeared: 1995,
    designer: "Rasmus Lerdorf",
    paradigms: ["imperative", "procedural", "object-oriented"],
    concepts: {
      execution: t("bytecode on a virtual machine", "The Zend Engine compiles source to opcodes and executes them."),
      typing: t("dynamic", "Run-time checking; optional type declarations on parameters and returns."),
      evaluation: t("strict", "Arguments are evaluated before the call."),
      memory: t("reference counting + cycle collector", "Values are freed when their reference count reaches zero."),
      scope: t("function-local", "Functions cannot see outer variables unless 'global' or 'use' is written."),
      parameterPassing: t("by value or by reference", "By value by default; '&' passes by reference. Objects are handles."),
      errorHandling: t("exceptions", "try/catch for exceptions and Error objects."),
      objectOrientation: t("class-based", "Single inheritance with interfaces and traits."),
      concurrency: t("no built-in threads (fibers)", "Normally one process per request; Fibers since PHP 8.1."),
    },
    useCases: ["server-side web", "content management systems", "web APIs"],
    strengths: ["Easy to deploy on the web", "Large web ecosystem"],
    weaknesses: ["Inconsistent standard library naming", "Run-time type errors"],
    ratings: { performance: 2, readability: 3, learningCurve: 2, ecosystem: 4, safety: 2 },
    snippets: {
      hello: `<?php
echo "Hello, World!\\n";`,
      factorial: `function factorial(int $n): int {
    return $n === 0 ? 1 : $n * factorial($n - 1);
}`,
    },
  },
  {
    value: "haskell", name: "Haskell", toolchain: "GHC", firstAppeared: 1990,
    designer: "The Haskell Committee (Hudak, Peyton Jones, Wadler and others)",
    paradigms: ["functional", "declarative"],
    concepts: {
      execution: t("compiled to native code", "GHC compiles to native code; GHCi is the interactive interpreter."),
      typing: t("static, inferred", "Hindley-Milner style inference; type classes; no implicit conversions."),
      evaluation: t("lazy (call-by-need)", "Expressions are evaluated only when their value is needed."),
      memory: t("garbage collected", "The GHC runtime manages the heap."),
      scope: t("lexical (block)", "Names are scoped by let, where and function clauses."),
      parameterPassing: t("by need (lazy)", "Arguments are passed unevaluated and computed on first use."),
      errorHandling: t("error values in types", "Maybe and Either make failure explicit; exceptions exist in IO."),
      objectOrientation: t("none (type classes)", "Polymorphism comes from type classes, not objects."),
      concurrency: t("lightweight threads and STM", "Green threads, MVar and software transactional memory."),
    },
    useCases: ["compilers and DSLs", "finance", "research and teaching"],
    strengths: ["Pure functions are easy to test and reason about", "Strong type system catches errors early"],
    weaknesses: ["Steep learning curve", "Laziness can make memory use hard to predict"],
    ratings: { performance: 4, readability: 4, learningCurve: 5, ecosystem: 2, safety: 5 },
    snippets: {
      hello: `main :: IO ()
main = putStrLn "Hello, World!"`,
      factorial: `factorial :: Integer -> Integer
factorial 0 = 1
factorial n = n * factorial (n - 1)`,
    },
  },
  {
    value: "prolog", name: "Prolog", toolchain: "SWI-Prolog", firstAppeared: 1972,
    designer: "Alain Colmerauer and Philippe Roussel",
    paradigms: ["logic", "declarative"],
    concepts: {
      execution: t("bytecode on a virtual machine", "SWI-Prolog compiles clauses to virtual-machine code."),
      typing: t("dynamic", "Terms are untyped; checked when predicates use them."),
      evaluation: t("resolution with backtracking", "The engine searches for proofs by unification and backtracking."),
      memory: t("garbage collected", "The runtime manages the stacks and heap."),
      scope: t("clause-local", "Variables exist only inside the clause where they appear."),
      parameterPassing: t("by unification", "Arguments are unified, so data can flow in either direction."),
      errorHandling: t("failure and exceptions", "A goal can simply fail; catch/throw handle exceptions."),
      objectOrientation: t("none", "Programs are facts and rules."),
      concurrency: t("threads (SWI-Prolog)", "Thread support is system-specific."),
    },
    useCases: ["symbolic AI and expert systems", "natural language processing", "constraint solving"],
    strengths: ["Declarative: state what is true, not how to compute it", "Built-in search and pattern matching"],
    weaknesses: ["Unfamiliar programming model", "Small ecosystem"],
    ratings: { performance: 2, readability: 3, learningCurve: 4, ecosystem: 1, safety: 3 },
    snippets: {
      hello: `:- initialization(main).

main :-
    write('Hello, World!'), nl,
    halt.`,
      factorial: `factorial(0, 1).
factorial(N, F) :-
    N > 0,
    N1 is N - 1,
    factorial(N1, F1),
    F is N * F1.`,
    },
  },
];
