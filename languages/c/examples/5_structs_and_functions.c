/*
 * Concept: Composite Data Structures (struct) and Function Decomposition
 * Course: WIF3010 - Programming Language Paradigms (MPLab Group 1 - C)
 */
#include <stdio.h>

struct Rectangle {
    double width;
    double height;
};

double area(struct Rectangle r) {
    return r.width * r.height;
}

double perimeter(struct Rectangle r) {
    return 2.0 * (r.width + r.height);
}

int main(void) {
    struct Rectangle rect = { .width = 4.5, .height = 3.0 };
    printf("Width: %.2f, Height: %.2f\n", rect.width, rect.height);
    printf("Area: %.2f, Perimeter: %.2f\n", area(rect), perimeter(rect));
    return 0;
}
