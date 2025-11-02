import os

def scan_memory(file_path: str):
    """Simple memory scanner with entropy check"""
    if not os.path.exists(file_path):
        return {"error": "File not found"}

    with open(file_path, "rb") as f:
        data = f.read()

    size = len(data)
    unique_bytes = len(set(data))
    entropy_estimate = unique_bytes / 256.0

    return {
        "file": file_path,
        "size_bytes": size,
        "unique_byte_count": unique_bytes,
        "entropy_estimate": round(entropy_estimate, 2)
    }

if __name__ == "__main__":
    # Run scanner directly for quick testing
    result = scan_memory("fake_memory.bin")
    print(result)
