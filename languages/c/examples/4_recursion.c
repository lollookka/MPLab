/*
 * Concept: Recursive Functions and Stack Frames
 * Course: WIF3010 - Programming Language Paradigms (MPLab Group 1 - C)
 */
#include <stdio.h>

unsigned long long factorial(unsigned int n) {
    if (n <= 1) {
        return 1ULL; /* Base case */
    }
    return (unsigned long long)n * factorial(n - 1); /* Recursive step */
}

int main(void) {
    unsigned int num = 6;
    printf("Factorial of %u is %llu\n", num, factorial(num));
    return 0;
}
