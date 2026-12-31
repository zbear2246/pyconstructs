use std::{
    alloc::{Layout, alloc, dealloc, handle_alloc_error},
    mem::MaybeUninit,
    ptr::NonNull,
};

use pyo3::{exceptions::PyIndexError, prelude::*, types::PyTuple};

pub struct InnerNonEmpty<T> {
    ptr: NonNull<MaybeUninit<T>>,
    length: usize,
    capacity: usize,
}

impl<T> Drop for InnerNonEmpty<T> {
    fn drop(&mut self) {
        for index in 0..self.length {
            unsafe {
                let ptr = &mut *self.ptr.as_ptr().add(index);
                ptr.assume_init_drop();
            };
        }

        unsafe { Self::deallocate_buffer(self.ptr, self.capacity) };
    }
}

unsafe impl<T: Send> Send for InnerNonEmpty<T> {}
unsafe impl<T: Sync> Sync for InnerNonEmpty<T> {}

impl<T> InnerNonEmpty<T> {
    pub fn new(first: T) -> Self {
        let ptr = Self::allocate(1);

        unsafe { ptr.as_ptr().write(MaybeUninit::new(first)) };

        Self {
            ptr: ptr,
            length: 1,
            capacity: 1,
        }
    }

    pub fn len(&self) -> usize {
        self.length
    }

    pub fn get(&self, index: usize) -> Option<&T> {
        if index >= self.length {
            None
        } else {
            Some(unsafe { (&*self.ptr.as_ptr().add(index)).assume_init_ref() })
        }
    }

    pub fn set(&mut self, index: usize, value: T) -> PyResult<()> {
        if index >= self.length {
            Err(PyIndexError::new_err("Index is out of bounds"))
        } else {
            unsafe { *(&mut *self.ptr.as_ptr().add(index)).assume_init_mut() = value };
            Ok(())
        }
    }

    pub fn push(&mut self, item: T) {
        let mut capacity = self.capacity;

        if self.length == self.capacity {
            capacity *= 2;

            let new_alloc = Self::allocate(capacity);

            for index in 0..self.length {
                unsafe {
                    new_alloc
                        .as_ptr()
                        .add(index)
                        .write(self.ptr.as_ptr().add(index).read());
                };
            }

            unsafe {
                Self::deallocate_buffer(self.ptr, self.capacity);
            };

            self.ptr = new_alloc;

            self.capacity = capacity;
        }

        unsafe {
            self.ptr
                .as_ptr()
                .add(self.length)
                .write(MaybeUninit::new(item));
        }

        self.length += 1;
    }

    pub fn pop(&mut self) -> Option<T> {
        if self.length == 1 {
            None
        } else {
            self.length -= 1;
            Some(unsafe { (&*self.ptr.as_ptr().add(self.length)).assume_init_read() })
        }
    }

    fn allocate(capacity: usize) -> NonNull<MaybeUninit<T>> {
        if size_of::<T>() == 0 {
            NonNull::<MaybeUninit<T>>::dangling()
        } else {
            let layout = Layout::array::<MaybeUninit<T>>(capacity)
                .expect("Failed to create initial allocation layout");
            match NonNull::new(unsafe { alloc(layout) }.cast::<MaybeUninit<T>>()) {
                Some(e) => e,
                None => handle_alloc_error(layout),
            }
        }
    }

    unsafe fn deallocate_buffer(ptr: NonNull<MaybeUninit<T>>, capacity: usize) {
        let layout = Layout::array::<MaybeUninit<T>>(capacity).expect("Failed to create layout");

        if layout.size() != 0 {
            unsafe {
                dealloc(ptr.as_ptr().cast::<u8>(), layout);
            }
        }
    }
}

#[pyclass(generic)]
struct NonEmpty {
    inner: InnerNonEmpty<Py<PyAny>>,
}

#[pymethods]
impl NonEmpty {
    #[new]
    #[pyo3(signature = (first_item, *rest))]
    fn new(first_item: Bound<'_, PyAny>, rest: &Bound<'_, PyTuple>) -> Self {
        let mut inner = InnerNonEmpty::new(first_item.unbind());

        for i in rest.iter() {
            inner.push(i.unbind());
        }

        Self { inner: inner }
    }

    fn __getitem__(&self, py: Python<'_>, index: usize) -> PyResult<Py<PyAny>> {
        match self.inner.get(index) {
            Some(e) => Ok(e.clone_ref(py)),
            None => Err(PyIndexError::new_err("Out of bounds")),
        }
    }

    fn push(&mut self, item: Py<PyAny>) {
        self.inner.push(item);
    }

    fn __setitem__(&mut self, index: usize, value: Py<PyAny>) -> PyResult<()> {
        self.inner.set(index, value)
    }

    fn pop(&mut self) -> PyResult<Py<PyAny>> {
        match self.inner.pop() {
            Some(e) => Ok(e),
            None => Err(PyIndexError::new_err(
                "Cannot pop from a NonEmpty collection with only one element.",
            )),
        }
    }

    fn __len__(&self) -> usize {
        self.inner.len()
    }
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<NonEmpty>()?;

    Ok(())
}
