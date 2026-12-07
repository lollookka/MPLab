// Type Checking
// Static type checking, var inference, generic type erasure, dynamic checks, instanceof pattern matching

import java.util.ArrayList;
import java.util.List;

public class TypeChecking {
    public static void main(String[] args) {
        System.out.println("=== 1. Static type checking (uncomment a line below to trigger compile_error) ===");
        // int n = "42";
        // String s = 123;
        System.out.println("All static types verified by javac before execution.");

        System.out.println("\n=== 2. Local variable type inference ('var' is still static) ===");
        var count = 42; // inferred as int
        // count = "forty-two"; // compile error: incompatible types
        System.out.println("var count = " + count + " (inferred as int)");

        System.out.println("\n=== 3. Generic type erasure at run time ===");
        List<String> strings = new ArrayList<>();
        List<Integer> ints = new ArrayList<>();
        System.out.println("strings.getClass() == ints.getClass(): " + (strings.getClass() == ints.getClass()));
        System.out.println("Runtime class: " + strings.getClass().getName());

        System.out.println("\n=== 4. Dynamic check: ClassCastException ===");
        Object value = "not an integer";
        try {
            Integer bad = (Integer) value;
            System.out.println(bad);
        } catch (ClassCastException e) {
            System.out.println("Caught ClassCastException: " + e.getMessage());
        }

        System.out.println("\n=== 5. Dynamic check: ArrayStoreException (covariant arrays) ===");
        Object[] arr = new String[2];
        try {
            arr[0] = "ok";
            arr[1] = 123; // compiles, but fails at run time
        } catch (ArrayStoreException e) {
            System.out.println("Caught ArrayStoreException: " + e.getMessage());
        }

        System.out.println("\n=== 6. Pattern matching with instanceof ===");
        Object[] items = { "MPLab", 2026, 3.14 };
        for (Object item : items) {
            if (item instanceof String text) {
                System.out.println("String of length " + text.length() + ": " + text);
            } else if (item instanceof Integer num) {
                System.out.println("Integer doubled: " + (num * 2));
            } else {
                System.out.println("Other (" + item.getClass().getSimpleName() + "): " + item);
            }
        }
    }
}
