// Parameter Passing
// Java is strictly pass-by-value: primitives, object references, failed swap, immutable String, varargs

import java.util.Arrays;

public class ParameterPassing {
    static class Box {
        int value;
        Box(int value) { this.value = value; }
        @Override public String toString() { return "Box(" + value + ")"; }
    }

    static void incrementPrimitive(int x) {
        x = x + 1;
    }

    static void mutateBox(Box b) {
        b.value = 99; // mutates the object the copied reference points to
    }

    static void reassignBox(Box b) {
        b = new Box(500); // only rebinds the local copy of the reference
    }

    static void swap(Box a, Box b) {
        Box tmp = a;
        a = b;
        b = tmp; // swaps local copies only; caller is unaffected
    }

    static void appendExclamation(String s) {
        s = s + "!"; // Strings are immutable; creates a new String locally
    }

    static int sumAll(int... values) {
        int total = 0;
        for (int v : values) {
            total += v;
        }
        return total;
    }

    public static void main(String[] args) {
        System.out.println("=== 1. Primitive parameter (value copied) ===");
        int n = 10;
        incrementPrimitive(n);
        System.out.println("After incrementPrimitive(n): n = " + n);

        System.out.println("\n=== 2. Object reference (reference value copied) ===");
        Box box = new Box(1);
        mutateBox(box);
        System.out.println("After mutateBox(box)   : " + box);
        reassignBox(box);
        System.out.println("After reassignBox(box) : " + box);

        System.out.println("\n=== 3. Why swap(a, b) fails in Java ===");
        Box first = new Box(10);
        Box second = new Box(20);
        swap(first, second);
        System.out.println("After swap(first, second): first=" + first + ", second=" + second);

        System.out.println("\n=== 4. Immutable String ===");
        String greeting = "Hello";
        appendExclamation(greeting);
        System.out.println("After appendExclamation: " + greeting);

        System.out.println("\n=== 5. Varargs ===");
        System.out.println("sumAll(1, 2, 3, 4, 5) = " + sumAll(1, 2, 3, 4, 5));
        int[] nums = { 10, 20, 30 };
        System.out.println("sumAll(" + Arrays.toString(nums) + ") = " + sumAll(nums));
    }
}
