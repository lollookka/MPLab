// Object-Oriented & Functional
// Interfaces with default methods, records, encapsulation, inheritance, polymorphism, lambdas and streams

import java.util.Comparator;
import java.util.List;

public class ObjectOriented {
    interface Describable {
        String name();
        double area();

        // Interface default method
        default String summary() {
            return String.format("%-12s area = %.2f", name(), area());
        }
    }

    // Abstract base class (encapsulation + inheritance)
    abstract static class Shape implements Describable {
        private final String label;

        protected Shape(String label) {
            this.label = label;
        }

        @Override
        public String name() {
            return label;
        }
    }

    static final class Circle extends Shape {
        private final double radius;

        Circle(double radius) {
            super("Circle");
            this.radius = radius;
        }

        @Override
        public double area() {
            return Math.PI * radius * radius;
        }
    }

    // Record (immutable data carrier implementing an interface)
    record Rectangle(double width, double height) implements Describable {
        @Override public String name() { return "Rectangle"; }
        @Override public double area() { return width * height; }
    }

    public static void main(String[] args) {
        List<Describable> shapes = List.of(
                new Circle(3.0),
                new Rectangle(4.0, 5.0),
                new Circle(1.5),
                new Rectangle(2.0, 6.0)
        );

        System.out.println("=== 1. Polymorphism + default interface methods ===");
        shapes.forEach(s -> System.out.println("  " + s.summary()));

        System.out.println("\n=== 2. Streams, lambdas & method references (area >= 10, sorted) ===");
        List<String> large = shapes.stream()
                .filter(s -> s.area() >= 10.0)
                .sorted(Comparator.comparingDouble(Describable::area))
                .map(Describable::summary)
                .toList();
        large.forEach(line -> System.out.println("  " + line));

        double totalArea = shapes.stream()
                .mapToDouble(Describable::area)
                .sum();
        System.out.printf("%nTotal area = %.2f%n", totalArea);
    }
}
