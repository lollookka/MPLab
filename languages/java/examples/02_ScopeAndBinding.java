// Scope and Binding
// Block scope, shadowing, static vs instance fields, static vs dynamic binding, effectively-final closures

import java.util.function.IntUnaryOperator;

public class ScopeAndBinding {
    private static int sharedCount = 0; // class-level (static) variable
    private final int id;               // instance variable

    public ScopeAndBinding(int id) {
        this.id = id; // 'id' parameter shadows field 'this.id'
        sharedCount++;
    }

    public void showShadowing() {
        int id = 999; // local variable shadows field 'this.id'
        System.out.println("Local id   = " + id);
        System.out.println("Field id   = " + this.id);
        System.out.println("Shared cnt = " + sharedCount);
    }

    // Overloading -> resolved at compile time (static binding)
    static String describe(Object o) { return "describe(Object): " + o; }
    static String describe(String s) { return "describe(String): " + s; }

    // Overriding -> resolved at run time (dynamic binding)
    static class Animal {
        String sound() { return "..."; }
    }

    static class Cat extends Animal {
        @Override
        String sound() { return "meow"; }
    }

    public static void main(String[] args) {
        System.out.println("=== 1. Block scope ===");
        int outer = 10;
        {
            int inner = 20;
            System.out.println("Inside block: outer=" + outer + ", inner=" + inner);
        }
        // System.out.println(inner); // compile error: inner is out of scope here

        System.out.println("\n=== 2. Shadowing and static vs instance variables ===");
        ScopeAndBinding first = new ScopeAndBinding(1);
        ScopeAndBinding second = new ScopeAndBinding(2);
        first.showShadowing();
        second.showShadowing();

        System.out.println("\n=== 3. Static binding (overloading) ===");
        Object o = "hello";
        System.out.println("Declared as Object: " + describe(o));
        System.out.println("Declared as String: " + describe("hello"));

        System.out.println("\n=== 4. Dynamic binding (overriding) ===");
        Animal pet = new Cat();
        System.out.println("pet.sound() -> " + pet.sound());

        System.out.println("\n=== 5. Lambda capturing an effectively-final variable ===");
        int factor = 3; // effectively final (never reassigned)
        IntUnaryOperator multiply = n -> n * factor;
        System.out.println("multiply(7) = " + multiply.applyAsInt(7));
    }
}
