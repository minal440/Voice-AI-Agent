def calculate_factorial(n):
    """
    Calculate the factorial of a given integer.

    Args:
        n (int): The input integer.

    Returns:
        int: The factorial of the input integer.

    Raises:
        TypeError: If the input is not an integer.
        ValueError: If the input is a negative integer.
    """
    # Check if input is an integer
    if not isinstance(n, int):
        raise TypeError("Input must be an integer.")

    # Check if input is a non-negative integer
    if n < 0:
        raise ValueError("Input must be a non-negative integer.")

    # Base case: factorial of 0 or 1 is 1
    if n == 0 or n == 1:
        return 1

    # Calculate factorial using recursion
    # However, for large inputs, an iterative approach is more efficient
    # to avoid potential stack overflow errors
    # Here, we use an iterative approach
    factorial = 1
    for i in range(2, n + 1):
        factorial *= i

    return factorial


def main():
    # Example usage
    try:
        print(calculate_factorial(5))  # Output: 120
        print(calculate_factorial(-1))  # Raises ValueError
    except (TypeError, ValueError) as e:
        print(f"Error: {e}")

    try:
        print(calculate_factorial(3.5))  # Raises TypeError
    except (TypeError, ValueError) as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()