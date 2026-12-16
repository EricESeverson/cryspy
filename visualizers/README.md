# Visualizers

Interactive pages for this project (Bitcoin, digital signatures and
zero-knowledge proofs). Each `<name>.html` is one self-contained page (CSS and JS inlined), built from
[crischai1/cryptography-widgets](https://github.com/crischai1/cryptography-widgets)
(`site/<name>/`, commit `fc5b1da`), where they are live at
[crypto.labs.crischai.com](https://crypto.labs.crischai.com/). Open the
file in a browser to run it; no build step and no network needed.

| Page | Live | What it shows |
|---|---|---|
| [sha256.html](sha256.html) | [/sha256/](https://crypto.labs.crischai.com/sha256/) | SHA-256 on one animated timeline: padding into 512-bit blocks, the message schedule W0 to W63, the 64 rounds, and the digest |
| [zk-coloring.html](zk-coloring.html) | [/zk-coloring/](https://crypto.labs.crischai.com/zk-coloring/) | The GMW zero-knowledge proof that a graph is 3-colorable, with SHA-256 commitments and a cheating prover |
| [zk-sudoku.html](zk-sudoku.html) | [/zk-sudoku/](https://crypto.labs.crischai.com/zk-sudoku/) | The commitment-based zero-knowledge proof that a sudoku has a solution (Gradwohl, Naor, Pinkas and Rothblum, 2007) |

The changes from the originals: each page's `style.css` and scripts are
inlined into one `.html` file, and its "All widgets" link
points at crypto.labs.crischai.com instead of `../`.
