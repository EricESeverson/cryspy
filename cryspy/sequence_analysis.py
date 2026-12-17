import importlib
import math
from collections import Counter


class _LoadWhenUsed:
    """Stands in for a module and imports it the first time it is used.

    numpy and matplotlib are only needed for the plots, so the counting
    functions (entropy, find_period, bigrams, runs) work without them.
    """

    def __init__(self, name):
        self._name = name

    def __getattr__(self, attr):
        return getattr(importlib.import_module(self._name), attr)


np = _LoadWhenUsed("numpy")
plt = _LoadWhenUsed("matplotlib.pyplot")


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


def find_period(values: list[int]) -> tuple[int, int] | None:
    """Find where a sequence starts repeating, and its period.

    Returns (start, period): from index ``start`` on, ``values[i] ==
    values[i + period]`` all the way to the end, and at least one full
    period is seen repeated after ``start`` (so the list needs at least
    start + 2 * period values). Among all such answers it returns the one
    with the earliest start, and then the smallest period. A sequence can
    have a tail before its cycle (start > 0), like the rho shape in
    Pollard's rho.

    Note: this looks only at the outputs. Two equal outputs do not always
    mean the generator's hidden state repeated, so a long enough list is
    needed to trust the answer.

    Args:
        values: The sequence to examine.

    Returns:
        (start, period), or None if no period is seen.
    """
    values = list(values)
    
    length = len(values)
    best = None
    for period in range(1, length // 2 + 1):
        # Walk back from the end while the sequence matches itself
        # shifted by period.
        start = length - period
        while start > 0 and values[start - 1] == values[start - 1 + period]:
            start -= 1
        if length - start >= 2 * period:
            if best is None or start < best[0]:
                best = (start, period)
            if start == 0:
                break
    return best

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

    if max_lag < 0:
        raise ValueError("max_lag must be nonnegative.")
        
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



def plot_consecutive_outputs(values, title="Consecutive outputs"):
    """Plot each output against the next output.

    Args:
        values: Iterable of numerical outputs.
        title: Plot title.
    """
    values = list(values)

    if len(values) < 2:
        raise ValueError("Need at least two values to make this plot.")

    x = values[:-1]
    y = values[1:]

    plt.figure(figsize=(7, 6))
    plt.scatter(x, y, s=8)
    plt.xlabel("Output x[n]")
    plt.ylabel("Output x[n+1]")
    plt.title(title)
    plt.grid(True, alpha=0.3)
    plt.show()


def plot_3d_outputs(values, title="Three consecutive outputs"):
    """Plot triples of consecutive outputs in three dimensions.

    Args:
        values: Iterable of numerical outputs.
        title: Plot title.
    """
    values = list(values)

    if len(values) < 3:
        raise ValueError("Need at least three values to make this plot.")

    x = values[:-2]
    y = values[1:-1]
    z = values[2:]

    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")

    ax.scatter(x, y, z, s=8)

    ax.set_xlabel("Output x[n]")
    ax.set_ylabel("Output x[n+1]")
    ax.set_zlabel("Output x[n+2]")
    ax.set_title(title)

    plt.show()


def plot_bit_raster(
    values,
    bits_per_value=None,
    row_width=100,
    title="Bit raster plot",
    max_rows=50
):
    """Display a binary sequence as a compact black-and-white raster.

    Args:
        values: Binary symbols, or integers if bits_per_value is specified.
        bits_per_value: Number of bits used to encode each integer.
        row_width: Number of bits displayed per row.
        title: Plot title.
        max_rows: Maximum number of rows displayed.
    """
    values = list(values)

    if row_width <= 0 or max_rows <= 0:
        raise ValueError("row_width and max_rows must be positive.")

    if bits_per_value is not None:
        bits = integers_to_bits(values, bits_per_value)
    else:
        if any(value not in (0, 1, "0", "1") for value in values):
            raise ValueError("Values must be binary.")
        bits = [int(value) for value in values]

    if not bits:
        raise ValueError("Need at least one bit.")

    # Only display enough bits to fill max_rows.
    max_bits = row_width * max_rows
    bits = bits[:max_bits]

    # Pad the final row.
    padding = (-len(bits)) % row_width
    bits.extend([0] * padding)

    image = np.array(bits).reshape(-1, row_width)

    plt.figure(figsize=(10, 4))
    plt.imshow(
        image,
        cmap="gray_r",
        aspect="auto",
        interpolation="nearest"
    )
    plt.xlabel("Bit position within row")
    plt.ylabel("Row")
    plt.title(title)
    plt.tight_layout()
    plt.show()



def plot_everything(
    values,
    title="Generated sequence",
    possible_values=None,
    bits_per_value=None,
    max_lag=50,
    row_width=100
):
    """Display the main statistical analyses and visualizations.

    Args:
        values: Generated sequence of integers or binary symbols.
        title: Name of the sequence.
        possible_values: Possible values for the frequency plot.
        bits_per_value: If supplied, convert integer outputs to this
            many bits each for bit-level analysis.
        max_lag: Maximum autocorrelation lag.
        row_width: Number of bits per row in the bit raster plot.
    """
    values = list(values)

    if not values:
        print("Cannot analyze an empty sequence.")
        return

    # 1. Original sequence
    print("1. Sequence plot")
    plot_sequence(values, title)

    # 2. Frequency distribution
    print("2. Frequency plot")
    plot_frequencies(
        values,
        possible_values=possible_values,
        title=f"{title}: frequency distribution"
    )

    # 3. Shannon entropy
    entropy = shannon_entropy(values)
    print(f"3. Shannon entropy: {entropy:.4f} bits per symbol")

    # Determine whether to analyze the sequence as bits or symbols.
    if bits_per_value is not None:
        analysis_values = integers_to_bits(values, bits_per_value)
        analysis_values = [str(bit) for bit in analysis_values]
        analysis_label = "Bit-level"
        is_bit_sequence = True

    elif all(value in (0, 1, "0", "1") for value in values):
        analysis_values = [str(value) for value in values]
        analysis_label = "Bit-level"
        is_bit_sequence = True

    else:
        analysis_values = values
        analysis_label = "Symbol-level"
        is_bit_sequence = False

    # Print entropy per bit when analyzing a bit sequence.
    if is_bit_sequence:
        bit_entropy = shannon_entropy(analysis_values)
        print(
            f"Bit entropy: {bit_entropy:.4f} bits per bit"
        )

    # 4. Bigram heatmap
    print("4. Bigram heatmap")
    plot_bigram_heatmap(
        analysis_values,
        title=f"{title}: {analysis_label} bigrams"
    )

    # 5. Autocorrelation
    print("5. Autocorrelation plot")
    numeric_values = [
        int(value) if value in ("0", "1") else value
        for value in analysis_values
    ]
    plot_autocorrelation(
        numeric_values,
        max_lag=max_lag,
        title=f"{title}: autocorrelation"
    )

    # 6. Run-length distribution
    print("6. Run-length distribution")
    plot_run_lengths(
        analysis_values,
        title=f"{title}: run-length distribution"
    )

    # 7. Consecutive-output scatter plot
    print("7. Consecutive-output scatter plot")
    plot_consecutive_outputs(
        values,
        title=f"{title}: consecutive outputs"
    )

    # 8. Three-dimensional output plot
    print("8. Three-dimensional output plot")
    plot_3d_outputs(
        values,
        title=f"{title}: 3D outputs"
    )

    # 9. Bit raster plot (only when we have a bit sequence)
    if is_bit_sequence:
        print("9. Bit raster plot")
        plot_bit_raster(
            analysis_values,
            row_width=row_width,
            title=f"{title}: bit raster"
        )
    else:
        print("9. Bit raster plot skipped (no bit representation supplied).")

    print("\nFinished analyzing and plotting!")


