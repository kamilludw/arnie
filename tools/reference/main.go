package main

import (
	"fmt"
	"os"
	"runtime"
	"time"
)

func sales(s string) int64 {
	if len(s) > 8192 || len(s)%2 != 0 {
		return -1
	}
	var total int64
	for i := 0; i < len(s); i += 2 {
		a, b := int64(s[i])-'0', int64(s[i+1])-'0'
		if a < 0 || a > 9 || b < 0 || b > 9 {
			return -1
		}
		total += a*10 + b
	}
	return total
}

func outage(s string) int64 {
	if len(s) > 8192 {
		return -1
	}
	var current, longest int64
	for i := 0; i < len(s); i++ {
		switch s[i] {
		case '0':
			current++
			if current > longest {
				longest = current
			}
		case '1':
			current = 0
		default:
			return -1
		}
	}
	return longest
}

func main() {
	if len(os.Args) != 4 {
		os.Exit(2)
	}
	var work func(string) int64
	switch os.Args[1] {
	case "sales":
		work = sales
	case "outage":
		work = outage
	default:
		os.Exit(2)
	}
	left, right := os.Args[2], os.Args[3]
	var start, end runtime.MemStats
	var samples [9]int64
	var result int64
	for i := -2; i < len(samples); i++ {
		if i == 0 {
			runtime.ReadMemStats(&start)
		}
		then := time.Now()
		for j := 0; j < 64; j++ {
			result = work(left + right)
		}
		if i >= 0 {
			samples[i] = time.Since(then).Nanoseconds()
		}
	}
	runtime.ReadMemStats(&end)
	fmt.Print(result, " ", end.Mallocs-start.Mallocs)
	for _, ns := range samples {
		fmt.Print(" ", ns)
	}
}
