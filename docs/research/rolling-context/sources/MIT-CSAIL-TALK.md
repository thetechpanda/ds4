# MIT CSAIL talk on StreamingLLM and DuoAttention

Research notes on Guangxuan Xiao's Scale ML seminar, held 20 November 2024. The source is the public event abstract and its supplementary links. [MIT CSAIL event](https://www.csail.mit.edu/event/scale-ml-guangxuan-xiao-streamingllm-and-duoattention-efficient-and-effective-long-sequence)

The talk connects two serving workloads to different cache policies. A conversation with locally relevant turns benefits from a rolling cache and stable initial attention anchors. A document query that depends on details far back in the input needs a route to those older keys. DuoAttention preserves that route through retrieval groups while shrinking the histories of the remaining groups. [Event abstract](https://www.csail.mit.edu/event/scale-ml-guangxuan-xiao-streamingllm-and-duoattention-efficient-and-effective-long-sequence)

For DS4, this distinction suggests two measurements on the same stream. First, check that a live slot accepts a new turn and rolls its cache without replaying old tokens. Second, ask for a value in an old tool result after repeated rollovers. The paper results and their baselines are recorded in the corresponding notes. [StreamingLLM](STREAMINGLLM.md) · [DuoAttention](DUOATTENTION.md)
