module Main where

main :: IO ()
main = do
  input <- getLine
  let divisor = read input :: Int
  print (10 `div` divisor)
