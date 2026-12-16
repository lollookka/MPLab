-- MPLab Haskell Example 2: Scope and Binding
-- Group 9 - Task D
--
-- This program demonstrates lexical scope,
-- immutable bindings and variable shadowing.
-- A local binding can shadow an outer binding
-- without modifying its original value.
-- No standard input is required.

x :: Int
x = 10

main :: IO ()
main = do
    putStrLn "== Global Binding =="
    print x

    putStrLn "== Local Binding =="
    let x = 20 :: Int
    print x

    putStrLn "== Nested Scope =="
    print (let x = 30 :: Int in x)

    putStrLn "== Return to Local Scope =="
    print x

-- Expected Output:
-- == Global Binding ==
-- 10
-- == Local Binding ==
-- 20
-- == Nested Scope ==
-- 30
-- == Return to Local Scope ==
-- 20
