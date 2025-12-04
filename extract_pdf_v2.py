import zlib
import re
import sys

def clean_text(data):
    # Filter for printable ASCII characters
    text = ""
    for byte in data:
        if 32 <= byte <= 126 or byte == 10 or byte == 13:
            text += chr(byte)
    return text

def extract(pdf_path):
    with open(pdf_path, 'rb') as f:
        content = f.read()

    # Find streams
    # We look for 'stream' followed by newline
    # and 'endstream'
    
    # We will just regex for streams
    # This is memory intensive but fine for a resume
    
    # Regex to find stream content: stream(.*?)endstream
    # We use re.DOTALL and bytes
    
    # Note: 'stream' is usually followed by \r\n or \n
    # 'endstream' is usually preceded by \r\n or \n
    
    # Let's try to find all 'stream' indices
    start_indices = [m.start() for m in re.finditer(b'stream', content)]
    end_indices = [m.start() for m in re.finditer(b'endstream', content)]
    
    # Match them up roughly
    # This is hacky. A better way is to iterate.
    
    extracted_text = []
    
    cursor = 0
    while True:
        start = content.find(b'stream', cursor)
        if start == -1:
            break
        
        # Skip 'stream'
        start_data = start + 6
        if start_data < len(content) and content[start_data] == 0x0d:
            start_data += 1
        if start_data < len(content) and content[start_data] == 0x0a:
            start_data += 1
            
        end = content.find(b'endstream', start_data)
        if end == -1:
            break
            
        stream_data = content[start_data:end]
        
        try:
            decompressed = zlib.decompress(stream_data)
            # Try to interpret as text
            # We look for text between parentheses
            # or just dump printable chars
            
            # Decode latin-1
            decoded = decompressed.decode('latin-1', errors='ignore')
            
            # Look for (text)Tj or [(text)]TJ
            # But also just dump lines
            
            # Let's try to find strings in parens first
            parens = re.findall(r'\((.*?)\)', decoded)
            if parens:
                extracted_text.extend(parens)
            else:
                # If no parens, maybe it's just text?
                # But usually PDF text is in parens.
                # Let's just add the whole thing if it looks like text
                if len(decoded) > 20:
                     extracted_text.append(decoded)

        except Exception:
            pass
            
        cursor = end + 9
        
    # Also look for uncompressed text in the main body
    # Remove streams from content to avoid duplication (optional, but let's just search)
    # We already searched streams.
    # Let's search the whole file for (text) patterns that might be outside streams (rare but possible)
    
    return "\n".join(extracted_text)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(extract(sys.argv[1]))
