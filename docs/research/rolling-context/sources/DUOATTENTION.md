# DuoAttention

Research notes on *DuoAttention: Efficient Long-Context LLM Inference with Retrieval and Streaming Heads* by Guangxuan Xiao, Jiaming Tang, Jingwei Zuo, Junxian Guo, Shang Yang, Haotian Tang, Yao Fu, and Song Han. The technical reference is arXiv:2410.10819v1, posted 14 October 2024, with an ICLR 2025 conference record. [arXiv paper](https://arxiv.org/html/2410.10819v1) · [Conference entry](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5c1ddd2e59df46fd2aa85c833b1b36ed-Abstract-Conference.html) · [Author implementation](https://github.com/mit-han-lab/duo-attention)

## Method

Retrieval groups keep the keys and values of earlier tokens available to attention. Streaming groups keep the initial sink tokens and the recent tail. For grouped-query attention, the learned decision applies to an entire group sharing a KV head. Changing the attention pattern of just one query head can leave memory usage unchanged when another query in its group still needs the full cache. [§2.2](https://arxiv.org/html/2410.10819v1#S2.SS2)

The authors insert synthetic passkeys at different depths in long contexts. They freeze the model and tune one mixing coefficient per KV head, using hidden-state error on answer tokens and a sparsity penalty. At deployment they threshold the coefficients, group channels by policy, and allocate a full cache and a bounded cache per layer as needed. Their procedure tests sensitivity to dropping old keys rather than scoring heads by their average attention map alone. [§§2.2–2.3](https://arxiv.org/html/2410.10819v1#S2)

## Evidence and scope

- The primary long-range experiment compares Llama-2-7B-32K and Llama-3-8B with a long-context extension. The comparison holds cache budgets approximately equal and measures exact retrieval across insertion depths alongside LongBench tasks. The configured retrieval shares were 25% and 50%, respectively. [§3.2](https://arxiv.org/html/2410.10819v1#S3.SS2)
- The abstract reports maximum memory reductions of 2.55× for MHA and 1.67× for GQA and decode speedups of 2.18× and 1.50×. The 3.33-million-token Llama-3 result additionally uses quantization on a single A100. These are paper-reported configurations. [Conference abstract](https://proceedings.iclr.cc/paper_files/paper/2025/hash/5c1ddd2e59df46fd2aa85c833b1b36ed-Abstract-Conference.html)
- Retrieval cache memory still grows with the number of retained tokens. A bounded server must choose a retrieval horizon or store some of that state outside its resident allocation. This follows from the two-cache design. [§2.3](https://arxiv.org/html/2410.10819v1#S2.SS3)

## DS4 implications

Calibrate against Swift's unmodified **all-history sparse** path, including its learned selector. A dense reference would test a different model execution path. Keep the chosen groups, placement, indexer budget, and far-recall results attributable to the exact model and quantization. The paper's published head assignments and throughput results are for other models. [Swift design paper](../QWEN.md)
