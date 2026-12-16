// Goroutines and Channels
// Concurrency in Go: lightweight goroutines that communicate by sending values over channels
//
// Optional input: how many numbers to square (default 5, max 20).
package main

import (
	"fmt"
	"sync"
)

type result struct {
	worker int
	n      int
	square int
}

// worker takes jobs from one channel and sends answers on another.
// It shares no variables with other goroutines: all data moves through channels.
func worker(id int, jobs <-chan int, results chan<- result, wg *sync.WaitGroup) {
	defer wg.Done()
	for n := range jobs {
		results <- result{worker: id, n: n, square: n * n}
	}
}

func main() {
	count := 5
	if _, err := fmt.Scan(&count); err != nil || count < 1 || count > 20 {
		count = 5
	}

	fmt.Println("== Starting 3 goroutines ==")
	jobs := make(chan int)
	results := make(chan result)
	var wg sync.WaitGroup
	for id := 1; id <= 3; id++ {
		wg.Add(1)
		go worker(id, jobs, results, &wg) // "go" starts a function concurrently
	}

	// Send the jobs from another goroutine, then close the channel
	// so the workers' range loops end.
	go func() {
		for n := 1; n <= count; n++ {
			jobs <- n
		}
		close(jobs)
	}()

	// Close results once every worker has finished.
	go func() {
		wg.Wait()
		close(results)
	}()

	// Receiving blocks until a value arrives, so no locks are needed.
	answers := make([]int, count+1)
	handled := map[int]int{}
	for r := range results {
		answers[r.n] = r.square
		handled[r.worker]++
	}

	fmt.Printf("== Squares of 1..%d ==\n", count)
	sum := 0
	for n := 1; n <= count; n++ {
		fmt.Printf("%2d squared = %3d\n", n, answers[n])
		sum += answers[n]
	}
	fmt.Printf("Sum of squares = %d\n", sum)

	fmt.Println("\n== Who did the work ==")
	jobsDone := 0
	for id := 1; id <= 3; id++ {
		jobsDone += handled[id]
	}
	fmt.Printf("3 workers handled %d jobs between them.\n", jobsDone)
	fmt.Println("The split between workers changes from run to run:")
	fmt.Println("the scheduler decides, but channels keep the answers correct.")
}
