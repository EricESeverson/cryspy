# 2.1.A review item: Group 3's crt for moduli that share a factor.
# Not part of cryspy. It goes in only if someone fixes it during the review.
#
# Find the bug: crt((1, 4), (3, 6)) should give (9, 12), but this crashes.
# Leave a comment on the line that causes it.
#
# VOTE Q4: when crt gets pairs with no solution, e.g. (1, 4), (2, 6),
# it should raise an error. Which one?
#   Q4 option A: ValueError (what mult_inverse raises now)
#   Q4 option B: ArithmeticError
#   Q4 option C: a new cryspy error (name it in your comment)
import cryspy as cp


def crt(*args) -> tuple[int, int]:
    """Does crt on input. Works with non-coprime mods

    Args:
        *args: a bunch of tuples (x_i, m_i)

    Returns:
        a tuple (x, m) that satisfies given conditions
        None if no solution
    """
    for i, (x, m) in enumerate(args):
        for j in range(i+1, len(args)):
            g = cp.gcd(m, args[j][1])
            if g != 1:
                args = (*args[:i], (x, m/g), *args[i+1:])

    return cp.crt(*args)
