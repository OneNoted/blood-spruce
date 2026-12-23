# The language

A Spruce script is a list of statements. The last one may be an expression without a semicolon, and that is the value of the script. Remarks start with `#`. Every example here opens in the [playground](https://onenoted.github.io/blood-spruce/) and runs with `spruce eval`.

```sh
$ spruce eval '3 * (2 + 5)  # a remark'
21
```

## Values

| Type | Written | Notes |
| --- | --- | --- |
| `int` | `42` | Whole numbers of 64 bits. Overflow and division by zero are errors. `-7 / 2` is `-3`, and `-7 % 2` is `-1`. |
| `text` | `"jam\n"` | Unicode text. Escapes are `\n`, `\r`, `\t`, `\"` and `\\`. |
| `bool` | `true`, `false` | Only a `bool` can be a condition. There are no truthy values. |
| `list` | `[1, "two", nil]` | Items of any type. |
| `dict` | `dict { "jam": 4 }` | Keys are text and always stay in order of their bytes. A key given twice is an error. |
| `function` | `fn(x) { x + 1 }` | |
| `nil` | `nil` | The value of anything that has no other. |

From strongest to weakest, the operators are `-` and `!` in front of a value, then `*` `/` `%`, then `+` `-`, then `<` `<=` `>` `>=`, then `==` `!=`, then `&&`, then `||`. `+` also joins two texts or two lists. `<` and its relatives compare two numbers or two texts. `==` compares contents, and values of different types are never equal. `&&` and `||` skip the right side when the left one decides.

## Names and blocks

`let` names a value for good and `var` makes a variable. Each pair of braces is a scope, and a name inside may cover one outside.

```spruce
let base = 9;
let price = if base < 10 {
    let base = base + 3;
    base
} else {
    base
};
print price;
print base;
```

This prints 12 and 9. A block has the value of its last expression, so `if` can be used as a value. It then needs an `else`. As a statement it can do without, as long as its block ends in a semicolon. If a statement ends with an `else` block or is a bare block, put a semicolon after it, unless it is the last one.

## Loops

```spruce
var total = 0;
for n in range(1, 11) {
    if n % 2 == 0 { continue; }
    total = total + n;
}
print total;
```

`while condition { }` repeats, and `for name in value { }` visits the items of a list, the characters of a text or the keys of a dictionary. The loop reads its value once, so changing the variable inside doesn't disturb it. `break;` and `continue;` belong to the nearest loop.

## Functions

```spruce
fn counter(start) {
    var n = start;
    fn(step) {
        n = n + step;
        n
    }
}

let a = counter(4);
let b = counter(20);
print a(1);
print b(2);
print a(3);
```

This prints 5, 22 and 8. A function keeps the variables it uses alive, and every call of `counter` makes a new `n`. Functions return their last expression, or earlier with `return value;`. Parameters can't be assigned to, and a call has to pass exactly as many as there are. A function can call itself, but not one that is declared further down.

## Lists and text

Positions count from 0, or from the end with -1. An index must exist, while a slice takes what there is.

```sh
$ spruce eval 'let xs = range(7, 0, -2); [xs[-1], xs[1:3], put(xs, 0, 9)]'
[1, [5, 3], [9, 5, 3, 1]]
```

Text is counted in Unicode characters, so `"A🛶Ö"[1:]` is `"🛶Ö"`. A letter with a separate combining mark counts as two.

Lists and dictionaries never change. `append`, `put` and `remove` return a new one, and every other name keeps what it had.

## Builtins

| Call | Result |
| --- | --- |
| `len(value)` | How many items, characters or keys |
| `type(value)` | `"int"`, `"text"`, `"bool"`, `"list"`, `"dict"`, `"function"` or `"nil"` |
| `str(value)` | The value as `print` shows it |
| `int(text)` | The number in a text of digits, with an optional sign |
| `range(stop)`, `range(start, stop, step)` | A list of numbers, without `stop` |
| `append(list, value)` | The list with one more item |
| `put(collection, key, value)` | A list with that item replaced, or a dictionary with that key set |
| `split(text, separator)` | The fields as a list, empty ones included |
| `join(texts, separator)` | The reverse |
| `has(dict, key)` | Whether the key is there |
| `get(dict, key, default)` | Its value, or the default |
| `remove(dict, key)` | The dictionary without the key |
| `keys(dict)`, `values(dict)`, `pairs(dict)` | Lists in the order of the keys |
| `parse_json(text)`, `to_json(value)` | From and to JSON. Numbers must be whole. |

A builtin is a function like any other. You can pass it on, or cover its name with your own.

## Modules

```spruce
import sailing as next;
import fares;

next(4, 966)
```

`import sailing` runs `sailing.spr` from the folder of the script that you started, and gives you the value of its last expression, often a function or a dictionary of functions. Everything else in the file stays private. A module runs once, however many files import it. Imports come first in a file. `spruce deps` shows the order.

```sh
$ spruce deps examples/ferry/trips.spr
1 examples/ferry/calendar.spr
2 examples/ferry/sailing.spr <- calendar
3 examples/ferry/fares.spr <- calendar
4 examples/ferry/plan.spr <- sailing as next, fares as cost
5 examples/ferry/trips.spr <- plan
```

## Limits

| What | Most |
| --- | --- |
| Instructions in a run | 100,000,000, or what you pass with `--steps` |
| Memory for values | 256 MiB |
| Source of a script and its modules | 1 MiB in 64 files |
| One text, or a JSON document | 1 MiB |
| Everything printed, in the debugger and the playground | 1 MiB |
| Items from one `range` | 65,536 |
| Lists and dictionaries inside each other | 64 |
| Calls inside each other | 256 |
| Parameters of a function | 32 |
| Names visible at one place | 256 |

Large values cost extra instructions, about one for each KiB that is copied or compared. So the limit on instructions also limits the time.
