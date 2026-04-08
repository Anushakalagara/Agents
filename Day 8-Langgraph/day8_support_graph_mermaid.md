```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	input_node(input_node)
	classify_intent(classify_intent)
	billing_handler(billing_handler)
	technical_handler(technical_handler)
	general_handler(general_handler)
	response_node(response_node)
	__end__([<p>__end__</p>]):::last
	__start__ --> input_node;
	billing_handler --> response_node;
	classify_intent -. &nbsp;billing&nbsp; .-> billing_handler;
	classify_intent -. &nbsp;general&nbsp; .-> general_handler;
	classify_intent -. &nbsp;technical&nbsp; .-> technical_handler;
	general_handler --> response_node;
	input_node --> classify_intent;
	technical_handler --> response_node;
	response_node --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```