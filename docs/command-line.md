# The command line

`spruce --help` lists the commands, and `spruce COMMAND --help` the options of one. The exit status is 0 when all went well, 1 for a mistake in a script or a file that can't be read, and 2 for a malformed command.

## Run and check

`spruce run FILE` runs a script. You see what it prints as it goes. `spruce check FILE` compiles the script and its modules without running them.

```sh
$ spruce run examples/shop.spr
2 tea sold, 4 left
1 jam sold, 3 left
3 jam sold, 0 left
1 tea sold, 3 left
examples/shop.spr:4:21: missing key "jam"
    let left = stock[item] - count;
                    ^
  at sell (examples/shop.spr:13:20)
```

A mistake names the file, the line and the column, and then the calls that led there. Columns count UTF-16 units, as editors do.

`spruce eval CODE` runs a piece of code and shows its value. It also takes a file.

`run`, `eval`, `filter`, `profile` and `debug` stop after 100 million instructions. `--steps N` changes that.

## Filter JSON

```sh
$ spruce filter examples/dispatch.spr examples/orders.json
{"pending":[3],"regions":{"East":8,"South, coastal":15,"West":10},"shipped":33}
```

The last value of the script has to be a function of one argument. It gets the document, and its result is written as JSON. Leave out the file, or write `-`, to read from standard input. This filter keeps the ids of the orders that have no quantity:

```spruce
fn(orders) {
    var ids = [];
    for row in orders {
        if get(row, "units", nil) == nil { ids = append(ids, row["id"]); }
    }
    ids
}
```

JSON `null` is `nil`. Numbers must be whole and fit in 64 bits, and a key that appears twice is an error. A filter may not print, so that its output is always one document.

## Find the slow function

```sh
$ spruce profile examples/primes.spr
5356 steps, 6 calls deep

steps     calls     function
2872      288       <anonymous>  examples/primes.spr:2:5
2043      1         primes  examples/primes.spr:5:4
356       26        <anonymous>  examples/primes.spr:21:5
50        25        <anonymous>  examples/primes.spr:6:18
22        1         <script>  examples/primes.spr:1:1
8         4         exclude  examples/primes.spr:1:4
5         1         count  examples/primes.spr:19:4
```

Steps are instructions, not time, so two runs always give the same numbers. Each instruction counts for the function it is in, and a call counts for the caller.

## Look inside

`spruce disasm CODE` shows what the machine executes: the number of the instruction, its line and column, and the instruction.

```sh
$ spruce disasm 'true || 1 / 0 == 0'
0     1:1      true
1     1:6      if.true 8
2     1:9      int 1
3     1:13     int 0
4     1:11     div
5     1:18     int 0
6     1:15     eq
7     1:6      check.bool
```

`if.true 8` jumps past the division, so this is `true` and not an error. `spruce tokens CODE` shows the step before, the words and symbols of the source. Both take a file as well.
