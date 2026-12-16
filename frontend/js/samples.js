// Test programs for the API check page (#/api-check).
// Three per language: one that works, one with a syntax error, one that crashes at runtime.
// The working ones all read a line from stdin and print "MPLab OK <line>".
//
// expectSyntax = statuses that count as correct for the syntax error. For interpreted languages
// we accept compile_error or runtime_error, since it depends on how that group's module checks code.

const STDIN = "42\n";
const OK_TEXT = "MPLab OK 42";

const interpretedSyntax = ["compile_error", "runtime_error"];

export const SAMPLES = {
  c: {
    ok: `#include <stdio.h>
#include <string.h>

int main(void) {
    char line[100] = "";
    fgets(line, sizeof line, stdin);
    line[strcspn(line, "\\n")] = 0;
    printf("MPLab OK %s\\n", line);
    return 0;
}
`,
    syntax: `int main(void) {
    return 0
}
`,
    runtime: `#include <stdlib.h>

int main(void) {
    exit(3);
}
`,
    expectSyntax: ["compile_error"],
  },

  cpp: {
    ok: `#include <iostream>
#include <string>

int main() {
    std::string line;
    std::getline(std::cin, line);
    std::cout << "MPLab OK " << line << std::endl;
    return 0;
}
`,
    syntax: `int main() {
    return 0
}
`,
    runtime: `#include <stdexcept>

int main() {
    throw std::runtime_error("boom");
}
`,
    expectSyntax: ["compile_error"],
  },

  java: {
    ok: `import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        System.out.println("MPLab OK " + in.nextLine());
    }
}
`,
    syntax: `public class Main {
    public static void main(String[] args) {
        int x = 5
    }
}
`,
    runtime: `public class Main {
    public static void main(String[] args) {
        int zero = 0;
        System.out.println(10 / zero);
    }
}
`,
    expectSyntax: ["compile_error"],
  },

  python: {
    ok: `line = input()
print("MPLab OK", line)
`,
    syntax: `print("missing bracket"
`,
    runtime: `print(10 / 0)
`,
    expectSyntax: interpretedSyntax,
  },

  javascript: {
    ok: `const line = require("fs").readFileSync(0, "utf8").trim();
console.log("MPLab OK " + line);
`,
    syntax: `console.log("missing bracket";
`,
    runtime: `const nothing = null;
console.log(nothing.length);
`,
    expectSyntax: interpretedSyntax,
  },

  go: {
    ok: `package main

import (
\t"bufio"
\t"fmt"
\t"os"
)

func main() {
\tscanner := bufio.NewScanner(os.Stdin)
\tscanner.Scan()
\tfmt.Println("MPLab OK " + scanner.Text())
}
`,
    syntax: `package main

func main() {
\tx := 5
`,
    runtime: `package main

func main() {
\tpanic("boom")
}
`,
    expectSyntax: ["compile_error"],
  },

  ruby: {
    ok: `line = gets.to_s.strip
puts "MPLab OK #{line}"
`,
    syntax: `puts "missing quote
`,
    runtime: `raise "boom"
`,
    expectSyntax: interpretedSyntax,
  },

  php: {
    ok: `<?php
$line = trim(fgets(STDIN));
echo "MPLab OK $line\\n";
`,
    syntax: `<?php
echo "missing semicolon"
echo "here";
`,
    runtime: `<?php
throw new Exception("boom");
`,
    expectSyntax: interpretedSyntax,
  },

  haskell: {
    ok: `main :: IO ()
main = do
  line <- getLine
  putStrLn ("MPLab OK " ++ line)
`,
    syntax: `main :: IO ()
main = putStrLn "missing quote
`,
    runtime: `main :: IO ()
main = print (head ([] :: [Int]))
`,
    expectSyntax: ["compile_error"],
  },

  prolog: {
    ok: `:- initialization(main, main).

main :-
    read_line_to_string(user_input, Line),
    format("MPLab OK ~w~n", [Line]).
`,
    syntax: `:- initialization(main, main).

main :- write('missing bracket'.
`,
    runtime: `:- initialization(main, main).

main :-
    X is 1 / 0,
    write(X).
`,
    expectSyntax: interpretedSyntax,
  },
};

/** The three checks we run for one language. */
export function checksFor(languageId) {
  const s = SAMPLES[languageId];
  if (!s) return [];
  return [
    { name: "Runs a correct program", code: s.ok, stdin: STDIN, expect: ["success"], stdoutIncludes: OK_TEXT },
    { name: "Reports a syntax error", code: s.syntax, stdin: "", expect: s.expectSyntax },
    { name: "Reports a runtime error", code: s.runtime, stdin: "", expect: ["runtime_error"] },
  ];
}
