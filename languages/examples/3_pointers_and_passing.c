/*
 * Concept: Pointers, Dereferencing, and Simulating Pass-by-Reference via Addresses
 * Course: WIF3010 - Programming Language Paradigms (MPLab Group 1 - C)
 */
#include <stdio.h>

/* C passes all arguments by value; passing a pointer copies the memory address */
void swap_ints(int *a, int *b) {
    int temp = *a;
    *a = *b;
    *b = temp;
}

int main(void) {
    int x = 10;
    int y = 25;

    printf("Before swap: x = %d, y = %d\n", x, y);
    swap_ints(&x, &y);
    printf("After swap:  x = %d, y = %d\n", x, y);

    return 0;
}
