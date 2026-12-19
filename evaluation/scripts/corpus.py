"""Single source of truth for the synthetic benchmark corpus and its questions.

The corpus ("Field Notes on Retrieval-Augmented Generation") is original text written for
this project so that every question has a known, checkable answer on a known page.
It is a SMOKE-TEST benchmark: its wording overlaps with the questions, so scores on it
say the pipeline works end to end, not how it performs on real documents. Add your own
PDFs and questions (see evaluation/dataset/README.md) for a meaningful evaluation.
"""

TITLE = "Field Notes on Retrieval-Augmented Generation"
SOURCE = "rag_field_notes.pdf"

# Each page: (heading, [paragraphs])
PAGES = [
    ("1. Chunking", [
        "Retrieval-augmented generation, usually shortened to RAG, answers a question by first retrieving "
        "passages from a document collection and then asking a language model to write the answer from those "
        "passages only. The approach reduces invented facts because the model is told to rely on the supplied "
        "context instead of its memory.",
        "A document is split into chunks before it is indexed. The Northfield team found that chunks of 500 "
        "characters kept answers precise but often cut explanations in half, while chunks of 1500 characters "
        "carried too much unrelated text. They settled on 800 characters with an overlap of 120 characters.",
        "Overlap repeats the end of one chunk at the start of the next chunk. Its purpose is to keep a "
        "sentence that falls on a boundary readable in at least one chunk.",
    ]),
    ("2. Embeddings and vector search", [
        "An embedding model turns text into a list of numbers called a vector. Passages that mean similar "
        "things end up close together in vector space. The Northfield index used a model that produces "
        "384-dimensional vectors and stores them in ChromaDB, an open-source vector database that can "
        "persist to disk.",
        "Similarity between a question vector and a chunk vector is measured with cosine similarity, which "
        "compares the angle between two vectors and ignores their length. A score near 1.0 means the vectors "
        "point in almost the same direction.",
        "Maximal marginal relevance, abbreviated MMR, reorders results so that they are both relevant and "
        "different from one another. It is useful when the top results are near duplicates, because it "
        "trades a little relevance for variety.",
    ]),
    ("3. Keyword search and hybrid retrieval", [
        "BM25 is a keyword ranking function. It scores a chunk higher when it contains rare query words many "
        "times, and it reduces the score of very long chunks. Two parameters control it: k1, which limits how "
        "much repeated words help, and b, which controls length normalisation. The common defaults are k1 of "
        "1.5 and b of 0.75.",
        "Keyword search finds exact terms such as product codes, acronyms and error numbers, which embeddings "
        "can blur. Vector search finds paraphrases that share no words with the question. Hybrid retrieval "
        "runs both searches and merges the two ranked lists.",
        "Reciprocal rank fusion, called RRF, merges ranked lists without comparing raw scores. Each chunk "
        "receives 1 divided by the sum of a constant and its rank in each list, and the scores are added. "
        "The constant is usually 60. A chunk that appears near the top of both lists wins.",
    ]),
    ("4. Reranking", [
        "A cross-encoder reranker reads the question and one candidate passage together and outputs a single "
        "relevance score. Because it reads both texts at once it is more accurate than comparing two separate "
        "embeddings, but it is slower, so it is applied only to a short list.",
        "The Northfield pipeline retrieves 20 candidates with hybrid search, reranks them with a "
        "cross-encoder, and passes the best 4 passages to the language model. Reranking added about 60 "
        "milliseconds per question on a laptop CPU.",
        "Teams should always measure whether reranking helps on their own documents. On a small test set a "
        "change of one question moves the hit rate by several percentage points, so small differences should "
        "be treated as noise.",
    ]),
    ("5. Generation and citations", [
        "The prompt that reaches the language model lists each retrieved passage with a number, the file name "
        "and the page. The model is told to cite the number after every claim, for example [2], and to answer "
        "with the exact sentence I could not find the answer in the document when the context does not "
        "contain the answer.",
        "Page-number citations let a reader open the PDF at the cited page and check the claim. A citation is "
        "only trustworthy if the cited number refers to a passage that was actually retrieved, so the "
        "application discards citation numbers that do not match any retrieved passage.",
        "Temperature controls randomness in generation. Question answering over documents normally uses a "
        "temperature of 0 so that the same question gives the same answer.",
    ]),
    ("6. Evaluation", [
        "Retrieval hit rate is the share of test questions for which at least one retrieved passage comes "
        "from the page that contains the answer. Hit rate at 4 counts a question as a hit if the right page "
        "appears among the top 4 passages.",
        "Mean reciprocal rank, MRR, rewards putting the right passage first. If the right passage is first "
        "the question scores 1, if second it scores 0.5, and if third it scores one third. The average over "
        "all questions is the MRR.",
        "Faithfulness measures whether every statement in an answer is supported by the retrieved context. "
        "Answer relevancy measures whether the answer addresses the question that was asked. Context "
        "precision measures whether the useful passages are ranked above the useless ones, and context "
        "recall measures whether the retrieved passages contain everything needed for the reference answer. "
        "The RAGAS library computes these four measures with a judge model.",
        "A good benchmark includes questions that the documents cannot answer. For those questions the "
        "correct behaviour is to refuse, and the share of correct refusals is called refusal accuracy.",
    ]),
]

# (id, type, question, reference_answer, page, exact sentence/phrase from that page)
ANSWERABLE = [
    ("q01", "explain", "How does retrieval-augmented generation reduce invented facts?",
     "The model is told to rely on the retrieved context instead of its memory.", 1,
     "The approach reduces invented facts because the model is told to rely on the supplied context instead of its memory."),
    ("q02", "factual", "Which chunk size and overlap did the Northfield team settle on?",
     "800 characters with an overlap of 120 characters.", 1,
     "They settled on 800 characters with an overlap of 120 characters."),
    ("q03", "explain", "Why were chunks of 1500 characters a problem?",
     "They carried too much unrelated text.", 1,
     "chunks of 1500 characters carried too much unrelated text"),
    ("q04", "explain", "What is the purpose of overlap between neighbouring chunks?",
     "It keeps a sentence that falls on a boundary readable in at least one chunk.", 1,
     "Its purpose is to keep a sentence that falls on a boundary readable in at least one chunk."),
    ("q05", "factual", "How many dimensions do the vectors in the Northfield index have?",
     "384 dimensions.", 2,
     "a model that produces 384-dimensional vectors"),
    ("q06", "factual", "Which database stores the Northfield vectors?",
     "ChromaDB.", 2,
     "stores them in ChromaDB, an open-source vector database that can persist to disk"),
    ("q07", "explain", "What does cosine similarity compare?",
     "The angle between two vectors, ignoring their length.", 2,
     "compares the angle between two vectors and ignores their length"),
    ("q08", "explain", "When is maximal marginal relevance useful?",
     "When the top results are near duplicates.", 2,
     "It is useful when the top results are near duplicates"),
    ("q09", "factual", "What default values are commonly used for the two BM25 parameters?",
     "k1 is 1.5 and b is 0.75.", 3,
     "The common defaults are k1 of 1.5 and b of 0.75."),
    ("q10", "factual", "What does the b parameter in BM25 control?",
     "Length normalisation.", 3,
     "b, which controls length normalisation"),
    ("q11", "factual", "Which kinds of terms does keyword search handle better than embeddings?",
     "Exact terms such as product codes, acronyms and error numbers.", 3,
     "Keyword search finds exact terms such as product codes, acronyms and error numbers"),
    ("q12", "factual", "What constant is usually used in reciprocal rank fusion?",
     "60.", 3,
     "The constant is usually 60."),
    ("q13", "explain", "Which chunk wins under reciprocal rank fusion?",
     "A chunk that appears near the top of both lists.", 3,
     "A chunk that appears near the top of both lists wins."),
    ("q14", "explain", "Why is a cross-encoder applied only to a short list of candidates?",
     "Because it is slower than comparing embeddings.", 4,
     "but it is slower, so it is applied only to a short list"),
    ("q15", "factual", "How many candidates does the Northfield pipeline rerank, and how many passages reach the language model?",
     "It reranks 20 candidates and passes the best 4 passages.", 4,
     "retrieves 20 candidates with hybrid search, reranks them with a cross-encoder, and passes the best 4 passages"),
    ("q16", "factual", "How much time did reranking add per question on a laptop CPU?",
     "About 60 milliseconds.", 4,
     "Reranking added about 60 milliseconds per question on a laptop CPU."),
    ("q17", "factual", "What exact sentence should the model give when the context lacks the answer?",
     "I could not find the answer in the document.", 5,
     "the exact sentence I could not find the answer in the document"),
    ("q18", "explain", "What happens to citation numbers that match no retrieved passage?",
     "The application discards them.", 5,
     "the application discards citation numbers that do not match any retrieved passage"),
    ("q19", "factual", "What temperature is normally used for question answering over documents?",
     "A temperature of 0.", 5,
     "normally uses a temperature of 0"),
    ("q20", "explain", "How is hit rate at 4 defined?",
     "A question is a hit if the right page appears among the top 4 passages.", 6,
     "Hit rate at 4 counts a question as a hit if the right page appears among the top 4 passages."),
    ("q21", "factual", "What score does a question receive in MRR if the right passage is ranked third?",
     "One third.", 6,
     "if third it scores one third"),
    ("q22", "explain", "What does context recall measure?",
     "Whether the retrieved passages contain everything needed for the reference answer.", 6,
     "context recall measures whether the retrieved passages contain everything needed for the reference answer"),
    ("q23", "explain", "What is refusal accuracy?",
     "The share of correct refusals on questions the documents cannot answer.", 6,
     "the share of correct refusals is called refusal accuracy"),
]

UNANSWERABLE = [
    ("q24", "What is the capital city of Australia?"),
    ("q25", "Which GPU was used to train the Northfield embedding model?"),
    ("q26", "How many users does the Northfield system serve per day?"),
    ("q27", "What does the Gemini API cost per million tokens?"),
    ("q28", "Who founded the company that created ChromaDB?"),
]
NO_ANSWER = "I could not find the answer in the document."
