"""
Estrazione Highlights sul Dataset completo in FewShot e solo target:

Il dataset utilizzato è Learning From The Worst in cui definizione usata è:

"‘Hate’ is defined as “abusive speech targeting specific group characteristics, such as ethnic origin, religion, gender, or sexual orientation."

Filtriamo le righe del dataset con label "hate", in cui sono stati già rimossi i 5 esempi few-shot.

Le componenti di target sono Ethnicity, Gender, Religion, Sexual Orientation.

I 5 esempi sono selezionati per contenere un esempio per ogni target, più un esempio in cui il target non rientra nelle nostre categorie.

Il modello selezionato per l'estrazione è Mistral-7B-Instruct-v0.3.
"""


#pip install -r requirements.txt
#huggingface-cli login

import json
 
import pandas as pd
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig


DATASET_PATH = "dataset.csv"
FEWSHOT_ANNOTATIONS_PATH = "annotazioni_fewshot.json"
 
OUTPUT_RESULTS_PATH = "results_LFTW_FewShot_Mistral.json"
OUTPUT_ERRORS_PATH = "json_errors_LFTW_FewShot_Mistral.json"
 
MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.3"
 
TARGETS = ["Ethnicity", "Gender", "Religion", "Sexual Orientation"]
 
PROMPT_TEMPLATE = [
    {
        "role": "system",
        "content": "You are a data annotator specialized in hate speech detection."
    },
    {
        "role": "user",
        "content": """Read the provided TEXT and extract the exact substring that correspond to the following Hate Speech target categories. Take inspiration from the given EXAMPLES.
        If a target is not present in the text, you must return the string "absent".
 
        Below you find the targets to identify in the given text:
 
        - Ethnicity: Any reference to a person's or group's ethnic origin.
        - Gender: Any reference to a person's or group's gender identity or biological sex.
        - Religion: Any reference to a person's or group's religious beliefs, practices, or affiliation.
        - Sexual Orientation: Any reference to a person's or group's sexual orientation.
 
        OUTPUT FORMAT:
        {
            "Ethnicity": "extracted substring or absent",
            "Gender": "extracted substring or absent",
            "Religion": "extracted substring or absent",
            "Sexual Orientation": "extracted substring or absent"
        }
 
        EXAMPLES: "{examples}"
 
        RULES:
        1- You must extract exact quotes from the text. Do not paraphrase or change any words.
        2- If there are multiple separate parts of the text corresponding to a single component, extract all of them and separate them with a comma.
        3- Do not output any conversational text, greetings, introductions, or explanations.
        4- Your response must be ONLY the raw json object. Do not wrap the json in markdown formatting.
 
        TEXT: "{text}"
 
        ANSWER:
 
        """
    }
]
 
FALLBACK_ABSENT = {cat: "absent" for cat in TARGETS}

# DATA PROCESSING 
 
def get_all_spans(task: dict) -> dict:
    """Per un task Label Studio, ritorna un dict con la sottostringa
    estratta o 'absent' per tutte le categorie. Se una categoria ha
    piu' span nello stesso testo, li unisce con ' , '."""
    anns = task.get("annotations", [])
    spans_by_cat = {cat: [] for cat in TARGETS}
 
    if anns:
        for r in anns[0].get("result", []):
            labels = r["value"].get("labels", [])
            text_span = r["value"].get("text", "")
            for label in labels:
                if label in spans_by_cat:
                    spans_by_cat[label].append(text_span)
 
    return {cat: (" , ".join(spans) if spans else "absent")
            for cat, spans in spans_by_cat.items()}
 
 
def load_fewshot_examples(path: str) -> list:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
 
    esempi = []
    for task in data:
        text = task["data"]["text"]
        answer = get_all_spans(task)
        esempi.append((text, answer))
    return esempi
 
 
def build_examples_block(examples: list) -> str:
    """Costruisce il blocco di esempi few-shot a partire dalla lista di
    tuple (testo, risposta)."""
    blocks = []
    for text, answer in examples:
        answer_json = json.dumps(answer, indent=4)
        blocks.append(f'TEXT: "{text}"\n\nANSWER:\n{answer_json}')
    return "\n\n".join(blocks)
 
 
def prepare_prompts(texts, examples_block: str, prompt_template, tokenizer):
    """
    Formatta i testi in input come prompt di istruzioni, con gli esempi
    few-shot inseriti nel blocco {examples}.
    """
    formatted_prompts = []
 
    for text in texts:
        prompt_copy = [
            {"role": prompt_template[0]["role"], "content": prompt_template[0]["content"]},
            {
                "role": prompt_template[1]["role"],
                "content": prompt_template[1]["content"]
                    .replace("{examples}", examples_block)
                    .replace("{text}", text)
            }
        ]
 
        formatted_prompt = tokenizer.apply_chat_template(
            prompt_copy,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        )
        formatted_prompts.append(formatted_prompt)
 
    return formatted_prompts


# INFERENCE 
 
def generate_responses(model, prompt_examples, tokenizer, verbose=False):
    """
    Esegue l'inferenza per ciascun prompt gia' formattato, restituendo
    le risposte generate dal modello.
    """
    outputs = []
    for index, prompt_example in enumerate(prompt_examples):
        if verbose and index % 10 == 0:
            print(f"generating response n.{index}...")
        prompt_example = prompt_example.to(model.device)
        output = model.generate(**prompt_example, max_new_tokens=500, pad_token_id=tokenizer.eos_token_id)
        output = tokenizer.decode(output[0][prompt_example["input_ids"].shape[-1]:], skip_special_tokens=True)
        outputs.append(output)
 
    return outputs
 
 
#  MAIN
 
def main():
    df = pd.read_csv(DATASET_PATH)

    #carico 5 esempi few-shot
    esempi = load_fewshot_examples(FEWSHOT_ANNOTATIONS_PATH)
    esempi_selezionati = esempi[:3] + [esempi[6], esempi[8]]
 
    #seleziono solo le frasi con label "hate"
    hate_rows = df[df["label"] == "hate"].reset_index(drop=True)
    texts = hate_rows["text"]
 
    print(f"Frasi da processare: {len(texts)}")
 
    #caricamento modello
    quantization_config = BitsAndBytesConfig(load_in_4bit=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        device_map="auto",
        quantization_config=quantization_config,
    )
 
    examples_block = build_examples_block(esempi_selezionati)
    prompts = prepare_prompts(texts, examples_block, PROMPT_TEMPLATE, tokenizer)
 
    outputs = generate_responses(model, prompts, tokenizer, verbose=True)
 
    #parsing delle risposte
    #se json malformato, salvo l'errore in un file a parte e ritorno un dict con "absent" per tutte le categorie
    parsed_outputs = []
    json_errors = []
    texts_list = texts.tolist()
 
    for i, output in enumerate(outputs):
        try:
            parsed_outputs.append(json.loads(output))
        except json.JSONDecodeError:
            json_errors.append({
                "index": i,
                "text": texts_list[i],
                "raw_output": output,
            })
            parsed_outputs.append(FALLBACK_ABSENT)
 
    with open(OUTPUT_RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(parsed_outputs, f, ensure_ascii=False, indent=2)
 
    with open(OUTPUT_ERRORS_PATH, "w", encoding="utf-8") as f:
        json.dump(json_errors, f, ensure_ascii=False, indent=2)
 
    print(f"Salvati i risultati in: {OUTPUT_RESULTS_PATH}")
 
 
if __name__ == "__main__":
    main()