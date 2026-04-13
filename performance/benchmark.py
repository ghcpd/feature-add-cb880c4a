"""Simple benchmark for marshmallow serialization of a moderately complex object.

Uses the `timeit` module to benchmark serializing and deserializing objects
through marshmallow, with support for multiple benchmark modes and statistical
reporting.
"""

# ruff: noqa: A002, T201
import argparse
import cProfile
import datetime
import gc
import math
import timeit

from marshmallow import EXCLUDE, Schema, ValidationError, fields, post_dump


# Custom validator
def must_not_be_blank(data):
    if not data:
        raise ValidationError("Data not provided.")


class AuthorSchema(Schema):
    id = fields.Int(dump_only=True)
    first = fields.Str()
    last = fields.Str()
    book_count = fields.Float()
    age = fields.Float()
    address = fields.Str()
    full_name = fields.Method("get_full_name")

    def get_full_name(self, author):
        return f"{author.last}, {author.first}"


class QuoteSchema(Schema):
    id = fields.Int(dump_only=True)
    author = fields.Nested(AuthorSchema, validate=must_not_be_blank)
    content = fields.Str(required=True, validate=must_not_be_blank)
    posted_at = fields.DateTime(dump_only=True)
    book_name = fields.Str()
    page_number = fields.Float()
    line_number = fields.Float()
    col_number = fields.Float()

    @post_dump
    def add_full_name(self, data, **kwargs):
        data["author_full"] = "{}, {}".format(
            data["author"]["last"], data["author"]["first"]
        )
        return data


class CompactQuoteSchema(QuoteSchema):
    """Quote schema with compact serialization (None values stripped)."""

    class Meta:
        compact = True


class Author:
    def __init__(self, id, first, last, book_count, age, address):
        self.id = id
        self.first = first
        self.last = last
        self.book_count = book_count
        self.age = age
        self.address = address


class Quote:
    def __init__(
        self,
        id,
        author,
        content,
        posted_at,
        book_name,
        page_number,
        line_number,
        col_number,
    ):
        self.id = id
        self.author = author
        self.content = content
        self.posted_at = posted_at
        self.book_name = book_name
        self.page_number = page_number
        self.line_number = line_number
        self.col_number = col_number


def compute_stats(times):
    """Compute statistical summary of benchmark timings.

    :param times: List of timing measurements.
    :return: Dictionary with min, max, mean, median, and stddev.
    """
    n = len(times)
    if n == 0:
        return {"min": 0, "max": 0, "mean": 0, "median": 0, "stddev": 0}

    sorted_times = sorted(times)
    mean = sum(sorted_times) / n
    if n % 2 == 0:
        median = (sorted_times[n // 2 - 1] + sorted_times[n // 2]) / 2
    else:
        median = sorted_times[n // 2]
    variance = sum((t - mean) ** 2 for t in sorted_times) / n
    stddev = math.sqrt(variance)
    return {
        "min": sorted_times[0],
        "max": sorted_times[-1],
        "mean": mean,
        "median": median,
        "stddev": stddev,
    }


def _make_sample_dicts(quotes_schema, quotes):
    """Generate sample dict data for load benchmarking by dumping objects."""
    return quotes_schema.dump(quotes)


def run_timeit(quotes, iterations, repeat, *, profile=False, compact=False):
    """Benchmark dump (serialization) performance.

    :param quotes: List of Quote objects to serialize.
    :param iterations: Number of iterations per timing run.
    :param repeat: Number of timing runs.
    :param profile: Whether to enable cProfile.
    :param compact: If True, use compact schema that strips None values.
    :return: Best time in microseconds per object dump.
    """
    schema_cls = CompactQuoteSchema if compact else QuoteSchema
    quotes_schema = schema_cls(many=True)
    if profile:
        profile = cProfile.Profile()
        profile.enable()

    gc.collect()
    best = min(
        timeit.repeat(
            lambda: quotes_schema.dump(quotes),
            "gc.enable()",
            number=iterations,
            repeat=repeat,
        )
    )
    if profile:
        profile.disable()
        profile.dump_stats("marshmallow.pprof")

    return best * 1e6 / iterations / len(quotes)


def run_timeit_load(quotes, iterations, repeat, *, profile=False):
    """Benchmark load (deserialization) performance.

    :param quotes: List of Quote objects used to generate sample data.
    :param iterations: Number of iterations per timing run.
    :param repeat: Number of timing runs.
    :param profile: Whether to enable cProfile.
    :return: Best time in microseconds per object load.
    """
    quotes_schema = QuoteSchema(many=True)
    sample_data = _make_sample_dicts(quotes_schema, quotes)

    # Use a permissive schema for loading that ignores dump-only and extra keys
    load_schema = QuoteSchema(many=True, unknown=EXCLUDE)

    if profile:
        profile = cProfile.Profile()
        profile.enable()

    gc.collect()
    best = min(
        timeit.repeat(
            lambda: load_schema.load(sample_data),
            "gc.enable()",
            number=iterations,
            repeat=repeat,
        )
    )
    if profile:
        profile.disable()
        profile.dump_stats("marshmallow_load.pprof")

    return best * 1e6 / iterations / len(quotes)


def run_timeit_with_stats(quotes, iterations, repeat, *, mode="dump"):
    """Run benchmark and return detailed timing statistics.

    :param quotes: List of Quote objects.
    :param iterations: Number of iterations per timing run.
    :param repeat: Number of timing runs.
    :param mode: "dump" for serialization, "load" for deserialization.
    :return: Dictionary with statistical summary of timings.
    """
    quotes_schema = QuoteSchema(many=True)

    if mode == "load":
        sample_data = _make_sample_dicts(quotes_schema, quotes)
        load_schema = QuoteSchema(many=True, unknown=EXCLUDE)
        benchmark_fn = lambda: load_schema.load(sample_data)
    else:
        benchmark_fn = lambda: quotes_schema.dump(quotes)

    gc.collect()
    raw_times = timeit.repeat(
        benchmark_fn,
        "gc.enable()",
        number=iterations,
        repeat=repeat,
    )
    # Convert to microseconds per object
    per_object_times = [t * 1e6 / iterations / len(quotes) for t in raw_times]
    return compute_stats(per_object_times)


def main():
    parser = argparse.ArgumentParser(description="Runs a benchmark of Marshmallow.")
    parser.add_argument(
        "--iterations",
        type=int,
        default=1000,
        help="Number of iterations to run per test.",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=5,
        help="Number of times to repeat the performance test.  The minimum will "
        "be used.",
    )
    parser.add_argument(
        "--object-count", type=int, default=20, help="Number of objects to dump."
    )
    parser.add_argument(
        "--profile",
        action="store_true",
        help="Whether or not to profile marshmallow while running the benchmark.",
    )
    parser.add_argument(
        "--mode",
        choices=["dump", "load", "both"],
        default="dump",
        help="Benchmark mode: 'dump' for serialization, 'load' for deserialization, "
        "'both' for running both benchmarks.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Display detailed statistics (mean, median, stddev) instead of "
        "just the best time.",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Use compact serialization mode that strips None values from dump "
        "output. Useful for comparing payload sizes and serialization speed.",
    )
    args = parser.parse_args()

    quotes = [
        Quote(
            i,
            Author(i, "Foo", "Bar", 42, 66, "123 Fake St"),
            "Hello World",
            datetime.datetime(2019, 7, 4, tzinfo=datetime.timezone.utc),
            "The World",
            34,
            3,
            70,
        )
        for i in range(args.object_count)
    ]

    modes = [args.mode] if args.mode != "both" else ["dump", "load"]

    for mode in modes:
        label = "Dump" if mode == "dump" else "Load"
        if args.compact and mode == "dump":
            label = "Compact Dump"
        if args.stats:
            stats = run_timeit_with_stats(
                quotes, args.iterations, args.repeat, mode=mode
            )
            print(f"{label} Benchmark Statistics:")
            print(f"  Min:    {stats['min']:.2f} usec/object")
            print(f"  Max:    {stats['max']:.2f} usec/object")
            print(f"  Mean:   {stats['mean']:.2f} usec/object")
            print(f"  Median: {stats['median']:.2f} usec/object")
            print(f"  Stddev: {stats['stddev']:.2f} usec/object")
        else:
            if mode == "dump":
                result = run_timeit(
                    quotes, args.iterations, args.repeat,
                    profile=args.profile, compact=args.compact,
                )
            else:
                result = run_timeit_load(
                    quotes, args.iterations, args.repeat, profile=args.profile
                )
            print(f"{label} Benchmark Result: {result:.2f} usec/{mode}")


if __name__ == "__main__":
    main()
