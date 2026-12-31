class NonEmpty[T]:
    """A list that is guaranteed to always contain at least one element.

    Negative indexes and slicing are not supported yet.
    """

    def __init__(self, first_item: T, *rest: T) -> None:
        """Create the list from one or more items."""
        ...

    def __len__(self) -> int:
        """Return the number of items."""
        ...

    def __getitem__(self, index: int) -> T:
        """Return the item at index.

        Raises:
            IndexError: If the index is past the end.
            OverflowError: If the index is negative.
        """
        ...

    def __setitem__(self, index: int, value: T) -> None:
        """Replace the item at index.

        Raises:
            IndexError: If the index is past the end.
            OverflowError: If the index is negative.
        """
        ...

    def push(self, item: T) -> None:
        """Add an item to the end."""
        ...

    def pop(self) -> T:
        """Remove and return the last item.

        Raises:
            IndexError: If only one item is left.
        """
        ...

__all__ = ["NonEmpty"]
