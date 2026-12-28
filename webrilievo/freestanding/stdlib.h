#pragma once
// The original estimator needs exactly one scratch allocation.
#include <stddef.h>
extern "C" void* malloc(size_t size) noexcept;
extern "C" void free(void* ptr) noexcept;
