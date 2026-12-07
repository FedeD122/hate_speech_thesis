## Why Is It Hateful? From Definitions to Textual Highlights of Hate Speech Components


The thesis has two parts:
 
1. **Annotation.** Instruction-tuned LLMs are prompted to extract the spans of text that express each semantic component of the Learning From The Worst (LFTW) hate speech definition. Their highlights are compared with those of four human annotators on a gold set of 100 sentences. The best model (Mistral-7B-Instruct-v0.3) is used to build a silver dataset of 22,157 hateful sentences with the highlights of four target components (Ethnicity, Gender, Religion, Sexual Orientation).
2. **Selective rationalization.** One Folded Rationalization model per target is trained using only the sentence labels, with standard and conditional sparsity. The highlights are used only to evaluate the selected words.
