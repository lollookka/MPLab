/*
 * Concept: Primitive Data Types, Storage Sizes, and Implicit/Explicit Conversion
 * Course: WIF3010 - Programming Language Paradigms (MPLab Group 1 - C)
 */
#include <stdio.h>

int main(void) {
    char grade = 'A';
    int count = 42;
    double price = 19.75;

    /* Implicit promotion from int to double in arithmetic expression */
    double total = count * price;

    /* Explicit type casting (truncates fractional part toward zero) */
    int truncated_total = (int)total;

    printf("Grade: %c (ASCII %d)\n", grade, grade);
    printf("Sizes -> char: %zu B, int: %zu B, double: %zu B\n",
           sizeof(char), sizeof(int), sizeof(double));
    printf("Total (implicit double): %.2f\n", total);
    printf("Truncated total (explicit int cast): %d\n", truncated_total);

    return 0;
}
