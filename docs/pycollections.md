# pyconstructs.pycollections

Collection-related data structures.

## Imports

```python
from pyconstructs.pycollections import NonEmpty
```

---

## NonEmpty

### `NonEmpty[T]`

A generic sequence that guarantees it always contains at least one element.

Unlike ordinary Python sequences, a `NonEmpty` cannot be constructed without providing an initial element.

Type parameters:

- `T`: Type of the elements stored in the collection.

### Construction

```python
NonEmpty(first_item: T, rest: tuple[T, ...] | None = None)
```

Creates a new non-empty collection.

Parameters:

- `first_item`: The initial element. Required.
- `rest`: Optional tuple of additional elements.

Example:

```python
numbers = NonEmpty(1, (2, 3, 4))
```

A collection can also be constructed with just one element:

```python
numbers = NonEmpty(1)
```

The collection stores its elements in the order they are provided.

---

## Indexing

### `__getitem__(index: int) -> T`

Returns the element at the specified index.

Supports positive and negative indexing.

```python
numbers = NonEmpty(10, (20, 30, 40))

numbers[0]   # 10
numbers[1]   # 20
numbers[-1]  # 40
```

Raises `IndexError` when the index is outside the collection's bounds.

### `__getitem__(index: slice) -> tuple[T, ...]`

Returns a tuple containing the selected elements.

Slices can produce empty tuples.

```python
numbers = NonEmpty(10, (20, 30, 40))

numbers[1:3]  # (20, 30)
numbers[::-1] # (40, 30, 20, 10)
numbers[4:]   # ()
```

Slicing returns a regular tuple, not another `NonEmpty`, because a slice is not guaranteed to contain elements.

---

## Length

### `__len__() -> int`

Returns the number of elements in the collection.

```python
numbers = NonEmpty(10, (20, 30))

len(numbers)  # 3
```

---

## Mutation

### `append(item: T) -> None`

Adds an element to the end of the collection.

Modifies the existing collection.

Parameters:

- `item`: The element to append.

```python
numbers = NonEmpty(1, (2, 3))

numbers.append(4)

list(numbers)  # [1, 2, 3, 4]
```

Appending an element never violates the non-empty guarantee.

### `pop() -> T`

Removes and returns the last element of the collection.

Modifies the existing collection.

```python
numbers = NonEmpty(1, (2, 3))

last = numbers.pop()

print(last)          # 3
print(list(numbers)) # [1, 2]
```

Raises `IndexError` if the collection contains only one element.

The last remaining element cannot be removed because doing so would violate the non-empty guarantee.

---

## Searching

### `find_index(key: T) -> int | None`

Searches for an element equal to `key` and returns its index.

Parameters:

- `key`: The element to search for.

Returns:

- The index of the first matching element.
- `None` if no matching element exists.

```python
numbers = NonEmpty(10, (20, 30, 20))

numbers.find_index(20)  # 1
numbers.find_index(30)  # 2
numbers.find_index(99)  # None
```

When multiple matching elements exist, the index of the first occurrence is returned.

Unlike the inherited `Sequence.index()` method, `find_index()` does not raise `ValueError` when an element is missing.

---

## Sequence Compatibility

`NonEmpty` implements Python's `collections.abc.Sequence` interface.

It supports normal sequence operations, including:

- Iteration.
- Element membership checks.
- Unpacking.
- Reversed iteration.
- Conversion to other sequence types.
- Element counting.
- Index searching through the inherited `index()` method.

Example:

```python
numbers = NonEmpty(1, (2, 3))

for number in numbers:
    print(number)

values = list(numbers)
values = tuple(numbers)

print(2 in numbers)          # True
print(numbers.count(2))      # 1
print(numbers.index(3))      # 2
```

The inherited `Sequence.index()` method raises `ValueError` when an element is not found. Use `find_index()` when a missing element should return `None` instead.

Although `NonEmpty` implements the `Sequence` interface, it also provides its own mutation methods.

---

## Non-Empty Guarantee

The constructor requires an initial element, preventing construction of an empty collection through the public constructor.

The supported mutation methods preserve this guarantee:

- `append()` adds an element without affecting the existing elements.
- `pop()` prevents removal of the final element.

Slicing returns a regular tuple because an arbitrary slice may be empty.
