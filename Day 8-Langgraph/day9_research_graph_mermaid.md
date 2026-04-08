```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	input_node(input_node)
	intent_classifier(intent_classifier)
	web_search(web_search)
	rag_search(rag_search)
	synthesizer(synthesizer)
	persist_state(persist_state)
	__end__([<p>__end__</p>]):::last
	__start__ --> input_node;
	input_node --> intent_classifier;
	intent_classifier -. &nbsp;rag&nbsp; .-> rag_search;
	intent_classifier -. &nbsp;hybrid&nbsp; .-> web_search;
	rag_search -.-> synthesizer;
	rag_search -. &nbsp;web_after_rag&nbsp; .-> web_search;
	synthesizer --> persist_state;
	web_search -. &nbsp;rag_after_web&nbsp; .-> rag_search;
	web_search -.-> synthesizer;
	persist_state --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```