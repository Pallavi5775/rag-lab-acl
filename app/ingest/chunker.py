def chunk(text: str, domain: str):
    words = text.split()

    if domain == "LEGAL":
        size = 800
    else:
        size = 400

    chunks = []
    for i in range(0, len(words), size):
        chunks.append(" ".join(words[i:i+size]))

    return chunks
