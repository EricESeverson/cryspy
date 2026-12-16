"""The README's examples are doctests: every >>> line in a ```python block
must give exactly what the README shows, so the front page never goes stale."""
import doctest
import os
import re

README = os.path.join(os.path.dirname(__file__), "..", "README.md")


def test_readme_examples():
    with open(README) as f:
        blocks = re.findall(r"```python\n(.*?)```", f.read(), re.S)
    assert blocks, "no ```pycon examples found in README.md"
    # The blocks run in order and share names, like one session at the prompt.
    parser = doctest.DocTestParser()
    test = parser.get_doctest("\n".join(blocks), {}, "README.md", README, 0)
    runner = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS)
    runner.run(test)
    assert runner.failures == 0
