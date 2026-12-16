/*
 * Concept: Lexical (Block) Scope, Variable Shadowing, and Static vs. Automatic Lifetime
 * Course: WIF3010 - Programming Language Paradigms (MPLab Group 1 - C)
 */
#include <stdio.h>

int counter = 100; /* File-scope (global) variable */

static int next_id(void) {
    static int id = 0; /* Retains value across calls (static storage duration) */
    id += 1;
    return id;
}

int main(void) {
    int counter = 10; /* Shadows file-scope 'counter' inside main */

    printf("Outer main counter: %d\n", counter);

    {
        int counter = 5; /* Shadows main's 'counter' inside inner block */
        printf("Inner block counter: %d\n", counter);
    }

    printf("After inner block, main counter: %d\n", counter);
    printf("Static IDs generated: %d, %d, %d\n", next_id(), next_id(), next_id());

    return 0;
}
