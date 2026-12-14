-- MPLab Haskell Example 5: Higher-Order Functions
-- Group 9 - Task D
--
-- This program demonstrates higher-order functions.
-- Higher-order functions accept other functions as
-- arguments or return functions as results.
-- Examples include map, filter, foldl and lambda expressions.
-- No standard input is required.

applyTwice :: (Int -> Int) -> Int -> Int
applyTwice f x = f (f x)

main :: IO ()
main = do
    let numbers = [1, 2, 3, 4, 5] :: [Int]

    putStrLn "== Original List =="
    print numbers

    putStrLn "== Map: Double Each Element =="
    print (map (*2) numbers)

    putStrLn "== Filter: Select Even Numbers =="
    print (filter even numbers)

    putStrLn "== Fold: Sum All Elements =="
    print (foldl (+) 0 numbers)

    putStrLn "== Lambda Expression =="
    print (map (\x -> x * x) numbers)

    putStrLn "== Custom Higher-Order Function =="
    print (applyTwice (+3) 5)

-- Expected Output:
-- == Original List ==
-- [1,2,3,4,5]
-- == Map: Double Each Element ==
-- [2,4,6,8,10]
-- == Filter: Select Even Numbers ==
-- [2,4]
-- == Fold: Sum All Elements ==
-- 15
-- == Lambda Expression ==
-- [1,4,9,16,25]
-- == Custom Higher-Order Function ==
-- 11
