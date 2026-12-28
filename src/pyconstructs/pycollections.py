"""Collection-related data structures and constructs.

Provides alternative collection types with additional guarantees
and behaviors not directly provided by Python's built-in collections.
"""

from collections.abc import Sequence
from typing import overload


class NonEmpty[T](Sequence[T]):
    """A sequence that guarantees it always contains at least one element.

    Elements are stored in order and can be accessed using standard
    sequence indexing and slicing.

    The collection supports appending and removing elements while
    preserving its non-empty guarantee.

    Type parameters:
        T: The type of elements stored in the collection.
    """

    def __init__(self, first_item: T, rest: tuple[T, ...] | None = None) -> None:
        """Initialize a non-empty sequence.

        Args:
            first_item: The first element of the sequence.
            rest: Optional tuple of additional elements.
        """
        self.__items: tuple[T, ...] = (first_item, *(rest or ()))

    @overload
    def __getitem__(self, index: int) -> T: ...

    @overload
    def __getitem__(
        self, index: slice[int | None, int | None, int | None]
    ) -> tuple[T, ...]: ...

    def __getitem__(
        self, index: int | slice[int | None, int | None, int | None]
    ) -> T | tuple[T, ...]:
        """Retrieve an element or slice of the sequence.

        Args:
            index: An integer index or slice.

        Returns:
            The element at the specified index, or a tuple containing
            the elements selected by the slice.

        Raises:
            IndexError: If an integer index is outside the sequence's bounds.
        """
        return self.__items[index]

    def __len__(self) -> int:
        """Return the number of elements in the sequence."""
        return len(self.__items)

    def append(self, item: T) -> None:
        """Append an element to the end of the sequence.

        Modifies the existing collection.

        Args:
            item: The element to append.
        """
        self.__items = (*self.__items, item)

    def pop(self) -> T:
        """Remove and return the last element of the sequence.

        Modifies the existing collection.

        Returns:
            The element that was removed.

        Raises:
            IndexError: If the sequence contains only one element.
                Removing the final element would violate the non-empty guarantee.
        """
        if len(self.__items) == 1:
            raise IndexError(
                "Cannot pop from a NonEmpty collection with only one element."
            )

        item = self.__items[-1]
        self.__items = self.__items[:-1]

        return item

    def find_index(self, key: T) -> int | None:
        """Find the index of the first occurrence of an element.

        Args:
            key: The element to search for.

        Returns:
            The index of the first matching element, or None if no
            matching element exists.
        """
        for index, item in enumerate(self.__items):
            if key == item:
                return index

        return None


__all__ = ["NonEmpty"]
