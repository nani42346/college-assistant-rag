import os
from pypdf import PdfReader

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
pdf = PdfReader(os.path.join(BASE_DIR, "College_Regulations_and_Student_Data.pdf"))

all_text = ""
for page in pdf.pages:
    text = page.extract_text() 

    if text:
        all_text += text + "\n"

print("PDF text extraction completed.")
print(all_text)

chunk_size = 500
chunk_overlap = 50

chunks = []

start = 0
while start < len(all_text):
    end = start + chunk_size
    chunk = all_text[start:end]
    chunks.append(chunk)
    start = end - chunk_overlap

print("\nTotal CHUNKS:", len(chunks))

for i, chunk in enumerate(chunks):
    print(f"\n---CHUNK {i + 1}---")
    print(chunk)


from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')

embeddings = model.encode(chunks)

print("\nEmbeddings generated for all chunks.")

print("Number of chunks:", len(chunks))

print("Embedding shape:", embeddings.shape)

print("\nFirst chunk embedding:")

print(embeddings[0])



import faiss
import numpy as np

embeddings = np.array(embeddings).astype('float32')

dimension = embeddings.shape[1]

index = faiss.IndexFlatL2(dimension)

index.add(embeddings)

print("\nFAISS INDEX CREATED SUCCESSFULLY.")

print("Total number of vectors in the index:", index.ntotal)

print("Vector dimension:", dimension)


faiss.write_index(index, "faiss_index.index")

print("FAISS INDEX SAVED SUCCESSFULLY")


# STEP 6: SEMANTIC SEARCH / RETRIEVAL

# Take a question from the student
question = "What is the minimum attendance required?"

# Convert question into embedding
question_embedding = model.encode([question])

# Convert into float32
question_embedding = np.array(
    question_embedding
).astype("float32")

# Retrieve top 3 relevant chunks
k = min(3, len(chunks))

distances, indices = index.search(
    question_embedding, k
)

# Display retrieved results
print("\nRETRIEVED CHUNKS")

for i, idx in enumerate(indices[0]):

    print(f"\nResult {i+1}")
    print("Distance:", distances[0][i])
    print("Content:", chunks[idx])



# STEP 7: GENERATE ANSWER USING GEMINI

import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

# Initialize Gemini client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Combine retrieved chunks into context
context = "\n".join(
    [chunks[idx] for idx in indices[0] if idx != -1]
)

# Create prompt
prompt = f"""
You are a helpful college assistant.

Answer the question using ONLY the
provided document context.

If the answer is not available in the
context, say:
"The information is not available
in the uploaded document."

Context:
{context}

Question:
{question}

Answer:
"""

# Generate answer (try fallback models if one is overloaded / unavailable)
import time
from google.genai import errors

MODELS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash"]

response = None
for model_name in MODELS:
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt
            )
            print(f"\n(Answered by {model_name})")
            break
        except errors.ServerError as e:  # 503 high demand -> wait and retry
            print(f"{model_name} busy ({e.code}), retrying in {2 ** attempt}s...")
            time.sleep(2 ** attempt)
        except errors.ClientError as e:  # 404 / 429 -> try next model
            print(f"{model_name} failed ({e.code}): {e.message}")
            break
    if response is not None:
        break

print("\nGEMINI GENERATED ANSWER")
print(response.text if response else "All Gemini models are unavailable right now. Try again later.")





      