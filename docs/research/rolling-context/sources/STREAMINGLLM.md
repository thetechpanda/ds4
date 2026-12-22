# StreamingLLM

Research notes on *Efficient Streaming Language Models with Attention Sinks* by Guangxuan Xiao, Yuandong Tian, Beidi Chen, Song Han, and Mike Lewis. The source is arXiv:2309.17453v4, revised 7 April 2024, and the work appeared at ICLR 2024. [Version of record used here](https://arxiv.org/html/2309.17453v4) · [Conference entry](https://proceedings.iclr.cc/paper_files/paper/2024/hash/5e5fd18f863cbe6d8ae392a93fd271c9-Abstract-Conference.html) · [Author implementation](https://github.com/mit-han-lab/streaming-llm)

## Method

The authors compare a full cache, a recent-token cache, and a sliding window rebuilt from tokens. The cheap recent-token cache loses the initial keys once it fills. Several tested models assign those keys substantial softmax mass even when their text has little meaning. Keeping a small prefix of those keys and values alongside the recent tail stabilizes prediction. In the Llama-2-13B experiment, substituting initial newline tokens gave a similar result to preserving the original initial text. Four initial tokens were a good default across the tested models. That count is an experimental result. [§3.1 and Tables 1–2](https://arxiv.org/html/2309.17453v4#S3.SS1)

RoPE positions follow logical order **inside the retained window**. With stream indices `[0, 1, 2, 3, 6, 7, 8]` retained, their attention positions are `[0, 1, 2, 3, 4, 5, 6]` and the next token takes position `7`. The paper describes storing unrotated keys and assigning their rotary phases on read. The retained representations are reused through the slide. [§3.2](https://arxiv.org/html/2309.17453v4#S3.SS2)

## Evidence and scope

- Llama-2, MPT, Falcon, and Pythia maintained stable perplexity through streams of roughly four million tokens on concatenated PG19. The cache held only a local window. [§4.1](https://arxiv.org/html/2309.17453v4#S4.SS1)
- StreamEval measured repeated short-distance retrieval in a long stream. The separate distance sweep and long-range tasks show why the active cache span still matters to recall. [§4.3](https://arxiv.org/html/2309.17453v4#S4.SS3) · [Appendices C–D](https://arxiv.org/html/2309.17453v4#A3)
- The up-to-22.2× latency result compared Llama-2 on an A6000 with re-evaluating the window as it advanced. It uses that recomputation workload as its baseline. [§4.5](https://arxiv.org/html/2309.17453v4#S4.SS5)

## DS4 implications

Use recent-only and pinned-plus-recent as separate tests. Measure short-range quality and exact recall of an early payload separately. Swift selects a limited set of sparse blocks, so keeping initial blocks resident and guaranteeing their inclusion in the selected set are two separate operations. The paper's RoPE method motivates a window-relative experiment alongside the absolute-position control. Swift needs its own measurement because its sparse selector and Gated DeltaNet recurrence change which old information remains available. [Swift design paper](../QWEN.md)
