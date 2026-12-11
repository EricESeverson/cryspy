import math
import numpy as np
import matplotlib.pyplot as plt
from collections import Counter



# ------------------------------------------------------------
# 0. Entropy
# ------------------------------------------------------------

def shannon_entropy(values):
    """Calculate empirical Shannon entropy in bits per symbol.

    Args:
        values: Iterable of symbols
    Returns:
        Empirical Shannon entropy.
    """
    values = list(values)

    if not values:
        return 0.0

    counts = Counter(values)
    total = len(values)

    return -sum(
        (count / total) * math.log2(count / total)
        for count in counts.values()
    )


# ------------------------------------------------------------
# 1. Sequence plot
# ------------------------------------------------------------

def plot_sequence(values, title="Generated sequence"):
    """Plot the values in a generated sequence.

    Args:
        values: Sequence of numerical values.
        title: Plot title.
    """
    values = list(values)

    plt.figure(figsize=(12, 4))
    plt.plot(values, marker=".", linewidth=0.8)
    plt.title(title)
    plt.xlabel("Index")
    plt.ylabel("Value")
    plt.grid(True)
    plt.show()


# ------------------------------------------------------------
# 2. Frequency plot
# ------------------------------------------------------------

def plot_frequencies(
    values,
    possible_values=None,
    title="Frequency distribution"
):
    """Plot how frequently each possible value appears.

    Args:
        values: Generated sequence.
        possible_values: Values to display on the x-axis.
        title: Plot title.
    """
    values = list(values)

    if not values:
        print("Cannot plot frequencies of an empty sequence.")
        return

    if possible_values is None:
        possible_values = sorted(set(values))

    counts = Counter(values)
    frequencies = [counts[x] for x in possible_values]

    plt.figure(figsize=(12, 4))
    plt.bar(possible_values, frequencies)
    plt.title(title)
    plt.xlabel("Value")
    plt.ylabel("Count")
    plt.grid(axis="y")
    plt.show()


# ------------------------------------------------------------
# 3. Bigram counts and heatmap
# ------------------------------------------------------------

def bigram_counts(values):
    """Count consecutive pairs in a sequence.

    Args:
        values: Sequence of symbols.

    Returns:
        Dictionary mapping each pair to its count.
    """
    values = list(values)

    return Counter(
        (values[i], values[i + 1])
        for i in range(len(values) - 1)
    )


def plot_bigram_heatmap(
    values,
    alphabet=None,
    title="Bigram frequencies",
    max_alphabet_size=32
):
    """Plot consecutive-pair frequencies as a heatmap.

    Args:
        values: Sequence of symbols.
        alphabet: Possible symbols to display.
        title: Plot title.
        max_alphabet_size: Maximum number of symbols to display.
    """
    values = list(values)

    if len(values) < 2:
        print("Need at least two values for a bigram plot.")
        return

    if alphabet is None:
        alphabet = sorted(set(values))

    # Keep the most common symbols if the alphabet is too large.
    # This prevents an unreadably large heatmap.
    if len(alphabet) > max_alphabet_size:
        counts = Counter(values)
        alphabet = [
            symbol for symbol, _ in counts.most_common(max_alphabet_size)
        ]
        alphabet = sorted(alphabet)
        print(
            f"Bigram plot limited to the {max_alphabet_size} "
            "most common symbols."
        )

    index = {symbol: i for i, symbol in enumerate(alphabet)}
    matrix = np.zeros((len(alphabet), len(alphabet)))

    counts = bigram_counts(values)

    for (a, b), count in counts.items():
        if a in index and b in index:
            matrix[index[a]][index[b]] = count

    plt.figure(figsize=(7, 6))
    plt.imshow(matrix, cmap="viridis", interpolation="nearest")
    plt.colorbar(label="Count")

    plt.xticks(range(len(alphabet)), alphabet)
    plt.yticks(range(len(alphabet)), alphabet)

    plt.xlabel("Second symbol")
    plt.ylabel("First symbol")
    plt.title(title)

    # Write counts inside the cells when the heatmap is small.
    if len(alphabet) <= 16:
        for i in range(len(alphabet)):
            for j in range(len(alphabet)):
                plt.text(
                    j, i, int(matrix[i, j]),
                    ha="center", va="center", color="white"
                )

    plt.tight_layout()
    plt.show()


# ------------------------------------------------------------
# 4. Autocorrelation plot
# ------------------------------------------------------------

def plot_autocorrelation(
    values,
    max_lag=50,
    title="Autocorrelation"
):
    """Plot correlations between a sequence and shifted copies of itself.

    Args:
        values: Numerical sequence.
        max_lag: Maximum shift to investigate.
        title: Plot title.

    Returns:
        List of autocorrelation values, starting with lag zero.
    """
    values = np.asarray(list(values), dtype=float)

    if len(values) < 2:
        print("Need at least two values for autocorrelation.")
        return []

    # Center the data around its mean.
    values = values - np.mean(values)

    # A constant sequence has no defined correlation.
    denominator = np.dot(values, values)

    if denominator == 0:
        print("Autocorrelation is undefined for a constant sequence.")
        return []

    max_lag = min(max_lag, len(values) - 1)

    correlations = []

    for lag in range(max_lag + 1):
        correlation = (
            np.dot(values[:len(values) - lag],
                   values[lag:])
            / denominator
        )
        correlations.append(correlation)

    plt.figure(figsize=(12, 4))
    plt.stem(range(max_lag + 1), correlations)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.title(title)
    plt.xlabel("Lag")
    plt.ylabel("Autocorrelation")
    plt.grid(True)
    plt.show()

    return correlations


# ------------------------------------------------------------
# 5. Run-length distribution
# ------------------------------------------------------------

def run_lengths(values):
    """Find the lengths of consecutive runs of identical symbols.

    Args:
        values: Sequence of symbols.

    Returns:
        List containing the length of each run.
    """
    values = list(values)

    if not values:
        return []

    lengths = []
    current_length = 1

    for i in range(1, len(values)):
        if values[i] == values[i - 1]:
            current_length += 1
        else:
            lengths.append(current_length)
            current_length = 1

    lengths.append(current_length)

    return lengths


def plot_run_lengths(
    values,
    title="Run-length distribution"
):
    """Plot the distribution of consecutive run lengths.

    Args:
        values: Sequence of symbols.
        title: Plot title.
    """
    lengths = run_lengths(values)

    if not lengths:
        print("Cannot plot runs of an empty sequence.")
        return

    counts = Counter(lengths)

    plt.figure(figsize=(10, 4))
    plt.bar(counts.keys(), counts.values())
    plt.title(title)
    plt.xlabel("Run length")
    plt.ylabel("Number of runs")
    plt.xticks(sorted(counts.keys()))
    plt.grid(axis="y")
    plt.show()


# ------------------------------------------------------------
# 6. Convert integer outputs into bits
# ------------------------------------------------------------

def integers_to_bits(values, bits_per_value):
    """Convert nonnegative integers into a binary sequence.

    Args:
        values: Iterable of nonnegative integers.
        bits_per_value: Number of bits used for each integer.

    Returns:
        List of binary digits (0s and 1s).
    """
    if bits_per_value <= 0:
        raise ValueError("bits_per_value must be positive")

    bits = []

    for value in values:
        if value < 0 or value >= 2 ** bits_per_value:
            raise ValueError("Value does not fit in bits_per_value bits")

        binary = format(value, f"0{bits_per_value}b")
        bits.extend(int(bit) for bit in binary)

    return bits


# ------------------------------------------------------------
# 7. Plot everything together
# ------------------------------------------------------------

def plot_stuff(
    values,
    title="Generated sequence",
    possible_values=None,
    bits_per_value=None,
    max_lag=50
):
    """Display all the main visual randomness plots.

    Args:
        values: Generated sequence of integers or binary symbols.
        title: Name of the sequence.
        possible_values: Possible values for the frequency plot.
        bits_per_value: If supplied, convert integer outputs to this
            many bits each for the bigram, autocorrelation, and
            run-length plots.
        max_lag: Maximum autocorrelation lag.
    """
    values = list(values)

    if not values:
        print("Cannot analyze an empty sequence.")
        return

    # Always plot the original numerical sequence and its frequencies.
    print("1. Sequence plot")
    plot_sequence(values, title)

    print("2. Frequency plot")
    plot_frequencies(
        values,
        possible_values=possible_values,
        title=f"{title}: frequency distribution"
    )

    # Choose the representation for bit-level analysis.
    if bits_per_value is not None:
        analysis_values = integers_to_bits(values, bits_per_value)
        analysis_values = [str(bit) for bit in analysis_values]
        analysis_label = "Bit-level"
    elif all(value in (0, 1, "0", "1") for value in values):
        analysis_values = [str(value) for value in values]
        analysis_label = "Bit-level"
    else:
        analysis_values = values
        analysis_label = "Symbol-level"

    print("3. Bigram heatmap")
    plot_bigram_heatmap(
        analysis_values,
        title=f"{title}: {analysis_label} bigrams"
    )

    print("4. Autocorrelation plot")
    # Convert binary symbols to numbers for autocorrelation.
    numeric_values = [
        int(value) if value in ("0", "1") else value
        for value in analysis_values
    ]
    plot_autocorrelation(
        numeric_values,
        max_lag=max_lag,
        title=f"{title}: autocorrelation"
    )

    print("5. Run-length distribution")
    plot_run_lengths(
        analysis_values,
        title=f"{title}: run-length distribution"
    )

    print("Finished plotting!")

