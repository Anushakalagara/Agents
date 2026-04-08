from langchain_groq import ChatGroq
import time

config = {"evaluation": {"min_length": 20}}

def _to_text(output):
    if isinstance(output, dict):
        return output.get("output_text") or output.get("text") or str(output)
    return str(output)

def check_quality(output, config):
    text = _to_text(output)
    if len(text.strip()) < config["evaluation"]["min_length"]:
        return "Too short"
    return "Good"

llm1 = ChatGroq(model="llama3-8b-8192")
llm2 = ChatGroq(model="mixtral-8x7b-32768")

def test_pipeline(pipeline, data):
    for item in data:
        start = time.time()
        if hasattr(pipeline, "invoke"):
            result = pipeline.invoke(item["text"])
        else:
            result = pipeline(item["text"])
        end = time.time()

        output_text = _to_text(result)
        print("Input:", item["text"])
        print("Output:", output_text)
        print("Quality:", check_quality(output_text, config))
        print("Time:", end - start)
        print("------")

if __name__ == "__main__":
    test_pipeline(llm1, [{"text": "Write a short summary of why tests are important."}])



    